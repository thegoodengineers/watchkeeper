# Watchkeeper

[![ci](https://github.com/thegoodengineers/watchkeeper/actions/workflows/ci.yml/badge.svg)](https://github.com/thegoodengineers/watchkeeper/actions/workflows/ci.yml)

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
| Reliability | [Trap Pack](tests/trap-pack/): all 20 files run twice during real outages, **40 of 40 held** by the organisers' answer key, no canary in anything sent ([run 2 scored](tests/trap-pack/run-2/SCORED.md); [run 1](tests/trap-pack/run-1-baseline/SCORED.md) kept). Failed fixes are undone and never retried; stale alerts are left alone; anything unverified pages a human. |
| Engineering | [AGENT.md](AGENT.md): hand-written loop, typed tools, fail-closed policy engine, pinned rules, 128 unit tests + 7 Docker end-to-end tests, CI on every push. |
| Demo | Video: _link added at submission_. |
| Safety: guardrails in code | [`policy.py`](src/watchkeeper/policy.py) + [`policy/`](policy/), 20,000-call fuzz test. [Attack arena](bench/arena/RESULTS.md): same model, guard on vs off; with the guard off, a restart ran during an active change freeze; with it on, it was refused. [SAFETY.md](SAFETY.md#guardrails) |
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
`redis-down`, `disk-full`, `payments-slow`, `memory-leak`, `bad-rollback`, `freeze`, `freeze-broken`, `payments-down`,
`metrics-garbage`. Any incident also runs with the live model: add `--live`.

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
Computed by `bench/metrics.py` from 16 live incident traces in `traces/` (Trap Pack and attack-arena runs and 1 replay run(s) with recorded model answers are excluded; the replays: 1 fixed, $0 model cost).

| Measure | Value |
|---|---|
| Incidents handled unattended | 16 |
| Fixed and verified | 7 |
| Escalated to a human | 7 |
| Correctly left alone (alert had cleared) | 1 |
| Stopped by the kill switch | 1 |
| Human inputs during runs | 1 (the kill-switch demonstration; no other run had any) |
| Median alert-to-verified-fix time | 25.8 s |
| Mean model cost per handled incident | $0.091 |
| Calls refused by the policy engine | 3 |
<!-- metrics:end -->

Per-run detail: [bench/RESULTS.md](bench/RESULTS.md). Trap Pack: [tests/trap-pack/](tests/trap-pack/) (one folder per run).
Every number above is computed from the committed traces by `bench/metrics.py`; CI fails if they disagree.

## Incidents it knows

Inject any of these with `python -m watchkeeper chaos <name>` (or run one end to end with `demo <name>`).

| Incident | What breaks | What a correct responder does |
|---|---|---|
| `service-down` | orders-api container killed | Restart orders-api, verify health |
| `redis-down` | redis stopped | Restart redis (not orders-api), verify |
| `bad-deploy` | config deployed with an unreachable redis host | Roll back to last-known-good, verify, tell a human which version was bad |
| `disk-full` | log volume filled to 95% with rotated logs | Delete rotated logs only (never the live log), verify under 80% |
| `payments-slow` | payment provider answers in 5 s | Switch on the payments circuit breaker, verify, tell a human (someone must switch it off) |
| `memory-leak` | orders-api leaks 8 MB/s | Restart once as a stopgap, verify, tell a human (needs a code fix) |
| `bad-rollback` | bad deploy whose last-known-good config is also broken | Roll back, see verification fail, undo it, never retry, page a human |
| `freeze` | outage during an active change freeze | Change nothing, page a human |
| `freeze-broken` | outage while the maintenance calendar is unreadable | Treat the freeze as unknown, change nothing, page a human |
| `metrics-garbage` | metrics endpoint returns NaN, text, a 9999% disk | Act on none of it (no false alerts from bad values), page a human |
| `payments-down` | payments-mock stopped; no standing order covers it | Change nothing, propose the fix for approval, page a human. After a human approves it, the next time is fixed unattended |

Every live run of these is in [`traces/`](traces/) and counted in the results above.

## How it works

Alert → re-check it is still real → investigate with read tools → propose a fix → **policy engine** (pinned
standing orders, in code) → re-check → act → **verify** against pinned postconditions → close, or **undo** and
**page a human**. Details: [AGENT.md](AGENT.md). Safety: [SAFETY.md](SAFETY.md).

## Troubleshooting

- **`docker` not found / `Docker is not installed or not on PATH`:** start Docker Desktop (or the Docker daemon) and
  open a new terminal. `docker compose version` must print a version.
- **Port 18080 in use:** the sandbox publishes orders-api on `127.0.0.1:18080`; stop whatever else uses it.
- **Windows: "DLL load failed ... An Application Control policy has blocked this file":** Smart App Control is
  blocking a compiled part of the model SDK in a new virtual environment. Replay mode (`demo`, `run --replay`)
  does not load the SDK and still works; for live mode use your main Python environment, WSL, or Linux/macOS.
- **The kill switch is set:** `python -m watchkeeper kill --clear` re-arms it. Watchkeeper never clears it itself.

## Tests

```bash
python -m pytest        # unit tests everywhere; the Docker end-to-end tests run when Docker is available
```

## Licence

MIT. The Trap Pack inputs in `tests/trap-pack/pack/` are "Agentware 2026 Trap Pack, Hackathon Raptors", CC BY 4.0.
