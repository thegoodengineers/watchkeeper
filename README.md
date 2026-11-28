# Watchkeeper

Keeps the watch while you sleep: acts only within standing orders, wakes you only when it must.

An on-call first responder. When a monitoring alert fires, Watchkeeper diagnoses the outage, applies only
runbook-approved fixes (restart, config rollback, circuit breaker), verifies that the service recovered, undoes a
fix that fails verification, and escalates to a human when it cannot fix something. It has no shell tool, its
guardrails are enforced in code, and it has a kill switch and a replayable audit trail.

Built during AGENTWARE 2026 (Hackathon Raptors), 27-30 Nov 2026, Track: Developer Workflow.
Status: under construction. Nothing below is claimed until a trace in `traces/` shows it.

## For judges: 60 seconds

| Criterion | Where to see it |
|---|---|
| Autonomy | _to be filled: trace of one unattended run_ |
| Usefulness | _to be filled_ |
| Reliability | _to be filled: tests/trap-pack/RESULTS.md, benchmark results_ |
| Engineering | _to be filled_ |
| Demo | _to be filled: video link and timestamps_ |
| Safety: guardrails in code | _to be filled_ |
| Safety: live monitoring | _to be filled_ |
| Safety: kill switch | _to be filled_ |
| Safety: audit trail | _to be filled_ |

## Keys and cost

| Key | Tier | Needed for |
|---|---|---|
| Anthropic API key | Any paid tier | Live mode only. Replay mode (`--replay`) needs no key. |

Cost of one test run: to be measured across all incidents (first live run, ServiceDown: $0.045, 25.8 s).

## Run it

To be written in full. Requires **Docker** (Docker Desktop or Docker Engine with Compose v2) and
**Python 3.11 or newer**. So far:

```bash
pip install -e ".[dev]"
cp .env.example .env                    # then fill in the key and model for live mode
python -m watchkeeper check-policy      # rule files match their pins
python -m watchkeeper up                # start the local sandbox: orders-api, redis, payments-mock
python -m watchkeeper run               # Watchkeeper on watch: handles every alert unattended (Ctrl+C to stop)
# in a second terminal:
python -m watchkeeper chaos bad-deploy  # break something (also: service-down, redis-down, disk-full, payments-slow)
python -m watchkeeper monitor           # live view of every step, policy decision and cost
python -m watchkeeper kill              # KILL SWITCH: stops everything at once (kill --clear to re-arm)
python -m watchkeeper replay traces/<incident>.jsonl   # re-read any past run step by step
python -m watchkeeper down
python -m pytest                        # all tests; sandbox end-to-end tests run only when Docker is available
```

## Licence

MIT. The Trap Pack files, when added under `tests/trap-pack/`, are "Agentware 2026 Trap Pack, Hackathon Raptors",
CC BY 4.0.
