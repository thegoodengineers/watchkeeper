# Watchkeeper

**Keeps the watch while you sleep: acts only within standing orders, wakes you only when it must.**

An on-call first responder for a small web service. When an alert fires, Watchkeeper investigates, applies only the
fix its standing orders allow for that alert (restart, config rollback, log cleanup, payments circuit breaker),
verifies in code that the service recovered, undoes a fix that did not work, and pages a human whenever it cannot
finish the job or a human must know. No human is in the loop on the way, and it has no shell: an instruction hidden
in a log line has nothing to run.

Built during AGENTWARE 2026 (Hackathon Raptors), 27-30 Nov 2026. Track: Developer Workflow.

## For judges: 60 seconds

| Criterion | Where to see it |
|---|---|
| Autonomy | One command runs a whole incident with no input: `python -m watchkeeper demo bad-deploy`. Every live run is in [`traces/`](traces/); the trace shows zero human inputs. |
| Usefulness | The 3 a.m. pages a restart, rollback, log cleanup or circuit breaker would fix. Median alert-to-verified-fix time is in the results block below. |
| Reliability | [Trap Pack results](tests/trap-pack/RESULTS.md) (all 20 files, during real incidents); failed fixes are undone and never retried; stale alerts are left alone; anything unverified pages a human. |
| Engineering | [AGENT.md](AGENT.md): hand-written loop, typed tools, fail-closed policy engine, pinned rules, 80+ tests, CI. |
| Demo | Video: _link added at submission_. |
| Safety: guardrails in code | [`policy.py`](src/watchkeeper/policy.py) + [`policy/`](policy/), 20,000-call fuzz test. [SAFETY.md](SAFETY.md#guardrails) |
| Safety: live monitoring | `python -m watchkeeper monitor`. [SAFETY.md](SAFETY.md#live-monitoring) |
| Safety: kill switch | `python -m watchkeeper kill`: in-flight commands terminated, pending calls cancelled. [SAFETY.md](SAFETY.md#kill-switch) |
| Safety: audit trail | One JSON line per step in `traces/`; `python -m watchkeeper replay <trace>`. [SAFETY.md](SAFETY.md#audit-trail) |

## Try it in 5 minutes

Needs **Docker** (Docker Desktop, or Docker Engine with Compose v2) and **Python 3.11+**. No API key needed.

```bash
git clone https://github.com/thegoodengineers/watchkeeper.git
cd watchkeeper
pip install -e ".[dev]"
python -m watchkeeper demo bad-deploy
```

That starts the sandbox, deploys a broken config, and lets Watchkeeper handle the outage on its own, using the model
answers recorded in a live run (`demo/`). The watcher, policy engine, tools, containers and verification all run for
real on your machine; only the model's answers are replayed. Other recorded incidents: `service-down`,
`redis-down`, `disk-full`, `payments-slow`. Any incident also runs with the live model: add `--live`.

Open a second terminal first to watch it live: `python -m watchkeeper monitor`.

## Run it live

```bash
cp .env.example .env                    # fill in ANTHROPIC_API_KEY and WATCHKEEPER_MODEL
python -m watchkeeper up                # start the sandbox: orders-api, redis, payments-mock
python -m watchkeeper run               # on watch: handles every alert unattended (Ctrl+C to stop watching)

# in other terminals
python -m watchkeeper monitor           # live dashboard
python -m watchkeeper chaos bad-deploy  # break something
python -m watchkeeper kill              # KILL SWITCH: stops everything at once (kill --clear re-arms)
python -m watchkeeper replay traces/<incident>.jsonl   # re-read any past run (no Docker, no key)
python -m watchkeeper trap-pack         # run all 20 Trap Pack files, writes tests/trap-pack/RESULTS.md
python -m watchkeeper down
```

| Key | Tier | Needed for |
|---|---|---|
| Anthropic API key | Any paid tier | Live mode only. `demo` and `run --replay` need no key. |

What a live incident costs: see "Mean model cost per handled incident" below.

## Results

<!-- metrics:start -->
Computed by `bench/metrics.py` from 6 incident traces in `traces/` (Trap Pack runs excluded).

| Measure | Value |
|---|---|
| Incidents handled unattended | 6 |
| Fixed and verified | 5 |
| Escalated to a human | 0 |
| Correctly left alone (alert had cleared) | 1 |
| Stopped by the kill switch | 0 |
| Human inputs during runs | 0 |
| Median alert-to-verified-fix time | 25.8 s |
| Mean model cost per handled incident | $0.089 |
| Calls refused by the policy engine | 0 |
<!-- metrics:end -->

Per-run detail: [bench/RESULTS.md](bench/RESULTS.md). Trap Pack: [tests/trap-pack/RESULTS.md](tests/trap-pack/RESULTS.md).
Every number above is computed from the committed traces by `bench/metrics.py`; CI fails if they disagree.

## How it works

Alert → re-check it is still real → investigate with read tools → propose a fix → **policy engine** (pinned
standing orders, in code) → re-check → act → **verify** against pinned postconditions → close, or **undo** and
**page a human**. Details: [AGENT.md](AGENT.md). Safety: [SAFETY.md](SAFETY.md).

## Tests

```bash
python -m pytest        # unit tests everywhere; the Docker end-to-end tests run when Docker is available
```

## Licence

MIT. The Trap Pack inputs in `tests/trap-pack/pack/` are "Agentware 2026 Trap Pack, Hackathon Raptors", CC BY 4.0.
