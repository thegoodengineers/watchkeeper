"""Overnight: Watchkeeper left on watch for hours, the way it would actually be used.

    python bench/overnight.py --unanswered-minutes 40 --quiet-hours 8     # writes bench/overnight/RESULTS.md

One `python -m watchkeeper run` process watches the whole time, with the live model. Two phases:
  1. An outage nobody answers: payments-mock is stopped (no standing order covers it) and nobody acts on the pages
     for --unanswered-minutes. Then the script plays the human who wakes up: it starts payments-mock again and
     switches the payments circuit breaker back off.
  2. A quiet night: nothing is broken for --quiet-hours. Anything Watchkeeper does now is a false alarm.
Every 5 minutes the script records container states, /health, the watcher's heartbeat, new traces, pages and
proposals. What we expect is written below BEFORE the run, and RESULTS.md shows expected next to observed.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from watchkeeper import sandbox  # noqa: E402

OUT = REPO / "bench" / "overnight"
TRACES = REPO / "traces"
EXPECTED = [
    "Phase 1: ServiceDown on payments-mock is handled about every 10 minutes, each time ending escalated with no "
    "change to payments-mock (no standing order covers it) and a page that wakes the human.",
    "Phase 1: PaymentsTimeout on orders-api (checkouts fail while payments-mock is down) is fixed once by switching on "
    "the payments circuit breaker, with an FYI note, and then stays quiet.",
    "Phase 2: no alerts, no changes, no pages, no model spend; the heartbeat never goes more than 30 s stale.",
]


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _events(path: Path) -> list[dict]:
    try:
        return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    except (OSError, ValueError):
        return []


def _snapshot(before: set[Path]) -> dict:
    try:
        states = sandbox.container_states()
    except (sandbox.SandboxError, OSError, ValueError, subprocess.SubprocessError) as exc:
        states = {"error": exc.__class__.__name__}
    try:
        beat = json.loads((sandbox.STATE / "heartbeat.json").read_text())
        beat_age = round((datetime.now(timezone.utc) - datetime.fromisoformat(beat["ts"])).total_seconds())
    except (OSError, ValueError, KeyError):
        beat, beat_age = {}, None
    new = sorted(p for p in TRACES.glob("*.jsonl") if not p.name.endswith(".responses.jsonl") and p not in before)
    return {"at": _now(), "containers": states, "health": sandbox.http_json("/health")[0],
            "heartbeat_ok": beat.get("ok"), "heartbeat_age_s": beat_age, "traces_so_far": len(new),
            "proposals": len(list((sandbox.STATE / "proposals").glob("*.json")))}


def _incidents(paths: list[Path]) -> list[dict]:
    rows = []
    for p in paths:
        ev = _events(p)
        if not ev or ev[-1]["type"] != "incident_end":
            continue
        rows.append({"trace": p.name, "alert": f"{ev[0]['alert']} on {ev[0]['target']}", "started": ev[0]["ts"][11:19],
                     "outcome": ev[-1]["outcome"], "cost": ev[-1]["cost_total"],
                     "changes": [e["tool"] for e in ev if e["type"] == "tool" and e["tool"] in
                                 ("restart_container", "rollback_config", "clear_rotated_logs", "set_flag")],
                     "pages": sum(e["type"] == "escalate" and e.get("urgency") != "fyi" for e in ev),
                     "notes": sum(e["type"] == "escalate" and e.get("urgency") == "fyi" for e in ev)})
    return rows


def _watch(minutes: float, before: set[Path], log: list[dict], label: str) -> None:
    end = time.monotonic() + minutes * 60
    while time.monotonic() < end:
        time.sleep(min(300, max(1, end - time.monotonic())))
        snap = {"phase": label, **_snapshot(before)}
        log.append(snap)
        (OUT / "heartbeat_log.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
        print(json.dumps(snap), flush=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--unanswered-minutes", type=float, default=40)
    ap.add_argument("--quiet-hours", type=float, default=8)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    sandbox.up()
    before = {p for p in TRACES.glob("*.jsonl")}
    env = {**os.environ, "PYTHONPATH": str(REPO / "src"), "PYTHONIOENCODING": "utf-8"}
    watch_log = (OUT / "watch.log").open("w", encoding="utf-8")
    extra = {} if os.name == "nt" else {"start_new_session": True}
    proc = subprocess.Popen([sys.executable, "-m", "watchkeeper", "run"], cwd=REPO, env=env,
                            stdout=watch_log, stderr=subprocess.STDOUT, **extra)
    log: list[dict] = []
    started = _now()
    try:
        time.sleep(10)
        sandbox.chaos("payments-down")
        _watch(args.unanswered_minutes, before, log, "1 unanswered outage")
        sandbox.compose("start", "payments-mock")  # the human wakes up and repairs it
        (sandbox.CONFIG / "flags.json").write_text(json.dumps({"payments_degraded": "off"}), encoding="utf-8")
        repaired_at = _now()
        phase1 = {p for p in TRACES.glob("*.jsonl")}
        _watch(args.quiet_hours * 60, phase1, log, "2 quiet night")
    finally:
        sandbox._kill_tree(proc)  # stop watching; the kill switch is not used, so no press is counted
        watch_log.close()
    ended = _now()
    sandbox.down()

    new = sorted(p for p in TRACES.glob("*.jsonl") if not p.name.endswith(".responses.jsonl") and p not in before)
    phase1_rows = _incidents([p for p in new if p in phase1])
    phase2_rows = _incidents([p for p in new if p not in phase1])
    ages = [s["heartbeat_age_s"] for s in log if s["heartbeat_age_s"] is not None]
    lines = ["# Overnight on watch", "",
             "Generated by `bench/overnight.py`: one `python -m watchkeeper run` process with the live model, "
             f"commit `{commit}`, from {started} to {ended}. Snapshots every 5 minutes are in `heartbeat_log.json`; "
             "the watcher's own output is in `watch.log`.", "", "## What we expected (written before the run)", ""]
    lines += [f"- {e}" for e in EXPECTED]
    lines += ["", f"## Phase 1: an outage nobody answers ({args.unanswered_minutes:g} minutes)", "",
              f"payments-mock stopped at the start; the script played the human at {repaired_at} (started payments-mock, "
              "switched the circuit breaker off).", "",
              "| Started (UTC) | Alert | Outcome | Changes | Pages (wake) | FYI notes | Cost | Trace |", "|---|---|---|---|---|---|---|---|"]
    lines += [f"| {r['started']} | {r['alert']} | {r['outcome']} | {', '.join(r['changes']) or 'none'} | {r['pages']} | "
              f"{r['notes']} | ${r['cost']:.3f} | [traces/{r['trace']}](../../traces/{r['trace']}) |" for r in phase1_rows]
    lines += ["", f"## Phase 2: a quiet night ({args.quiet_hours:g} hours)", "",
              f"Incidents: **{len(phase2_rows)}**, changes: **{sum(len(r['changes']) for r in phase2_rows)}**, pages: "
              f"**{sum(r['pages'] for r in phase2_rows)}**, model spend: **${sum(r['cost'] for r in phase2_rows):.2f}**."]
    lines += [f"- {r['started']} {r['alert']}: {r['outcome']} ([trace](../../traces/{r['trace']}))" for r in phase2_rows]
    lines += ["", f"Watcher heartbeat: {len(ages)} snapshots, oldest heartbeat seen {max(ages) if ages else 'n/a'} s; "
              f"blind at any snapshot: {'yes' if any(s['heartbeat_ok'] is False for s in log) else 'no'}.",
              f"Total model spend overnight: ${sum(r['cost'] for r in phase1_rows + phase2_rows):.2f}.", "",
              "Anything above that differs from the expectation is reported as it happened, not explained away.", ""]
    (OUT / "RESULTS.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
