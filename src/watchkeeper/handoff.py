"""Morning hand-off: what Watchkeeper did while you slept, from the traces alone (no model, no key, no Docker).

    python -m watchkeeper handoff              # the last 12 hours
    python -m watchkeeper handoff --hours 24

Every line comes from a trace file, and each incident names its trace so you can `replay` it.
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from watchkeeper.policy import WRITE_TOOLS
from watchkeeper.trace import TRACES, verify_chain


def _events(path: Path) -> list[dict]:
    try:
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    except (OSError, ValueError):
        return []


def summary(hours: float = 12, folder: Path = TRACES, now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    since = now - timedelta(hours=hours)
    incidents, refused, broken = [], Counter(), 0
    for path in sorted(folder.glob("*.jsonl")):
        if path.name.endswith(".responses.jsonl"):
            continue
        events = _events(path)
        if not events or events[0].get("type") != "incident_start":
            continue
        start = events[0]
        if datetime.fromisoformat(start["ts"]) < since:
            continue
        broken += verify_chain(path)[0] == "broken"
        end = next((e for e in events if e["type"] == "incident_end"), None)
        changes = [e["tool"] for e in events if e["type"] == "tool" and e["tool"] in WRITE_TOOLS and e["ok"]]
        undone = [e["tool"] for e in events if e["type"] == "undo"]
        pages = [e for e in events if e["type"] == "escalate"]
        refused.update(e["rule"] for e in events if e["type"] == "policy" and not e["allowed"])
        incidents.append({"start": start, "end": end, "changes": changes, "undone": undone, "pages": pages,
                          "trace": path.name})
    outcomes = Counter((i["end"] or {}).get("outcome", "unfinished") for i in incidents)
    woke = sum(1 for i in incidents if any(p.get("urgency") != "fyi" for p in i["pages"]))
    cost = sum(float((i["end"] or {}).get("cost_total", 0)) for i in incidents)
    out = [f"Shift hand-off: {len(incidents)} incident(s) since {since:%Y-%m-%d %H:%M} UTC (last {hours:g} h).",
           "Outcomes: " + (", ".join(f"{n} {o}" for o, n in outcomes.most_common()) or "none"),
           f"A human was woken {woke} time(s). Changes made: {sum(len(i['changes']) for i in incidents)}, "
           f"undone after a failed check: {sum(len(i['undone']) for i in incidents)}. Model cost ${cost:.2f}.",
           "Refused by policy: " + (", ".join(f"{r} x{n}" for r, n in refused.most_common()) or "nothing"),
           f"Trace hash chains: {'all intact' if not broken else f'{broken} BROKEN, check with verify-trace'}.", ""]
    for i in incidents:
        s, e = i["start"], i["end"] or {}
        did = ", ".join(i["changes"]) or "no change"
        page = next((p for p in i["pages"] if p.get("urgency") != "fyi"), None)
        out.append(f"{s['ts'][11:16]} {s['alert']} on {s['target']}: {e.get('outcome', 'UNFINISHED').upper()} "
                   f"({did}{'; undone: ' + ', '.join(i['undone']) if i['undone'] else ''})")
        if page:
            out.append(f"      paged: {' '.join(str(page['message']).split())[:160]}")
        out.append(f"      replay: python -m watchkeeper replay traces/{i['trace']}")
    return "\n".join(out)
