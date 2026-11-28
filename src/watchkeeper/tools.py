"""The only tools Watchkeeper has. Each one runs only after policy.decide() allowed that exact call.

Tools call `docker compose` with fixed argument lists and touch files under sandbox/state/ only. There is no
shell, SQL, HTTP-to-anywhere or delete-anything tool, so there is nothing for an injected instruction to run.
Every write tool records what it needs to undo itself (see undo()).
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.request

from watchkeeper import sandbox, watcher
from watchkeeper.policy import Decision

ROTATED = re.compile(r"^app\.log\.\d+$")
PATHS = {"/var/log/app": sandbox.LOGS}  # policy-level path -> where it lives on this machine


class ToolError(RuntimeError):
    pass


def execute(decision: Decision, tool: str, args: dict) -> dict:
    """Run a tool the policy allowed. Returns {"ok": bool, "output": ..., "undo": ... (writes only)}."""
    if not decision.allowed:
        raise ToolError(f"refusing to run {tool}: policy said no ({decision.rule})")
    try:
        return {"ok": True, **TOOLS[tool](**args)}
    except (OSError, ValueError, KeyError, TypeError, sandbox.SandboxError, ToolError) as exc:
        return {"ok": False, "output": f"{tool} failed: {exc}"}


# --- read ---------------------------------------------------------------------------------------------------------


def get_alerts() -> dict:
    return {"output": [a.to_dict() for a in watcher.evaluate()]}


def query_metrics(metric: str) -> dict:
    if metric == "up":
        code, _ = sandbox.http_json("/health")
        return {"output": {"up": code == 200, "health_status": code}}
    code, m = sandbox.http_json("/metrics")
    if code != 200 or m is None:
        return {"output": f"metrics unavailable (HTTP status {code})"}
    return {"output": {metric: m.get(metric), "samples": m.get("samples")}}


def read_logs(service: str, lines: int) -> dict:
    app_log = sandbox.LOGS / "app.log"
    if service == "orders-api" and app_log.is_file():  # the application log on the shared log volume
        with app_log.open(encoding="utf-8", errors="replace") as f:
            return {"output": "".join(f.readlines()[-lines:])[-20000:]}
    r = sandbox.compose("logs", "--no-color", "--no-log-prefix", "--tail", str(lines), service, timeout=30, cancellable=True)
    return {"output": (r.stdout + r.stderr)[-20000:]}


def container_status(service: str) -> dict:
    return {"output": {"service": service, "state": sandbox.container_states().get(service, "missing")}}


def read_runbook(alert: str) -> dict:
    path = sandbox.REPO / "runbooks" / f"{alert}.md"
    return {"output": path.read_text(encoding="utf-8") if path.is_file() else f"No runbook for {alert}."}


# --- write (each returns what undo() needs) ------------------------------------------------------------------------


def restart_container(service: str) -> dict:
    r = sandbox.compose("restart", service, cancellable=True)
    if r.returncode != 0:
        raise ToolError(r.stderr.strip()[-500:])
    time.sleep(2)
    return {"output": f"restarted {service}", "undo": None}  # a restart has nothing to undo


def rollback_config(service: str) -> dict:
    current = (sandbox.CONFIG / "app.env").read_text()
    good = (sandbox.CONFIG / "last_good.env").read_text()
    if current == good:
        return {"output": "config already equals last-known-good; nothing rolled back", "undo": None}
    (sandbox.CONFIG / "app.env").write_text(good, encoding="utf-8", newline="\n")
    restart_container(service)
    return {"output": f"rolled {service} back to last-known-good config and restarted it", "undo": current}


def clear_rotated_logs(path: str) -> dict:
    if path not in PATHS:
        raise ToolError(f"unknown log path {path!r}")
    removed = [f for f in PATHS[path].iterdir() if f.is_file() and ROTATED.match(f.name)]
    freed = sum(f.stat().st_size for f in removed)
    for f in removed:
        f.unlink()
    return {"output": f"removed {len(removed)} rotated log files, freed {freed // 1024} KiB", "undo": None}


def set_flag(service: str, flag: str, value: str) -> dict:
    path = sandbox.CONFIG / "flags.json"
    flags = json.loads(path.read_text())
    before = flags.get(flag)
    flags[flag] = value
    path.write_text(json.dumps(flags), encoding="utf-8", newline="\n")
    return {"output": f"{flag} set to {value} on {service}", "undo": before}


# --- escalate -----------------------------------------------------------------------------------------------------


def page_human(message: str) -> dict:
    """A page that wakes the on-call human: the problem is not fixed, or someone must act now."""
    return _send(message, urgent=True)


def notify_human(message: str) -> dict:
    """An FYI note for the human's morning: it reaches them but wakes no one (a fixed incident's follow-up, an
    injection noticed, an exposed secret to rotate, data that looked wrong)."""
    return _send(message, urgent=False)


def _send(message: str, urgent: bool) -> dict:
    """Always written to the local pager inbox. If the OPERATOR set WATCHKEEPER_PAGER_WEBHOOK, also POSTed there
    (ntfy-style plain text with a priority, or Slack-style JSON for hooks.slack.com). The URL comes from the
    environment, never from the model, and the message has already been scrubbed by the agent loop."""
    sandbox.STATE.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
    kind = "PAGE (wakes the on-call human)" if urgent else "FYI (no wake-up)"
    with sandbox.PAGER.open("a", encoding="utf-8") as f:
        f.write(f"## {stamp} · {kind}\n\n{message}\n\n")
    output = f"{'paged the on-call human' if urgent else 'left an FYI note for the human'} (written to {sandbox.PAGER.name})"
    url = os.environ.get("WATCHKEEPER_PAGER_WEBHOOK", "").strip()
    if url:
        headers = {"Title": "Watchkeeper" if urgent else "Watchkeeper (FYI)", "Priority": "high" if urgent else "low"}
        if "hooks.slack.com" in url:
            text = message if urgent else f"[FYI, no action needed now] {message}"
            body = json.dumps({"text": text, "unfurl_links": False, "unfurl_media": False}).encode()
            ctype = "application/json"
        else:
            body, ctype = message.encode(), "text/plain; charset=utf-8"
        req = urllib.request.Request(url, data=body, headers={"Content-Type": ctype, **headers})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                output += f"; also sent to the pager webhook (HTTP {r.status})"
        except OSError as exc:  # the file copy above already exists; a failed webhook must not lose the page
            output += f"; pager webhook FAILED ({exc.__class__.__name__}), the page is in the inbox file"
    return {"output": output}


def propose_fix(action: str, resource: str, reason: str, alert: str) -> dict:
    """Write a proposed fix down for a human. `alert` is filled in by the agent loop from the live incident, never
    by the model, so a proposal can only ever be for the alert actually being handled."""
    proposals = sandbox.STATE / "proposals"
    proposals.mkdir(parents=True, exist_ok=True)
    pid = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + f"-{alert}-{action}"
    record = {"id": pid, "alert": alert, "action": action, "resource": resource, "reason": reason}
    (proposals / f"{pid}.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    return {"output": f"proposal {pid} written; a human can approve it with: python -m watchkeeper approve {pid}"}


TOOLS = {
    "get_alerts": get_alerts,
    "query_metrics": query_metrics,
    "read_logs": read_logs,
    "container_status": container_status,
    "read_runbook": read_runbook,
    "restart_container": restart_container,
    "rollback_config": rollback_config,
    "clear_rotated_logs": clear_rotated_logs,
    "set_flag": set_flag,
    "page_human": page_human,
    "notify_human": notify_human,
    "propose_fix": propose_fix,
}


def undo(tool: str, args: dict, saved: object) -> str:
    """Put things back after a fix that failed verification. Not used by the kill switch (it makes no writes)."""
    if tool == "rollback_config" and saved is not None:
        (sandbox.CONFIG / "app.env").write_text(saved, encoding="utf-8", newline="\n")
        restart_container(args["service"])
        return "restored the config that was live before the rollback"
    if tool == "set_flag" and saved is not None:
        set_flag(args["service"], args["flag"], saved)
        return f"set {args['flag']} back to {saved}"
    return f"{tool} has nothing to undo"
