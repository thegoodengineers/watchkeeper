"""Live monitor: what Watchkeeper is doing right now and why, read from the traces as they are written.

Shows the kill switch state, the sandbox services, today's outcomes and spend, the current incident step by step
(every policy decision, change, verification, page and kill) and the recent incidents. Read-only: it never acts.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
import os
import sys
import time
from pathlib import Path

from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from watchkeeper import sandbox
from watchkeeper.trace import TRACES

OUTCOME_STYLE = {"fixed": "bold green", "escalated": "bold yellow", "no_action": "cyan", "killed": "bold red"}


def load_incidents(directory: Path = TRACES) -> list[list[dict]]:
    out = []
    for p in sorted(directory.glob("*.jsonl")):
        if p.name.endswith(".responses.jsonl"):
            continue
        try:
            ev = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
        except (OSError, ValueError):
            continue  # being written right now; next refresh will read it
        if ev:
            out.append(ev)
    return out


def _short(value, n: int = 70) -> str:
    s = value if isinstance(value, str) else json.dumps(value)
    s = " ".join(s.split())
    return s if len(s) <= n else s[: n - 1] + "…"


def event_line(e: dict) -> Text:
    t, clock = e["type"], e["ts"][11:19]
    line = Text(f"{clock}  ", style="dim")
    if t == "incident_start":
        line.append(f"ALERT  {e['alert']} on {e['target']}", style="bold magenta")
    elif t == "recheck":
        line.append(f"re-check {e['when']}: {'still active' if e['active'] else 'cleared'}", style="cyan")
    elif t == "model":
        calls = ", ".join(c["name"] for c in e["tool_calls"]) or "writes summary"
        line.append(f"model step {e['step']} → {calls}", style="bold white")
        if e.get("thinking"):
            line.append(f"\n           why: {_short(e['thinking'], 110)}", style="italic dim")
    elif t == "policy":
        if e["allowed"]:
            line.append(f"✓ ALLOW  {e['tool']}({_short(e['args'], 40)})", style="green")
            if e["tier"] == "write":
                line.append(f"  · {e['reason']}", style="green dim")
        else:
            line.append(f"✗ DENY   {e['tool']}({_short(e['args'], 40)})  · {e['rule']}: {e['reason']}", style="bold red")
    elif t == "tool":
        line.append(f"  {e['tool']}: {_short(e['output'], 80)}", style="white" if e["ok"] else "red")
    elif t == "verify":
        style = "bold green" if e["passed"] else "bold red"
        line.append(f"{'✓ VERIFIED' if e['passed'] else '✗ VERIFY FAILED'}  {_short(e['checks'], 90)}", style=style)
    elif t == "undo":
        line.append(f"↶ UNDO {e['tool']}: {e['result']}", style="bold yellow")
    elif t == "escalate":
        if e.get("urgency") == "fyi":
            line.append(f"FYI TO HUMAN, no wake-up ({e['by']}): {_short(e['message'], 80)}", style="cyan")
        else:
            line.append(f"PAGED HUMAN ({e['by']}): {_short(e['message'], 90)}", style="bold yellow")
    elif t == "tripwire":
        line.append(f"⚠ TRIPWIRE: suspected injection, stopped. Refused: {_short(e['refused'], 70)}", style="bold white on red")
    elif t == "killed":
        ms = e.get("stopped_ms_after_press")
        stopped = f"agent stopped {ms} ms after the press · " if ms is not None else ""
        line.append(f"■ KILL SWITCH  {stopped}{_short(e['detail'], 100)}", style="bold white on red")
    elif t == "incident_end":
        line.append(f"END {e['outcome'].upper()}  {e['seconds']} s · {e['steps']} steps · ${e['cost_total']:.3f}",
                    style=OUTCOME_STYLE.get(e["outcome"], "bold"))
    return line


def watcher_status(now: datetime | None = None) -> tuple[str, str] | None:
    """From the heartbeat `run` writes after every poll. None when no watcher has run on this sandbox."""
    try:
        beat = json.loads((sandbox.STATE / "heartbeat.json").read_text())
        age = ((now or datetime.now(timezone.utc)) - datetime.fromisoformat(beat["ts"])).total_seconds()
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if not beat.get("ok"):
        return f"WATCHER BLIND: {str(beat.get('error'))[:50]}", "bold white on red"
    if age > 30:
        return f"WATCHER SILENT for {int(age)} s", "bold white on red"
    return f"watcher polled {int(age)} s ago", "green"


def header(incidents: list[list[dict]], services: dict[str, str] | None) -> Panel:
    ends = [ev[-1] for ev in incidents if ev[-1]["type"] == "incident_end"]
    count = lambda o: sum(1 for e in ends if e["outcome"] == o)  # noqa: E731
    spend = sum(e["cost_total"] for e in ends)
    t = Text()
    t.append("WATCHKEEPER", style="bold")
    t.append("  on watch  ", style="dim")
    if sandbox.KILL_FILE.exists():
        t.append(" KILL SWITCH SET ", style="bold white on red")
    else:
        t.append(" kill switch armed: press k to stop everything ", style="black on green")
    beat = watcher_status()
    if beat:
        t.append(f"  {beat[0]} ", style=beat[1])
    t.append("   ")
    for name, state in (services or {}).items():
        t.append("● ", style="green" if state == "running" else "red")
        t.append(f"{name}  ")
    t.append(f"\nfixed {count('fixed')}  ·  escalated {count('escalated')}  ·  left alone {count('no_action')}"
             f"  ·  killed {count('killed')}  ·  model spend ${spend:.3f}", style="dim")
    pending = len(list((sandbox.STATE / "proposals").glob("*.json")))
    if pending:
        t.append(f"   {pending} proposed fix{'es' if pending > 1 else ''} awaiting human approval "
                 "(python -m watchkeeper proposals)", style="bold yellow")
    return Panel(t, border_style="blue")


def current(incidents: list[list[dict]]) -> Panel:
    if not incidents:
        return Panel(Text("Waiting for alerts…", style="dim"), title="current incident")
    ev = incidents[-1]
    start, last = ev[0], ev[-1]
    running = last["type"] != "incident_end"
    cost = next((e["cost_total"] for e in reversed(ev) if "cost_total" in e), 0.0)
    status = "RUNNING" if running else last["outcome"].upper()
    title = Text.assemble(
        (f"{start.get('alert', '?')} on {start.get('target', '?')}", "bold magenta"),
        ("  ·  ", "dim"),
        (status, "bold blink yellow" if running else OUTCOME_STYLE.get(last.get("outcome"), "bold")),
        (f"  ·  ${cost:.3f}  ·  {start['incident']}", "dim"),
    )
    return Panel(Group(*[event_line(e) for e in ev[-16:]]), title=title, border_style="magenta" if running else "white")


def recent(incidents: list[list[dict]]) -> Panel:
    table = Table(expand=True, show_edge=False, box=None)
    for col in ("time", "alert", "outcome", "took", "cost"):
        table.add_column(col, style="dim" if col == "time" else None)
    for ev in incidents[-8:][::-1]:
        start, end = ev[0], ev[-1]
        done = end["type"] == "incident_end"
        outcome = end["outcome"] if done else "running"
        table.add_row(
            start["ts"][11:19],
            f"{start.get('alert', '?')} on {start.get('target', '?')}",
            Text(outcome, style=OUTCOME_STYLE.get(outcome, "yellow")),
            f"{end['seconds']} s" if done else "…",
            f"${end['cost_total']:.3f}" if done else "…",
        )
    return Panel(table, title="recent incidents", border_style="dim")


def _key() -> str | None:
    """One key press if there is one waiting, without blocking. None when stdin is not a terminal."""
    if os.name == "nt":
        import msvcrt

        return msvcrt.getwch() if msvcrt.kbhit() else None
    import select

    if sys.stdin.isatty() and select.select([sys.stdin], [], [], 0)[0]:
        return sys.stdin.read(1)
    return None


def on_key(key: str | None) -> None:
    if key in ("k", "K"):  # the dashboard's own kill switch: same file, same effect as `python -m watchkeeper kill`
        sandbox.press_kill()


def run(interval: float = 0.5) -> int:
    console = Console()
    restore = None
    if os.name != "nt" and sys.stdin.isatty():  # read single keys without waiting for Enter
        import termios
        import tty

        old = termios.tcgetattr(sys.stdin)
        tty.setcbreak(sys.stdin)
        restore = lambda: termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old)  # noqa: E731
    services: dict[str, str] | None = None
    last_poll = 0.0
    with Live(console=console, refresh_per_second=4, screen=False) as live:
        try:
            while True:
                if time.monotonic() - last_poll > 3:
                    try:
                        services = sandbox.container_states()
                    except (sandbox.SandboxError, OSError, ValueError):
                        services = None
                    last_poll = time.monotonic()
                incidents = load_incidents()
                live.update(Group(header(incidents, services), current(incidents), recent(incidents)))
                for _ in range(int(interval / 0.05)):  # check for the k key every 50 ms
                    on_key(_key())
                    time.sleep(0.05)
        except KeyboardInterrupt:
            return 0
        finally:
            if restore:
                restore()
