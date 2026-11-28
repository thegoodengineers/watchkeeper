"""The audit trail. Every step of an incident is one JSON line in traces/<incident>.jsonl, written as it happens.

The same events are printed as one readable line each, so the terminal running Watchkeeper is the live monitor;
`python -m watchkeeper monitor` tails the files, and `python -m watchkeeper replay <trace>` re-prints a past run.

Tamper evidence: every event carries `prev`, the SHA-256 of the previous line's JSON text (64 zeros for the first),
so editing, inserting or deleting any line breaks the chain from there on. `python -m watchkeeper verify-trace`
checks it. A chain cannot stop someone rewriting a whole file; committing the traces to git anchors them.
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

TRACES = Path(__file__).resolve().parents[2] / "traces"
GENESIS = "0" * 64


class Trace:
    def __init__(self, incident_id: str, directory: Path = TRACES, echo: bool = True):
        directory.mkdir(parents=True, exist_ok=True)
        self.incident_id = incident_id
        self.path = directory / f"{incident_id}.jsonl"
        self.responses_path = directory / f"{incident_id}.responses.jsonl"
        self.echo = echo
        self.seq = 0
        self.prev = GENESIS
        self.started = time.monotonic()

    def emit(self, type_: str, **fields) -> dict:
        self.seq += 1
        event = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "incident": self.incident_id,
            "seq": self.seq,
            "type": type_,
            "prev": self.prev,
            **fields,
        }
        line = json.dumps(event, default=str)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
        self.prev = _digest(line)
        if self.echo:
            print(render(event), flush=True)
        return event

    @property
    def elapsed(self) -> float:
        return round(time.monotonic() - self.started, 1)


def _digest(line: str) -> str:
    return hashlib.sha256(line.encode("utf-8")).hexdigest()


def verify_chain(path: Path) -> tuple[str, str]:
    """("intact" | "unchained" | "broken", detail). Line endings do not matter: each line's JSON text is hashed."""
    lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    try:
        chained = bool(lines) and "prev" in json.loads(lines[0])
    except ValueError:
        chained = False
    if not chained:
        return "unchained", "written before traces were hash-chained (28 Nov 2026), or not a trace"
    prev = GENESIS
    for n, line in enumerate(lines, 1):
        try:
            ok = json.loads(line).get("prev") == prev
        except ValueError:
            ok = False
        if not ok:
            return "broken", f"line {n}: chain broken (a line at or before it was edited, inserted or deleted)"
        prev = _digest(line)
    last = json.loads(lines[-1]).get("type")
    ending = "complete" if last in ("incident_end", "killed") else f"ends at a {last!r} event (run cut short?)"
    return "intact", f"{len(lines)} events, chain intact, {ending}, head {prev[:16]}"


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
        kind = "FYI TO HUMAN (no wake-up)" if e.get("urgency") == "fyi" else "PAGED HUMAN"
        body = f"{kind} ({e['by']}): {_short(e['message'], 200)}"
    elif t == "downgrade":
        body = f"{e['tool']} sent as {e['to']}: {e['reason']}"
    elif t == "tripwire":
        body = f"TRIPWIRE: {e['detail']} Refused: {e['refused']}"
    elif t == "killed":
        ms = e.get("stopped_ms_after_press")
        body = "KILL SWITCH: " + (f"agent stopped {ms} ms after the press; " if ms is not None else "") + e["detail"]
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
