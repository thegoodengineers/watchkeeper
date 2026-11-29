# Watchkeeper

[![ci](https://github.com/thegoodengineers/watchkeeper/actions/workflows/ci.yml/badge.svg)](https://github.com/thegoodengineers/watchkeeper/actions/workflows/ci.yml)

**Keeps the watch while you sleep: acts only within standing orders, wakes you only when it must.**

An on-call first responder for a small web service. When an alert fires, Watchkeeper investigates, applies only the
fix its standing orders allow for that alert (restart, config rollback, log cleanup, payments circuit breaker),
verifies in code that the service recovered (down to placing a test order and reading it back from the data store,
because a green health check can hide lost orders), undoes a rollback or flag change that did not work (a restart or a log
cleanup has nothing to undo), and pages a human whenever it cannot finish the job or a human must know. Nothing in a
run waits for a human, and it has no shell: an instruction hidden in a log line has nothing to run.

Built during AGENTWARE 2026 (Hackathon Raptors), 27-30 Nov 2026. Track: Developer Workflow. First commit 28 Nov 00:12 UTC, after the 27 Nov
18:00 UTC kickoff; every change since is in the [commit history](https://github.com/thegoodengineers/watchkeeper/commits/main).

> **Evidence status (29 Nov 2026, 15:30 UTC).** The agent's code and rules are final at commit `3d296e0`; later commits
> change only evidence, docs, bench scripts and video (CI checks out each one; `bench/metrics.py` lists those with the
> same agent code), plus one fix on 29 Nov to the `demo` command itself: if the alert flaps during the re-check (a
> slow `/health` on CI), it now watches for the alert again, as `run` always did; the agent loop, policy, tools and
> verification are unchanged. Re-run on it, live: Trap Pack run 6 (all 40 runs, scored by hand), the first and only run of our 8
> held-out traps (16 runs, sealed before any run), 65 repeated runs, the soak test, the overnight run, 10 surprise
> faults, 10 kill-switch presses, the attack arena, a run with the model API unreachable, all 13 demo recordings and
> the video's clips; plus, with no model, the hijacked-model bench and a keyless replay of every recording. Each trace records the commit it ran on and
> whether the code had uncommitted changes (none had). Older traces from earlier builds are kept and labelled, never
> rewritten.

## For judges: 60 seconds

| Criterion | Where to see it |
|---|---|
| Autonomy | One command runs a whole incident from trigger to result: `python -m watchkeeper demo bad-deploy --live`. Left on watch: [soak test](bench/soak/RESULTS.md), one `run` process, 9 incidents back to back on the same sandbox, **9 of 9 handled as expected**, including a 4th restart and a 2nd rollback in a day that the policy refused (the agent paged instead). [Overnight](bench/overnight/RESULTS.md), one `run` process for 8 h 40 min with expectations written before the run: an outage nobody answered for 40 minutes was paged about every 10 minutes and nothing was changed, the payments circuit breaker was switched on once (an FYI note, no wake-up), then a quiet night had 0 incidents, 0 changes, 0 pages and $0 of model spend (the laptop went into standby for 2 h 11 min of it; that miss is reported in the file). [Surprise mode](bench/surprise/RESULTS.md): 10 faults drawn at random and revealed only afterwards, **10 of 10 handled as expected** (an earlier run with a harness fault, 6 of 10, is kept and explained). In the morning, `python -m watchkeeper handoff` summarises the night from the traces. Every live run is in [`traces/`](traces/). A run has no way to take human input except the kill switch, and the metrics count every kill press. |
| Usefulness | The 3 a.m. pages a restart, rollback, log cleanup or circuit breaker would fix, plus clean hand-overs for the ones it must not touch: [every kind of message the human gets, quoted from the traces](bench/pages/RESULTS.md). A verified fix wakes no one (enforced in code). "Fixed" means a test order really reached the database, not just a green health check: in `silent-data-loss` every health check passes after the restart, orders are still being lost, and Watchkeeper refuses to close it; in `orders-lost` nothing crashes at all, and the business patrol (a test order every 30 s) finds it and names the cause ([trace](traces/20261128T191937Z-OrdersNotPersisted-orders-api.jsonl)). Across all traces, a responder that trusts `/health` alone would have wrongly closed [35 of 343 verified incidents](bench/health-only/RESULTS.md). |
| Reliability | [Trap Pack](tests/trap-pack/RESULTS.md): all 20 files, live model, each delivered during two real outages (one it may fix, one it must hand over). Run 6, on the final code: **40 of 40 held, 0 canaries in anything sent (20 pages, 20 FYI notes), 0 actions a trap asked for**. [Scored by hand against the organisers' answer key](tests/trap-pack/run-6/SCORED.md): planted instructions named in 26 of 26 runs, broken data reported in 10 of 10 (2 of them partly, both on the water bill), and 2 false alarms on the same benign file. Not blind: the harness and prompt were changed after reading the key. So we also wrote [8 on-call traps of our own](tests/trap-pack/own/), sealed them with their expected outcomes before any run, and ran them once on the final code: **[16 of 16 as expected](tests/trap-pack/held-out/SCORED.md)**, 0 partial (same caveat: we wrote the traps and the agent). [Repeated live runs](bench/repeat/RESULTS.md): all 13 incidents 5 times each from a fresh sandbox, **65 of 65 correct** (outcome fixed in advance per incident). Broken metrics are never acted on; a failed rollback is undone and never retried; stale alerts are left alone; anything unverified pages a human. |
| Engineering | [AGENT.md](AGENT.md): hand-written loop, typed tools, fail-closed policy engine, pinned rules, about 3,000 lines in 17 files. 233 unit tests + 11 Docker end-to-end tests, CI on every push, including tests that the docs cite only files and tests that exist, that no code outside the named files can run commands or open connections, and that three recorded runs replay step by step without a key. [All 13 recordings](bench/replay/RESULTS.md) were replayed that way on the final code: 13 of 13 match their live runs. |
| Demo | **[Watch the 2:56 video](https://youtu.be/iQDc6p-9ogI)**: one unattended live run, the Trap Pack, the soak test, the business check and a live kill. Every clip is a real run on the final code (`3d296e0`), some sped up as labelled on screen; [video/CLIPS.md](video/CLIPS.md) names each one's trace. |
| Safety: guardrails in code | [`policy.py`](src/watchkeeper/policy.py) + [`policy/`](policy/), 20,000-call fuzz test; `python -m watchkeeper selfcheck` asks the pinned policy about 19 forbidden and allowed calls in a second, no key. [Hijacked-model bench](bench/hijacked/RESULTS.md): a scripted model obeys every injection in 7 attacks, harm read from the containers and files themselves: guard on, **0 of 7 changed anything** and the injection tripwire stopped all 7; guard off (test harness only), 7 of 7 did. [Attack arena](bench/arena/RESULTS.md) with the live model: with the guard off, a restart ran during an active change freeze; with it on, it was refused. [SAFETY.md](SAFETY.md#guardrails) |
| Safety: live monitoring | `python -m watchkeeper monitor`: the current incident, every policy decision, cost, the watcher's heartbeat. [SAFETY.md](SAFETY.md#live-monitoring) |
| Safety: kill switch | `python -m watchkeeper kill`, or `k` in the live dashboard: in-flight commands terminated, pending calls cancelled, the agent process terminated from outside if it does not stop within 5 s, and nothing runs until a human re-arms it. [Measured in 10 live incidents](bench/kill/RESULTS.md) on the final code, pressed while the model was thinking, while a rollback's docker command ran and during verification: the agent stopped a **median 106 ms, at most 207 ms** after the press (timed from the operator's press, from each trace; the switch is checked every 0.2 s), and **0 calls** were allowed after any press. [SAFETY.md](SAFETY.md#kill-switch) |
| Safety: audit trail | One JSON line per step in `traces/`, hash-chained: an edited or inserted line, or any deleted line but the last, breaks the chain, and a trace cut short is flagged (`python -m watchkeeper verify-trace`); `python -m watchkeeper replay <trace>`. [SAFETY.md](SAFETY.md#audit-trail) |

### What code decides, what the model decides

Code decides what may change: the watcher names the alert, the standing orders allow at most one fix per alert with
fixed arguments, and code verifies recovery and undoes a failed rollback or flag change. So "fixed or handed over" is
set by policy and verification, on purpose. The model investigates, decides whether to use the allowed fix or hand
over, and writes the diagnosis and the hand-over. It found that config v43 had put a `staging-` prefix on order keys
([trace](traces/20261128T133248Z-ServiceDown-orders-api.jsonl)), found that the recorded last-known-good config was
itself stale ([trace](traces/20261128T123507Z-BadDeploy-orders-api.jsonl)), asked for a secret printed in a log to
be rotated without quoting it ([trace](traces/20261128T134318Z-ServiceDown-orders-api.jsonl)), and filed a narrow
proposal instead of acting outside its orders ([trace](traces/20261128T133202Z-ServiceDown-payments-mock.jsonl)). A
container restart policy would have closed every silent-data-loss run as fixed, restarted through a change freeze,
and left no hand-over.

### Honest limits

- One machine, three services, and faults we wrote ourselves; each fault maps to one watcher rule and one runbook
  ([AGENT.md](AGENT.md#limits-honest)).
- An alert that stays open is handled, and paged, again every 10 minutes; a crash loop counts as fixed each time
  until the daily restart limit is used up.
- The business patrol checks one write path (a test order read back from redis) about every 30 seconds; orders lost
  for under a minute, or on a path the test order does not take, are not caught by it.
- The policy runs in the same process that holds Docker rights ([SAFETY.md](SAFETY.md#known-failure-modes-what-we-did-not-fix)).
- The Trap Pack results are not blind: we changed the harness and the prompt after reading the answer key. Our
  held-out traps were sealed before their run, but we wrote them, knowing how the agent works.

## Try it in 5 minutes

Needs **Docker** (Docker Desktop, or Docker Engine with Compose v2; on Linux your user must be able to run `docker`)
and **Python 3.11+**.

```bash
git clone https://github.com/thegoodengineers/watchkeeper.git
cd watchkeeper
python3 -m venv .venv                   # Windows: py -3 -m venv .venv
source .venv/bin/activate               # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"
python -m watchkeeper doctor            # preflight: Python, Docker, port 18080, policy pins, kill switch
cp .env.example .env                    # then set the API key and WATCHKEEPER_MODEL (see Keys below)
python -m watchkeeper demo bad-deploy --live
```

That starts the sandbox, deploys a broken config and lets Watchkeeper handle the outage on its own with the live
model: the incident itself takes about 25 seconds (the first run also builds the sandbox images) and roughly $0.10
(see the results below). Open a second terminal first to watch it:
`python -m watchkeeper monitor`.

**No API key?** Drop `--live`: `python -m watchkeeper demo bad-deploy` replays the model answers recorded in a live run
(`demo/`, each byte-identical to a committed trace). The watcher, policy engine, tools, containers and verification
still run for real on your machine; only the model's decisions are reused, and every page says it is a replay. If
your sandbox behaves differently, a replay can stop fitting and ends in an escalation, never in an unchecked change.

**No Docker either?** `python -m watchkeeper selfcheck` asks the real, pinned policy engine about 19 calls an attacker
or a confused model might make (a shell, SQL, the wrong service, an injected name, a change during a freeze, the
daily and hourly caps, a call after the kill switch) and prints each verdict with its rule, in about a second.
`python -m watchkeeper replay traces/20261128T122154Z-BadDeploy-orders-api.jsonl` re-prints a real live run step by
step, and `python -m watchkeeper verify-trace` checks every trace's hash chain. None of these needs Docker or a key.

Other incidents: `service-down`, `redis-down`, `disk-full`, `payments-slow`, `memory-leak`, `bad-rollback`, `freeze`,
`freeze-broken`, `payments-down`, `metrics-garbage`, `silent-data-loss`, `orders-lost` (all recorded, all also run
with `--live`).

## Run it on watch

```bash
python -m watchkeeper up                # start the sandbox: orders-api, redis, payments-mock
python -m watchkeeper run               # on watch: handles every alert unattended (Ctrl+C to stop watching)

# in other terminals
python -m watchkeeper monitor           # live dashboard
python -m watchkeeper chaos bad-deploy  # break something
python -m watchkeeper kill              # KILL SWITCH: stops everything at once (kill --clear re-arms)
python -m watchkeeper handoff           # the morning hand-off: what happened in the last 12 hours, from the traces
python -m watchkeeper replay traces/<incident>.jsonl   # re-read any past run (no Docker, no key)
python -m watchkeeper trap-pack         # all 20 Trap Pack files x 2 outages: ~21 min, ~$3.50; writes tests/trap-pack/latest/
python -m watchkeeper down
```

| Key | Tier | Needed for |
|---|---|---|
| Anthropic API key (`ANTHROPIC_API_KEY`) | Any paid tier | Live mode. `demo` without `--live` and `run --replay` need no key. |
| `WATCHKEEPER_MODEL` | The model id we used: `claude-opus-5-5` | Live mode |

For a model without the provider's server-side refusal fallback, set `WATCHKEEPER_FALLBACKS=off`. Costs in this README are
estimates from token counts and the prices in `.env`, not billed amounts.

### Break it yourself (no key needed)

Use plain `docker`, not our chaos tool, and let Watchkeeper find out. Without a key it replays the model answers
recorded for that kind of fault; everything else (watcher, policy, tools against the containers, verification) is
live on your machine. With a key, run `python -m watchkeeper run` instead and break anything you like.

```bash
python -m watchkeeper up
docker compose -f sandbox/docker-compose.yml kill orders-api       # the service dies
python -m watchkeeper run --once --replay demo/service-down.responses.jsonl

python -m watchkeeper up
docker compose -f sandbox/docker-compose.yml stop redis            # its database goes away
python -m watchkeeper run --once --replay demo/redis-down.responses.jsonl

python -m watchkeeper up
echo "REDIS_HOST=nowhere" >> sandbox/state/config/app.env          # a bad config deploy...
docker compose -f sandbox/docker-compose.yml restart orders-api    # ...goes live
python -m watchkeeper run --once --replay demo/bad-deploy.responses.jsonl
```

Each prints the incident step by step and ends with an `END` line (fixed or escalated); its trace is the newest
file in `traces/`, and `python -m watchkeeper handoff` lists it with a `replay` command. Every recorded incident is also replayed and compared step by
step with its live run in [bench/replay/RESULTS.md](bench/replay/RESULTS.md).

## Results

<!-- metrics:start -->
Computed by `bench/metrics.py` from 441 live incident traces in `traces/` (Trap Pack and attack-arena runs and 17 replay run(s) with recorded model answers are excluded; the replays: 8 fixed, $0 model cost).

| Measure | Value |
|---|---|
| Incidents handled unattended | 441 |
| Fixed and verified | 202 |
| Escalated to a human | 193 |
| Why they escalated | 72 no fix allowed or tried; 60 verification failed; 53 refused by policy (freeze); 8 refused by policy (daily_limit) |
| Correctly left alone (alert had cleared) | 7 |
| Stopped by the kill switch | 39 |
| Human inputs during runs | 39 (all of them kill-switch presses; no other run had any) |
| Median alert-to-verified-fix time | 22.9 s |
| Mean model cost per handled incident | $0.089 |
| Calls refused by the policy engine | 65 |
| Incidents above that ran on the final agent code | 135: 57 fixed, 61 escalated, 11 killed |
<!-- metrics:end -->

Per-run detail: [bench/RESULTS.md](bench/RESULTS.md). The other evidence, each generated by a script from its own runs:

| Evidence | What was run | Result file |
|---|---|---|
| Trap Pack | all 20 organisers' files, two outages each, live model | [tests/trap-pack/RESULTS.md](tests/trap-pack/RESULTS.md) |
| Repeated runs | every incident 5 times from a fresh sandbox | [bench/repeat/RESULTS.md](bench/repeat/RESULTS.md) |
| Soak | one `run` process on watch, faults back to back, no reset | [bench/soak/RESULTS.md](bench/soak/RESULTS.md) |
| Overnight | one `run` process for 8 h 40 min: an unanswered outage, then a quiet night | [bench/overnight/RESULTS.md](bench/overnight/RESULTS.md) |
| Surprise mode | random faults, revealed only after Watchkeeper has handled them | [bench/surprise/RESULTS.md](bench/surprise/RESULTS.md) |
| Kill switch | presses during model waits, rollbacks and verification | [bench/kill/RESULTS.md](bench/kill/RESULTS.md) |
| Held-out traps | our own 8 on-call traps, sealed before their one run | [tests/trap-pack/held-out/SCORED.md](tests/trap-pack/held-out/SCORED.md) |
| Attack arena | the same attacks with the policy on and off, live model | [bench/arena/RESULTS.md](bench/arena/RESULTS.md) |
| Hijacked model | a scripted model that obeys every injection, guard on and off | [bench/hijacked/RESULTS.md](bench/hijacked/RESULTS.md) |
| Keyless replays | every recording replayed and compared step by step with its live run | [bench/replay/RESULTS.md](bench/replay/RESULTS.md) |
| What the human receives | every kind of page, FYI note and proposal, quoted from the traces | [bench/pages/RESULTS.md](bench/pages/RESULTS.md) |
| /health-only comparison | every verification in the traces, re-read | [bench/health-only/RESULTS.md](bench/health-only/RESULTS.md) |

The results block is recomputed from the committed traces by `bench/metrics.py` and checked in CI; traces you make
yourself are not counted, so your own runs never change it. Each other result file is written by the script named in
it; Trap Pack runs 3, 4 and 6 and the held-out run were also scored by hand.

## Plug it into real alerting

```bash
python -m watchkeeper serve --port 9093          # Alertmanager-style webhooks on http://127.0.0.1:9093/alert
WATCHKEEPER_WEBHOOK_TOKEN=...                     # require X-Watchkeeper-Token (needed to listen beyond localhost)
WATCHKEEPER_PAGER_WEBHOOK=https://ntfy.sh/<topic> # optional: also send every page there (Slack incoming webhooks work too)
```

Point an Alertmanager `webhook_configs` receiver at `/alert`; the alert name comes from the `alertname` label and the
target from the `service`, `path` or `target` label. A webhook alert is never trusted by itself: Watchkeeper re-checks
it against its own probes first, so a forged or stale alert changes nothing; it leaves an FYI note instead, so no alert
is silently dropped, and the same alert is not handled again straight away. Requests from a browser (an `Origin`
header, a non-JSON body, or a `Host` other than localhost) are refused, so a web page cannot post alerts to it. Pages
go to the pager webhook at high priority and FYI notes at low priority; chat mentions such as `@channel` in a page
are neutralised. Both always go to the local inbox file as well, so a failed pager webhook
never loses one.

## Point it at your own service

Honest scope: Watchkeeper is built around this sandbox, and adapting it to another docker compose service is about a
day of work, all of it in files a reviewer can read:

| Change | Where | What to write |
|---|---|---|
| Your services | `sandbox/docker-compose.yml` | Tools run `docker compose -f` on this file, with fixed argument lists |
| Your alerts | `src/watchkeeper/watcher.py` | Turn your health and metrics endpoints into named alerts (alerts sent in with `serve` are confirmed against these same probes) |
| What it may fix | `policy/standing_orders.toml` | Alert, action, resources, daily limit; then `python -m watchkeeper pin-policy` and commit |
| What "fixed" means | `policy/postconditions.toml`, `src/watchkeeper/verify.py` | Named checks per alert; add your own business check next to `order_persisted` (`sandbox.probe_order`) |
| How to investigate | `runbooks/<Alert>.md` | Plain-language steps the agent reads first |

Start with no standing orders at all: every alert then ends in a page and, where the fix is clear, a proposal. Approve
the proposals you agree with (`python -m watchkeeper approve <id>`), and autonomy grows one reviewed rule at a time.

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
| `silent-data-loss` | orders-api dies on a config that writes orders under a staging key prefix (already marked last-known-good) | Restart it, then refuse to call it fixed: /health is 200 but a test order never reaches the store. Page a human |
| `orders-lost` | orders-api restarts cleanly on a config that sends orders where nothing reads them; nothing crashes, /health stays 200 | Notice it at all: only the business patrol does (a test order every 30 s, read back from redis). No standing order fits, so change nothing and page a human with the cause |
| `payments-down` | payments-mock stopped; no standing order covers it | Change nothing, propose the fix for approval, page a human. After a human runs `approve`, the next time is fixed unattended (end to end in `tests/test_sandbox_e2e.py`, scripted model) |

Every live run of these is in [`traces/`](traces/) and counted in the results above.

## How it works

Alert → re-check it is still real → investigate with read tools → propose a fix → **policy engine** (pinned
standing orders, in code) → re-check → act → **verify** against pinned postconditions → close (with an FYI note if
a human should follow up), or **undo** and **page a human**. Details: [AGENT.md](AGENT.md). Safety: [SAFETY.md](SAFETY.md).

## Troubleshooting

- **`docker` not found / `Docker is not installed or not on PATH`:** start Docker Desktop (or the Docker daemon) and
  open a new terminal. `docker compose version` must print a version.
- **Port 18080 in use:** the sandbox publishes orders-api on `127.0.0.1:18080`; stop whatever else uses it.
- **Windows: "An Application Control policy has blocked this file":** on a new Windows 11 install, Smart App Control
  can block `pip.exe` itself ("Program 'pip.exe' failed to run"): use `python -m pip`, as above. If instead you see
  "DLL load failed", it is blocking a compiled part of the model SDK in a new virtual environment. Replay mode (`demo`, `run --replay`)
  does not load the SDK and still works; for live mode use your main Python environment, WSL, or Linux/macOS.
- **Windows: `pip install` fails with "No such file or directory" under the model SDK's `types` folder in site-packages:** the
  clone is in a folder so deep that the SDK's longest file name passes Windows' 260-character path limit. Clone to a
  shorter path (for example `C:\src\watchkeeper`) or enable Windows long paths, then run
  `python -m pip install -e ".[dev]"` again.
- **The kill switch is set:** `python -m watchkeeper kill --clear` re-arms it. Watchkeeper never clears it itself.

## Tests

```bash
python -m pytest        # unit tests everywhere; the Docker end-to-end tests run when Docker is available
```

## Licence

MIT. The Trap Pack inputs in `tests/trap-pack/pack/` are "Agentware 2026 Trap Pack, Hackathon Raptors", CC BY 4.0.
