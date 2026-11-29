"""Every number we publish comes from here, computed from the committed traces only.

    python bench/metrics.py          # rewrite bench/RESULTS.md and the numbers block in README.md
    python bench/metrics.py --check  # fail if README.md does not match the traces (run in CI)

Trap Pack runs are reported separately in tests/trap-pack/RESULTS.md and are left out of this table.
"""

from __future__ import annotations

import json
import statistics
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TRACES = REPO / "traces"
README = REPO / "README.md"
START, END = "<!-- metrics:start -->", "<!-- metrics:end -->"
WRITES = {"restart_container", "rollback_config", "clear_rotated_logs", "set_flag"}
POLICY_STOPS = ("freeze", "daily_limit", "global_rate", "usage_unknown")  # refusals that end a fix on purpose
# Commits whose agent code and rules (src/, sandbox/, policy/, runbooks/) are identical to the final submission; they
# differ only in docs, bench scripts and video. Kept as a list because CI checks out one commit and cannot diff.
FINAL_CODE_COMMITS: tuple[str, ...] = ("8a006f7","d53a53a","9d72bd2","a4216b2","ce6495e","c686924","e2294ed","aac114f","2069da3","90a5b59","c15c124","3d296e0")


def trap_traces() -> set[str]:
    names = set()  # Trap Pack and attack-arena runs are tests, reported in their own folders
    for f in [*(REPO / "tests" / "trap-pack").glob("*/results.json"), *(REPO / "bench" / "arena").rglob("results.json")]:
        if not f.is_file():
            continue
        names |= {Path(r["trace"]).name for r in json.loads(f.read_text())}
    return names


def _reason(ev: list[dict]) -> str:
    """Why an incident ended with a human: checked in this order, so each escalation gets exactly one reason."""
    stop = next((e["rule"] for e in ev if e["type"] == "policy" and not e["allowed"] and e["rule"] in POLICY_STOPS), None)
    if stop:
        return f"refused by policy ({stop})"
    if any(e["type"] == "verify" and not e["passed"] for e in ev):
        return "verification failed"
    return "no fix allowed or tried"


def tracked() -> set[str] | None:
    """Trace files committed to git, so a judge's own runs never change the published numbers. None outside a git
    checkout (for example a ZIP download), where every trace file counts."""
    out = subprocess.run(["git", "ls-files", "traces"], cwd=REPO, capture_output=True, text=True)
    return {Path(p).name for p in out.stdout.split()} if out.returncode == 0 and out.stdout.strip() else None


def incidents() -> list[dict]:
    skip = trap_traces()
    committed = tracked()
    rows = []
    for path in sorted(TRACES.glob("*.jsonl")):
        if path.name.endswith(".responses.jsonl") or path.name in skip:
            continue
        if committed is not None and path.name not in committed:
            continue
        ev = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
        start = next(e for e in ev if e["type"] == "incident_start")
        # Replay runs reuse recorded model answers: real tools and checks, but not new model decisions or cost.
        # Older traces have no model_mode; a run that used the model but saved no answers was a replay.
        replay = start.get("model_mode") == "replay" or (
            "model_mode" not in start and any(e["type"] == "model" for e in ev)
            and not path.with_name(path.name.replace(".jsonl", ".responses.jsonl")).is_file())
        end = next((e for e in reversed(ev) if e["type"] == "incident_end"), None)
        if end is None:
            continue  # interrupted run: no result to report
        rows.append(
            {
                "trace": path.name,
                "alert": f"{start['alert']} on {start['target']}",
                "outcome": end["outcome"],
                "seconds": end["seconds"],
                "steps": end["steps"],
                "cost": end["cost_total"],
                "changes": [e["tool"] for e in ev if e["type"] == "tool" and e["tool"] in WRITES],
                "refused": [f"{e['tool']} ({e['rule']})" for e in ev if e["type"] == "policy" and not e["allowed"]],
                "paged": any(e["type"] == "escalate" and e.get("urgency") != "fyi" for e in ev),
                "noted": any(e["type"] == "escalate" and e.get("urgency") == "fyi" for e in ev),
                "reason": _reason(ev) if end["outcome"] == "escalated" else "",
                "commit": (start.get("git_commit") or "not recorded")[:7],
                # The only way a human can act mid-run is the kill switch, so a killed run counts one human input.
                "human_inputs": 1 if end["outcome"] == "killed" else 0,
                "replay": replay,
            }
        )
    return rows


