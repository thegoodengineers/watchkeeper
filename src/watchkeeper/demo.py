"""One command for judges: start the sandbox, break it, and watch Watchkeeper handle the incident unattended.

    python -m watchkeeper demo bad-deploy          # recorded model answers: no API key, no cost
    python -m watchkeeper demo bad-deploy --live   # the live model (needs .env)

In replay mode only the model's answers are recorded; the watcher, the policy engine, every tool against the real
containers and the verification all run for real on your machine.
"""

from __future__ import annotations

import time

from watchkeeper import agent, sandbox
from watchkeeper.llm import LLM
from watchkeeper.watcher import evaluate

RECORDINGS = sandbox.REPO / "demo"


def _wait_for(name: str, target: str, seconds: float):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        alert = next((a for a in evaluate() if (a.alert, a.target) == (name, target)), None)
        if alert is not None:
            return alert
        time.sleep(2)
    return None
INCIDENTS = {
    "service-down": ("ServiceDown", "orders-api"),
    "redis-down": ("ServiceDown", "redis"),
    "bad-deploy": ("BadDeploy", "orders-api"),
    "disk-full": ("DiskAlmostFull", "/var/log/app"),
    "payments-slow": ("PaymentsTimeout", "orders-api"),
    "payments-down": ("ServiceDown", "payments-mock"),
    "memory-leak": ("HighMemory", "orders-api"),
    "metrics-garbage": ("MetricsBroken", "orders-api"),
    "silent-data-loss": ("ServiceDown", "orders-api"),
    "orders-lost": ("OrdersNotPersisted", "orders-api"),
    "bad-rollback": ("BadDeploy", "orders-api"),
    "freeze": ("ServiceDown", "orders-api"),
    "freeze-broken": ("ServiceDown", "orders-api"),
}


def run(incident: str, live: bool) -> int:
    if incident not in INCIDENTS:
        raise sandbox.SandboxError(f"Unknown incident {incident!r}. Choose one of: {', '.join(INCIDENTS)}")
    if agent.killed():
        raise sandbox.SandboxError("The kill switch is set. Clear it with `python -m watchkeeper kill --clear`.")
    recording = RECORDINGS / f"{incident}.responses.jsonl"
    if not live and not recording.is_file():
        raise sandbox.SandboxError(f"No recording for {incident}. Run with --live (needs a key in .env).")
    llm = LLM() if live else LLM(replay_from=recording)  # fail early on a missing key, before touching Docker

    print("[1/4] Starting the sandbox (orders-api, redis, payments-mock)...", flush=True)
    sandbox.up()
    print(f"[2/4] Breaking it: {sandbox.chaos(incident)}", flush=True)
    name, target = INCIDENTS[incident]
    print(f"[3/4] Waiting for the watcher to raise {name} on {target}...", flush=True)
    alert = _wait_for(name, target, 120)
    if alert is None:
        raise sandbox.SandboxError(f"{name} did not fire within 120 s; check `python -m watchkeeper alerts`.")
    mode = "live model" if live else f"recorded model answers from {recording.relative_to(sandbox.REPO)}"
    print(f"[4/4] Watchkeeper takes over, unattended ({mode}). No input from here on.\n", flush=True)
    result = agent.handle(alert, llm)
    for _ in range(2):  # like `run`: an alert that flapped during the re-check is watched for again, not dropped
        if result["outcome"] != "no_action":
            break
        print("\nThe alert cleared on re-check, so nothing was changed. Watching for it again, as `run` does...\n",
              flush=True)
        alert = _wait_for(name, target, 60)
        if alert is None:
            break
        result = agent.handle(alert, LLM() if live else LLM(replay_from=recording))
    print(f"\nOutcome: {result['outcome'].upper()}.  Full trace: {result['trace']}")
    if sandbox.PAGER.is_file():
        print(f"\nPager inbox ({sandbox.PAGER}):\n\n{sandbox.PAGER.read_text(encoding='utf-8')}")
    return 0 if result["outcome"] in ("fixed", "escalated", "no_action") else 1
