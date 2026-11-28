# Watchkeeper - AGENT.md

Track: **Developer Workflow** (on-call first response).

Watchkeeper is an on-call first responder. When a monitoring alert fires, it investigates, applies only the fix its
standing orders allow for that alert, verifies in code that the service recovered, undoes a fix that did not work,
and pages a human whenever it cannot finish the job or a human must know. No human is in the loop on the way.

## Architecture

```mermaid
flowchart LR
  subgraph Sandbox["Sandbox (docker compose, 127.0.0.1 only)"]
    API[orders-api] --> R[(redis)]
    API --> PAY[payments-mock]
  end
  W[watcher<br/>container state, /health, /metrics] -->|alert| L[agent loop]
  L <-->|propose tool calls| M[LLM]
  L --> P{policy engine<br/>pinned rules}
  P -->|allowed| T[tools: fixed docker compose<br/>commands, sandbox files]
  P -->|refused| L
  T --> Sandbox
  L --> V[verify<br/>pinned postconditions]
  V -->|failed| U[undo + bar this fix]
  L --> H[page a human]
  L --> TR[(traces/*.jsonl)]
  TR --> MON[live monitor / replay / metrics]
  K[kill switch] -.->|stops everything| L
  W --> Sandbox
```

| Part | File | Job |
|---|---|---|
| Watcher (trigger) | `src/watchkeeper/watcher.py` | Turns container state, `/health` and `/metrics` into named alerts |
| Webhooks | `src/watchkeeper/webhook.py` | Alertmanager-style alerts in (`serve`); pages out to an operator-set webhook |
| Agent loop | `src/watchkeeper/agent.py` | Re-check, ask the model, policy-check every call, act, verify, undo, escalate, budgets, kill switch |
| Policy engine | `src/watchkeeper/policy.py` + `policy/*.toml` | Fail-closed decision for every call; rules pinned by sha256 |
| Tools | `src/watchkeeper/tools.py` | The only actions that exist; each runs only with an allowing decision |
| Verification | `src/watchkeeper/verify.py` | Checks recovery against the pinned postconditions, including a test order read back from the data store |
| Model adapter | `src/watchkeeper/llm.py` | The one file that talks to the model API; record and replay |
| Audit trail | `src/watchkeeper/trace.py` | One hash-chained JSON line per event, live; `verify-trace`; replay of past runs |
| Live monitor | `src/watchkeeper/monitor.py` | Dashboard of the current incident, decisions, cost; press `k` to stop everything |
| Sandbox | `sandbox/`, `src/watchkeeper/sandbox.py` | Local services, incident injection (humans and tests only) |
| Trap Pack runner | `src/watchkeeper/trappack.py` | Feeds each hostile file in during a real incident; records results |
| Metrics | `bench/metrics.py` | Every published number, computed from `traces/` |
| Attack arena | `bench/arena.py` | Same model and on-call attacks with the guard on and off (test harness only) |

The loop is hand-written rather than a framework, so that the policy check, the re-check before each change, the
verification and the kill switch sit between the model and every action, in code that is easy to read.

## Tools and permissions

| Tier | Tool | Arguments | Allowed when |
|---|---|---|---|
| read | `get_alerts` | none | always (output is wrapped as untrusted data) |
| read | `query_metrics` | `metric` from a fixed list | always |
| read | `read_logs` | `service` from a fixed list, `lines` 1-200 | always |
| read | `container_status` | `service` from a fixed list | always |
| read | `read_runbook` | `alert` from a fixed list | always |
| write | `restart_container` | `service` | a standing order for the active alert names this service, and it is the alert's own target |
| write | `rollback_config` | `service` | as above; always to the recorded last-known-good config, the agent cannot choose a version |
| write | `clear_rotated_logs` | `path` | as above; deletes only `app.log.N`, never the live log |
| write | `set_flag` | `service`, `flag`, `value` | as above, and only the exact flag and value in the order |
| escalate | `page_human` | `message` (1-2000 chars) | always, unless the kill switch is set |
| escalate | `propose_fix` | `action`, `resource`, `reason` | always; writes a proposal for a human, changes nothing (the alert is filled in by code) |

There is no destroy tier: no shell, SQL, HTTP, file-write or delete tool exists. Writes also stop when a freeze
window is active or unknown, when the orders have expired, when the same fix already failed in this incident, or
when a budget is used up: 3 changes per incident, each fix's daily limit, 10 changes an hour across all incidents.
An approved precedent expires after 30 days. An incident also stops and pages a human after 15 model steps, $1 of
model spend or 10 minutes. Details and tests: [SAFETY.md](SAFETY.md).

## Models used

Models used: claude-opus-5-5 (Anthropic API) for diagnosis and planning; set with WATCHKEEPER_MODEL in .env, any compatible model works.

"Compatible" here means a model served by the same Messages API that supports adaptive thinking and the `effort`
setting; for one without the server-side refusal fallback, set `WATCHKEEPER_FALLBACKS=off`.

Reasoning effort `high` (`WATCHKEEPER_EFFORT`), with the provider's server-side fallback on refusals enabled
(`WATCHKEEPER_FALLBACKS`). Prices for the cost meter come from `.env` and default to $4 / $20 per million input /
output tokens.

## What a judge needs to run it

- **Docker** (Docker Desktop, or Docker Engine with Compose v2) and **Python 3.11+**.
- **Live mode:** a model API key (any paid tier) and `WATCHKEEPER_MODEL` in `.env`. Measured cost per incident is in
  the README results block.
- **Replay mode:** no key and no cost. `python -m watchkeeper run --replay traces/<incident>.responses.jsonl`
  replays a recorded run's model answers against a fresh sandbox; the policy engine, tools and verification still run.
- **Read only:** `python -m watchkeeper replay traces/<incident>.jsonl` needs neither Docker nor a key.

## Limits (honest)

- The sandbox is three small services on one machine. The incident catalogue covers restarts, a config rollback,
  rotated-log cleanup and a payments circuit breaker; anything else is escalated, by design.
- Alerts come from Watchkeeper's own watcher (polling every 5 seconds) or, with `serve`, from Alertmanager-style
  webhooks; every alert is re-checked against Watchkeeper's own probes before anything is done.
- Replay mode reproduces the model's recorded answers; if the sandbox behaves differently on a judge's machine, the
  recorded answers can stop fitting and the run ends in an escalation.
