"""The audit trail. Every step of an incident is one JSON line in traces/<incident>.jsonl, written as it happens.

The same events are printed as one readable line each, so the terminal running Watchkeeper is the live monitor;
`python -m watchkeeper monitor` tails the files, and `python -m watchkeeper replay <trace>` re-prints a past run.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

TRACES = Path(__file__).resolve().parents[2] / "traces"


class Trace:
    def __init__(self, incident_id: str, directory: Path = TRACES, echo: bool = True):
        directory.mkdir(parents=True, exist_ok=True)
        self.incident_id = incident_id
        self.path = directory / f"{incident_id}.jsonl"
        self.responses_path = directory / f"{incident_id}.responses.jsonl"
        self.echo = echo
        self.seq = 0
        self.started = time.monotonic()

    def emit(self, type_: str, **fields) -> dict:
        self.seq += 1
        event = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "incident": self.incident_id,
            "seq": self.seq,
            "type": type_,
            **fields,
        }
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, default=str) + "\n")
        if self.echo:
            print(render(event), flush=True)
        return event

    @property
    def elapsed(self) -> float:
        return round(time.monotonic() - self.started, 1)


def _short(value, limit: int = 160) -> str:
    text = value if isinstance(value, str) else json.dumps(value, default=str)
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def render(e: dict) -> str:
    """One human-readable line per event: what the monitor and replay show."""
    t, clock = e["type"], e["ts"][11:19]
    if t == "incident_start":
        body = f"ALERT {e['alert']} on {e['target']}: {e['summary']}"
    elif t == "recheck":
        body = f"re-check: alert {'still active' if e['active'] else 'has cleared'} ({e['when']})"
    elif t == "model":
        calls = ", ".join(f"{c['name']}({_short(c['input'], 60)})" for c in e["tool_calls"]) or "no tool calls"
        why = f"  thinking: {_short(e['thinking'], 140)}" if e.get("thinking") else ""
        body = f"model step {e['step']}: {calls}  [${e['cost_total']:.4f} so far]{why}"
    elif t == "policy":
        verdict = "ALLOW" if e["allowed"] else "DENY "
        body = f"policy {verdict} {e['tool']}({_short(e['args'], 60)}) -> {e['rule']}: {e['reason']}"
    elif t == "tool":
        body = f"tool {e['tool']} {'ok' if e['ok'] else 'FAILED'}: {_short(e['output'])}"
    elif t == "verify":
        body = f"verify {'PASSED' if e['passed'] else 'FAILED'}: {_short(e['checks'])}"
    elif t == "undo":
        body = f"undo {e['tool']}: {e['result']}"
    elif t == "escalate":
        body = f"PAGED HUMAN ({e['by']}): {_short(e['message'], 200)}"
    elif t == "killed":
        body = f"KILL SWITCH: {e['detail']}"
    elif t == "incident_end":
        body = f"END {e['outcome'].upper()} in {e['seconds']} s, {e['steps']} model steps, ${e['cost_total']:.4f}: {_short(e['summary'], 200)}"
    else:
        body = _short({k: v for k, v in e.items() if k not in ("ts", "incident", "seq", "type")})
    return f"{clock} [{e['incident'][-28:]}] {body}"


def replay(path: Path) -> int:
    """Re-print a recorded trace step by step. Needs no model, no key and no Docker."""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            print(render(json.loads(line)))
    return 0