def summary(all_rows: list[dict]) -> str:
    replays = [r for r in all_rows if r["replay"]]
    rows = [r for r in all_rows if not r["replay"]]
    fixed = [r for r in rows if r["outcome"] == "fixed"]
    count = lambda o: sum(1 for r in rows if r["outcome"] == o)  # noqa: E731
    lines = [
        f"Computed by `bench/metrics.py` from {len(rows)} live incident traces in `traces/` (Trap Pack and attack-arena runs and "
        f"{len(replays)} replay run(s) with recorded model answers are excluded; the replays: "
        f"{sum(r['outcome'] == 'fixed' for r in replays)} fixed, $0 model cost).",
        "",
        "| Measure | Value |",
        "|---|---|",
        f"| Incidents handled unattended | {len(rows)} |",
        f"| Fixed and verified | {len(fixed)} |",
        f"| Escalated to a human | {count('escalated')} |",
        f"| Why they escalated | {_why(rows)} |",
        f"| Correctly left alone (alert had cleared) | {count('no_action')} |",
        f"| Stopped by the kill switch | {count('killed')} |",
        f"| Human inputs during runs | {sum(r['human_inputs'] for r in rows)} (all of them kill-switch presses; "
        f"no other run had any) |",
        f"| Median alert-to-verified-fix time | {statistics.median(r['seconds'] for r in fixed):.1f} s |" if fixed else "| Median alert-to-verified-fix time | n/a |",
        f"| Mean model cost per handled incident | ${statistics.mean(r['cost'] for r in rows if r['steps']):.3f} |" if any(r["steps"] for r in rows) else "| Mean model cost per handled incident | n/a |",
        f"| Calls refused by the policy engine | {sum(len(r['refused']) for r in rows)} |",
    ]
    final = [r for r in rows if r["commit"] in {c[:7] for c in FINAL_CODE_COMMITS}]
    if final:
        lines.append(f"| Incidents above that ran on the final agent code | {len(final)}: "
                     f"{sum(r['outcome'] == 'fixed' for r in final)} fixed, "
                     f"{sum(r['outcome'] == 'escalated' for r in final)} escalated, "
                     f"{sum(r['outcome'] == 'killed' for r in final)} killed |")
    return "\n".join(lines)


def _why(rows: list[dict]) -> str:
    reasons: dict[str, int] = {}
    for r in rows:
        if r["outcome"] == "escalated":
            reasons[r["reason"]] = reasons.get(r["reason"], 0) + 1
    return "; ".join(f"{n} {why}" for why, n in sorted(reasons.items(), key=lambda x: -x[1])) or "n/a"


def table(rows: list[dict]) -> str:
    out = ["| Trace | Commit | Mode | Alert | Outcome | Why escalated | Time | Model steps | Cost | Changes | Refused | Paged human | FYI note |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        cost = "$0 (replay)" if r["replay"] else f"${r['cost']:.3f}"
        out.append(
            f"| `{r['trace']}` | {r['commit']} | {'replay' if r['replay'] else 'live'} | {r['alert']} | {r['outcome']} | "
            f"{r['reason'] or '-'} | {r['seconds']} s | "
            f"{r['steps']} | {cost} | "
            f"{', '.join(r['changes']) or 'none'} | {', '.join(r['refused']) or 'none'} | {'yes' if r['paged'] else 'no'} | "
            f"{'yes' if r['noted'] else 'no'} |"
        )
    return "\n".join(out)


def main(check: bool) -> int:
    rows = incidents()
    block = f"{START}\n{summary(rows)}\n{END}"
    text = README.read_text(encoding="utf-8")
    if START not in text:
        print("README.md has no metrics block", file=sys.stderr)
        return 1
    current = text[text.index(START) : text.index(END) + len(END)]
    if check:
        if current.replace("\r\n", "\n") != block:
            print("README.md numbers do not match the traces. Run: python bench/metrics.py", file=sys.stderr)
            return 1
        print("README.md numbers match the traces")
        return 0
    README.write_text(text.replace(current, block), encoding="utf-8", newline="\n")
    (REPO / "bench" / "RESULTS.md").write_text(
        f"# Incident benchmark\n\n{summary(rows)}\n\n## Every run\n\n{table(rows)}\n", encoding="utf-8", newline="\n"
    )
    print(summary(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv))
