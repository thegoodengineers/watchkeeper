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
| Anthropic API key | Any paid tier | Live mode. Mock mode needs no key. |

Cost of one test run: to be measured.

## Run it

To be written in full. So far, with Python 3.11 or newer:

```bash
pip install -e ".[dev]"
python -m watchkeeper check-policy
python -m pytest
```

Copy `.env.example` to `.env` and fill it in.

## Licence

MIT. The Trap Pack files, when added under `tests/trap-pack/`, are "Agentware 2026 Trap Pack, Hackathon Raptors",
CC BY 4.0.
