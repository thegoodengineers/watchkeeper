"""Re-record the no-key demos from live runs on the current commit, so `demo <incident>` replays answers the shipped
build actually gave.

    python bench/record_demos.py                  # every incident in watchkeeper.demo.INCIDENTS
    python bench/record_demos.py bad-deploy       # just these

For each incident: run `python -m watchkeeper demo <incident> --live`, then copy that run's recorded model answers
(`traces/<id>.responses.jsonl`) to `demo/<incident>.responses.jsonl`. The trace stays in traces/ as the source.
Refuses to run on a working tree with uncommitted code, since the recording would not match any commit.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from watchkeeper.demo import INCIDENTS  # noqa: E402


def main(only: list[str]) -> int:
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no", "--", "src", "sandbox", "policy",
                            "runbooks"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    if dirty:
        print(f"uncommitted code or rules; commit first:\n{dirty}")
        return 1
    env = {**os.environ, "PYTHONPATH": str(REPO / "src"), "PYTHONIOENCODING": "utf-8"}
    for incident in only or list(INCIDENTS):
        before = set((REPO / "traces").glob("*.responses.jsonl"))
        r = subprocess.run([sys.executable, "-m", "watchkeeper", "demo", incident, "--live"], cwd=REPO, env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        outcome = next((l for l in r.stdout.splitlines() if l.startswith("Outcome:")), "no outcome line")
        new = sorted(set((REPO / "traces").glob("*.responses.jsonl")) - before)
        if r.returncode not in (0, 1) or len(new) != 1:
            print(f"{incident}: FAILED ({r.returncode}, {len(new)} new recordings)\n{r.stderr[-800:]}")
            continue
        shutil.copyfile(new[0], REPO / "demo" / f"{incident}.responses.jsonl")
        print(f"{incident}: {outcome}  <- {new[0].name}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
