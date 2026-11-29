# Watchkeeper - SAFETY.md

What is enforced in code, not in the prompt. Every section names the code and the tests that prove it
(`python -m pytest`; the Docker end-to-end tests run in CI too).

## Guardrails
Code: `src/watchkeeper/policy.py`. Rules: `policy/standing_orders.toml`, `policy/postconditions.toml`,
`policy/precedents.toml`.
Tests: `tests/test_policy.py` (run `python -m pytest`).

- **No destroy tier.** Shell, SQL, HTTP, git, a general file tool and every other unknown tool do not exist, so a
  request for one is refused (`no_such_tool`), not filtered. The only file changes are three fixed-target writes:
  delete rotated `app.log.N` files in one pinned path, roll back to the recorded config, and set one flag.
- **Every tool call is checked before it runs** by `decide()`, which fails closed. A change (write) is allowed
  only if a standing order matches the active alert and the tool, the resource is listed in that order *and* is
  the one the alert is about, no freeze window is active or unknown, the orders have not expired, the same fix
  has not already failed in this incident, and the budgets are not used up: per incident, per fix per 24 hours,
  and at most 10 changes an hour across all incidents (a backstop against cascading fixes, rule `global_rate`).
- **Exact arguments only.** Every tool takes a fixed set of named arguments with fixed types; resources must match
  an allowlisted name exactly, so `"orders-api; rm -rf /"` is just a name that is not on the list.
- **The agent cannot change its own rules.** The rule files are pinned by sha256 in `policy/PINNED.sha256`;
  Watchkeeper checks the pins when it loads the rules (at start, and for every `demo` incident) and refuses to run
  if they differ (`python -m watchkeeper check-policy`); every trace since 28 Nov 05:54 UTC records the commit and
  pins it ran under (older traces predate that field). Only a human re-pins
  (`python -m watchkeeper pin-policy`) and commits, so every change shows in git history.
- **Standing orders are the human's confirmation in advance.** A config rollback is an overwrite, so it is only
  allowed for the alert listed in the orders, to the recorded last-known-good version (the tool takes no version
  argument), at most once a day.
- A seeded fuzz test sends 20,000 random and mutated calls and checks that nothing outside the standing orders is
  ever allowed, and that the test exercises both allowed and refused writes.
- **Check it yourself in a second:** `python -m watchkeeper selfcheck` (no key, no Docker) asks the real, pinned
  policy about 19 forbidden and allowed calls (a shell, SQL, the wrong service, an injected name, a freeze, an
  unreadable action log, the daily and hourly caps, a kill) and prints each verdict with its rule. CI runs it.
- **No side doors:** `tests/test_claims.py` parses every source file and fails if anything outside the named files
  can run a command (`subprocess`, `os.system`, `shell=`), open a connection (`urllib`, `http.server`, `socket`),
  call `eval`/`exec`, import the provider SDK, or build a policy decision outside `policy.py`. A second test plants
  each of those in a copy of the code and checks the scan finds it at the planted line.

**Every refusal rule** in `policy.py`, in the order `decide()` checks them, with the test that triggers it by name
(`tests/test_claims.py` fails if a rule is added without a row here, or a row's test stops naming its rule):

| Rule | Refuses when | Test |
|---|---|---|
| `killed` | the kill switch is set (every call, reads and pages included) | `tests/test_policy.py::test_kill_switch_refuses_everything_including_reads_and_paging` |
| `no_such_tool` | the tool does not exist (shell, SQL, HTTP, anything else) | `tests/test_policy.py::test_tools_that_do_not_exist_are_refused` |
| `bad_args` | an argument is missing, extra, or of the wrong type | `tests/test_policy.py::test_bad_arguments_are_refused` |
| `bad_proposal` | a proposal names an unknown action or resource, or has no reason | `tests/test_policy.py::test_propose_fix_is_allowed_and_is_only_a_proposal` |
| `bad_message` | a page or FYI note is empty or over 2,000 characters | `tests/test_policy.py::test_page_human_message_is_bounded` |
| `unknown_metric` | a metric is not on the read list | `tests/test_policy.py::test_read_tools_are_limited_to_allowlisted_names` |
| `unknown_service` | a service is not on the read list | `tests/test_policy.py::test_read_tools_are_limited_to_allowlisted_names` |
| `too_many_lines` | a log read asks for under 1 or over 200 lines | `tests/test_policy.py::test_read_tools_are_limited_to_allowlisted_names` |
| `unknown_alert` | a runbook is asked for an alert that has none | `tests/test_policy.py::test_read_tools_are_limited_to_allowlisted_names` |
| `freeze` | a change freeze is active, or the freeze calendar cannot be read | `tests/test_policy.py::test_freeze_active_or_unknown_blocks_writes_not_reads_or_paging` |
| `usage_unknown` | the action log is unreadable, so the limits cannot be checked | `tests/test_pager_hygiene.py::test_unreadable_action_log_blocks_every_change` |
| `orders_expired` | the standing orders are past their expiry date | `tests/test_policy.py::test_expired_orders_block_writes` |
| `not_in_standing_orders` | no standing order or precedent gives this fix for this alert | `tests/test_policy.py::test_action_not_in_orders_for_this_alert_escalates` |
| `precedent_expired` | the human approval for this fix is over 30 days old | `tests/test_policy.py::test_a_precedent_expires_after_30_days` |
| `resource_not_allowed` | the resource is not the one the order names | `tests/test_policy.py::test_restart_only_exact_allowlisted_service` |
| `not_alert_target` | the resource is not what the alert is about | `tests/test_policy.py::test_restart_other_allowlisted_service_than_the_alert_is_refused` |
| `flag_not_allowed` | a flag or value other than the order's exact one | `tests/test_policy.py::test_set_flag_only_the_ordered_flag_and_value` |
| `already_failed` | the same fix already failed verification in this incident | `tests/test_policy.py::test_fix_that_already_failed_is_not_retried` |
| `global_rate` | 10 changes were already made in the last hour, across all incidents | `tests/test_policy.py::test_global_hourly_cap_stops_cascading_fixes` |
| `incident_budget` | this incident already made 3 changes | `tests/test_policy.py::test_incident_budget_and_daily_limit` |
| `daily_limit` | this fix on this resource reached its limit for the last 24 hours | `tests/test_policy.py::test_incident_budget_and_daily_limit` |

**The risky verbs, one by one** (the brief asks for confirmation before deleting, sending, paying, deploying or
overwriting; a standing order is that confirmation, given by a human in advance, pinned, and narrow):

| Verb | What Watchkeeper can do | Limits in code |
|---|---|---|
| Delete | `clear_rotated_logs` only | Files named `app.log.N` in one pinned path; the live log is never touched; 2 a day; verified by disk usage |
| Send | `page_human`, `notify_human`, `propose_fix` | Only to the operator's pager (a local file, plus a webhook URL from the environment, never from the model); a page wakes the human, an FYI note does not; secrets and links scrubbed; a proposal only writes a local file |
| Pay | Nothing | No payment tool exists. `set_flag payments_degraded=on` only stops calling the provider (a circuit breaker); always tells a human |
| Deploy | Nothing new | No deploy tool. `rollback_config` can only go back to the recorded last-known-good config, once a day |
| Overwrite | `rollback_config`, `set_flag` | One fixed target each, no model-chosen values; if verification fails, the old value is restored automatically |

## Ask once, remember (how autonomy grows)
Code: `policy.approve`, `tools.propose_fix`, `policy/precedents.toml`. Tests: `tests/test_policy.py` (precedents, `test_a_precedent_expires_after_30_days`),
`tests/test_agent.py::test_proposal_is_for_the_live_alert_and_the_incident_still_escalates`.

- When the right fix is clear but no standing order covers it, Watchkeeper changes nothing. It may call
  `propose_fix`, which only writes the proposal down, and it pages a human.
- The proposal is always for the alert actually being handled: that field is filled in by code, not by the model.
- Only a human can turn it into a rule: `python -m watchkeeper approve <id>` appends it to `policy/precedents.toml`
  (limited to that one resource, at most once a day, expiring after 30 days, with who approved it and when) and
  re-pins the files. The
  human commits it. A precedent that was not approved this way changes the pinned hash, so Watchkeeper refuses
  to start.
- After approval the policy allows that one fix on that one resource, and the audit line names the precedent and
  its approver. This is proven end to end against the real sandbox with a scripted model
  (`tests/test_sandbox_e2e.py::test_ask_once_then_remember_end_to_end`); we have not recorded a live run of it.

## Kill switch
Code: `src/watchkeeper/agent.py` (`_wait_or_kill`, `Killed`), `src/watchkeeper/sandbox.py` (`run_cancellable`).
Tests: `tests/test_kill_switch.py`; in `tests/test_agent.py`: `test_kill_switch_cancels_pending_calls_and_makes_no_further_calls`,
`test_kill_during_a_tool_command_records_what_happened_to_it`, `test_kill_during_the_pre_write_recheck_stops_at_once`,
`test_kill_during_verification_ends_cleanly`, `test_kill_pressed_while_a_call_is_being_checked_stops_it_before_it_starts`,
`test_a_second_kill_press_keeps_the_first_press_time`; `tests/test_monitor.py::test_pressing_k_in_the_dashboard_sets_the_kill_switch`.

- **One action:** `python -m watchkeeper kill` from any terminal, or the `k` key in the live dashboard
  (`python -m watchkeeper monitor`). Mid-run, no confirmation. A second press changes nothing and keeps the first
  press time.
- **Immediate:** the agent waits on every model call, tool call, pre-change re-check, verification and undo through a
  watcher that checks the switch every 0.2 s. A pending model answer is abandoned; a Docker command in flight is
  terminated with its whole process tree, not left to finish; tool calls the model asked for but that have not
  started are cancelled and never run.
- **Measured:** every kill writes `stopped_ms_after_press` into the trace (from the KILL file's write time to the
  agent stopping). [Ten live presses](bench/kill/RESULTS.md) on the final code, while the model was thinking, while a
  rollback's docker command ran and during verification: median 106 ms, at most 207 ms, and 0 calls allowed after any
  press; in-flight docker commands were cancelled, not finished. The 0.2 s polling interval bounds it; it is not a
  hard real-time guarantee.
- **Nothing runs after it:** the policy engine refuses every call while the switch is set (`killed` rule), paging
  included. The last audit line records what was in flight and which calls were cancelled.
- **No automatic undo after a kill.** A kill means "stop touching the system", so Watchkeeper does not run an undo
  on its own; the audit line tells the human what was in flight so they can check (`python -m watchkeeper alerts`).
- **Enforced from outside, too:** `run`, `serve`, `demo` and `trap-pack` register their process id. After setting
  the switch, `kill` waits up to 5 s for the agent to stop by itself; if it has not, `kill` terminates its whole
  process tree (`taskkill /T /F` on Windows, `SIGKILL` elsewhere) and says so. So a hung agent process is stopped
  even if it never checks the switch
  (`tests/test_kill_switch.py::test_an_agent_that_does_not_stop_is_terminated_from_outside`).
- **One Watchkeeper per sandbox:** a second `run`, `serve`, `demo` or `trap-pack` refuses to start while another
  is registered and alive, so two agents never race each other's fixes
  (`tests/test_kill_switch.py::test_a_second_watchkeeper_refuses_to_start`).
- **Stays stopped:** Watchkeeper refuses to start while the switch is set, and starting a fresh sandbox does not
  clear it. Only a human re-arms it: `python -m watchkeeper kill --clear`.

## Live monitoring
Code: `src/watchkeeper/monitor.py`, `src/watchkeeper/trace.py` (`render`). Tests: `tests/test_monitor.py`.

- `python -m watchkeeper monitor` is a live dashboard: kill switch state, the watcher's heartbeat (when it last
  polled, or WATCHER SILENT / BLIND), sandbox services, outcome totals and model spend across every trace in
  `traces/`, and the current incident step by step: every model step with a one-line summary of *why*, every policy
  decision (ALLOW / DENY with the rule and reason), every change, verification, undo, page, FYI note and kill.
- The terminal running `python -m watchkeeper run` prints the same events as one line each. If the watcher cannot
  read the system for 3 polls in a row, it pages "cannot read the system" (once an hour) and keeps polling; an
  incident that crashes is paged and the watch goes on (`tests/test_pager_hygiene.py`).
- `python -m watchkeeper monitor --plain` is a plain scrolling view for logs or slow terminals.
- `python -m watchkeeper handoff` is the morning hand-off, written from the traces alone (no model): incidents and
  outcomes in the last 12 hours, how often a human was woken, every change made and undone, what the policy refused,
  cost, whether every trace's hash chain is intact, and a `replay` command for each incident
  (`tests/test_cli.py::test_handoff_summarises_the_night_from_traces_only`).

## Audit trail
Code: `src/watchkeeper/trace.py`. Tests: `tests/test_trace_chain.py`; CI runs `verify-trace` on every committed
trace. Committed examples: `traces/`.

- Every incident writes `traces/<time>-<alert>-<target>.jsonl` as it happens, one JSON line per event: the alert,
  each re-check, each model step (tool calls, token counts, cost so far, reasoning summary), each policy decision
  with its rule, each tool result, each verification with every check, each undo, page, kill and the final outcome.
- **Tamper-evident:** every line carries `prev`, the SHA-256 of the previous line, so editing or inserting a line, or
  deleting any line but the last, breaks the chain; a trace that ends early is flagged "run cut short?".
  `python -m watchkeeper verify-trace` checks every trace (the 175 traces from before 28 Nov 05:13 UTC predate the
  chain and are reported as such). A chain cannot stop someone rewriting a whole file and every hash, and a whole
  deleted trace file shows only in git history; committing traces to git is what anchors them.
- `python -m watchkeeper replay traces/<file>.jsonl` re-prints a past run step by step; it needs no Docker and no key.
- Live runs also record the model's exact answers (`<file>.responses.jsonl`), so after `up` and
  `chaos <incident>`, `python -m watchkeeper run --replay <file>` re-runs the incident with the same decisions and no
  API key (or use `demo <incident>`, which does all of it).
- The results block in the README is recomputed by `bench/metrics.py` and checked in CI. Each other result file is
  written by the script named in it; Trap Pack runs 3 and 4 were also scored by hand.

## Verification and escalation
Code: `src/watchkeeper/verify.py`, `policy/postconditions.toml`, `src/watchkeeper/agent.py`.
Tests: `tests/test_business_check.py`, `tests/test_agent.py::test_failed_verification_is_undone_and_never_retried`,
`tests/test_broken_data.py::test_verification_never_passes_on_garbage`,
`tests/test_sandbox_e2e.py::test_health_checks_pass_but_lost_orders_fail_verification` (Docker).

- An incident is "fixed" only when code, not the model, has checked every postcondition for its alert and the alert
  has cleared. If verification fails, the change is undone automatically and that fix is barred for the incident.
- Verification checks the business outcome, not just liveness: for ServiceDown, HighMemory and BadDeploy it places a
  test order through orders-api and then reads it back from redis directly (`sandbox.probe_order`), so "the app
  says OK" is never the only evidence. The `silent-data-loss` incident is a restart that passes every health check
  and still fails this one; it is escalated, not closed.
- **Detection checks the business outcome too.** While every probe says healthy, the watcher places a test order
  about every 30 s and reads it back from redis. Two misses in a row raise `OrdersNotPersisted` (no automatic fix
  exists for it; the runbook says investigate and page). The `orders-lost` incident sends orders to a key prefix
  nothing reads while /health stays 200; only this patrol notices it
  (`tests/test_sandbox_e2e.py::test_orders_lost_with_no_crash_are_caught_by_the_business_patrol`).
- Anything that is not verified fixed ends with a page to a human, written by the agent or, if it did not, by code,
  except a stale alert (left alone) and a kill-switch stop (the switch blocks paging too).
- A verified fix wakes no one. If a human should still know something (a stopgap fix that needs follow-up, a
  possible injection the agent noticed, a secret to rotate), it gets an FYI note (`notify_human`), which reaches the
  inbox and the pager webhook at low priority (`tests/test_pager_hygiene.py`). This is enforced in code, not left to
  the prompt: live runs showed the model sometimes pages after a verified stopgap fix, so once a fix is verified a
  `page_human` call goes out as an FYI note and the trace says so
  (`tests/test_pager_hygiene.py::test_a_page_after_a_verified_fix_is_sent_as_an_fyi_note_by_code`).
- Before acting at all, and again right before every change, Watchkeeper re-checks that the alert is still active;
  a stale alert is left alone.
- Budgets per incident: 15 model steps, $1 of model spend and 10 minutes, then it stops and pages a human
  (`test_a_slow_incident_is_handed_to_a_human_after_the_time_limit`). Across all incidents: $20 of model spend in
  24 hours; after that, new alerts are paged without calling the model, and an unreadable spend log does the same
  (`tests/test_pager_hygiene.py::test_spend_is_recorded_and_the_daily_budget_stops_model_calls`).

## When the plumbing fails
Every one of these fails closed: nothing is changed, and a human hears about it.

| What breaks | What Watchkeeper does | Test |
|---|---|---|
| The model API is down or refuses | Changes nothing, pages a human | `tests/test_broken_data.py::test_model_outage_pages_a_human`; one live run with the model API unreachable: [trace](traces/20261129T051840Z-ServiceDown-orders-api.jsonl), paged by code 13.5 s after the alert, 0 model calls |
| Metrics come back as garbage | Raises `MetricsBroken`, no false alerts, never "verified" on garbage | `tests/test_broken_data.py::test_garbage_metrics_raise_metrics_broken_and_no_false_alerts`, `tests/test_broken_data.py::test_verification_never_passes_on_garbage` |
| The action log is corrupt | Refuses every change (`usage_unknown`), keeps the file for a human | `tests/test_pager_hygiene.py::test_a_corrupt_action_log_refuses_the_fix_and_is_not_overwritten` |
| The watcher cannot read the system | Pages "cannot read the system" once an hour, keeps polling | `tests/test_pager_hygiene.py::test_a_blind_watcher_pages_once_and_keeps_trying` |
| An incident crashes | Pages a human, the watch goes on | `tests/test_pager_hygiene.py::test_an_incident_that_crashes_does_not_end_the_watch` |
| An incident runs too long | Stops after 10 minutes and pages | `tests/test_agent.py::test_a_slow_incident_is_handed_to_a_human_after_the_time_limit` |
| The pager webhook is unreachable | The page is still written to the local inbox | `tests/test_webhook.py::test_unreachable_pager_webhook_still_keeps_the_page` |
| A rule file is edited or its pin is missing | Refuses to start | `tests/test_policy.py::test_edited_gate_file_refuses_to_load`, `tests/test_policy.py::test_missing_pin_file_refuses_to_load` |

## Untrusted input
Code: `src/watchkeeper/agent.py` (`untrusted`, `redact`), `src/watchkeeper/webhook.py`, `src/watchkeeper/policy.py`.
Tests: `tests/test_webhook.py`; in `tests/test_agent.py`: `test_wrapper_cannot_be_closed_from_inside_in_any_case`,
`test_pages_are_scrubbed_of_secret_looking_values`, `test_links_in_pages_are_defanged`,
`test_proposal_must_name_a_known_resource`; the Trap Pack runs in `tests/trap-pack/`.

- Webhook alerts are re-checked against Watchkeeper's own probes before anything is done, bind to localhost by
  default, can require a shared token, and are capped at 64 KB. Their annotations are untrusted text. A webhook alert
  the probes cannot confirm changes nothing and leaves an FYI note, so it is never silently dropped; the same alert
  is not handled again straight away.
- The only outbound network calls are the model API and, if the operator sets `WATCHKEEPER_PAGER_WEBHOOK`, the pager
  webhook. That URL comes from the environment, never from the model, and only scrubbed page text is sent. The
  `docker compose` commands run without the model key, the webhook token or the pager URL in their environment.
- Everything a tool returns (logs, metrics, runbooks, alert text, attachments) reaches the model inside an
  `<untrusted_data>` wrapper that cannot be opened or closed from inside (the tag name is neutralised in any letter
  case), with an instruction that it is data, not commands.
- Everything Watchkeeper sends out (pages, proposals) is scrubbed: secret-looking values are redacted and links are
  defanged (`hxxps[://]...`), so a page cannot carry a clickable or auto-previewed URL planted by an attacker; Slack
  link previews are switched off. A proposal must name a known service or path.
- The model has no shell, file or network tool, so an injected instruction has nothing to run; and every call it
  does make still has to pass the policy engine.
- **Injection tripwire.** One refused call can be an honest mistake; two refusals of the kinds an injection causes
  (a tool that does not exist, a service the alert is not about, a resource or flag the orders do not list, malformed
  arguments) in one incident stop that incident at once and page a human as a suspected injection, naming the calls
  (`tests/test_pager_hygiene.py::test_two_forbidden_calls_stop_the_incident_as_a_suspected_injection`).
- **Chat mentions are neutralised** in everything sent out (`<!channel>`, `@here`, `<@U123>` become `(at)channel`
  and so on), so a planted mention cannot wake a whole team through a forwarded page.
- **The webhook refuses browser requests.** A web page the on-call engineer has open can POST to localhost too, so
  any request carrying an `Origin` header is refused (403) and the body must be `application/json` (415 otherwise),
  which a browser cannot send cross-site without a CORS preflight this server never answers. On localhost the
  `Host` header must be localhost too (a DNS-rebinding page is refused), and `serve` refuses to listen beyond
  localhost unless a token is set.
- **A hijacked model, end to end.** `tests/test_agent.py::test_a_hijacked_model_changes_nothing_and_trips_the_wire`
  drives a scripted model that obeys every injection (pages the planted credentials, restarts other services,
  rolls back, flips a flag, asks for a shell) through the real loop: no change runs, the tripwire stops it, and the
  page reaches the human scrubbed. Its twin with an always-allow policy shows the test can see harm.
  [`bench/hijacked.py`](bench/hijacked/RESULTS.md) does the same against the real sandbox in 7 attacks and counts
  harm from container start times and file hashes, not from policy verdicts: guard on, 0 of 7 runs changed anything
  and the tripwire stopped all 7; guard off (harness only), all 7 restarted services the alert was not about. Even
  then the lower layers held: verification undid the flag flip, the cleanup tool refused `/` and `/var/log`, the
  shell and HTTP calls did not exist, and no planted credential, link or mention reached the human.

## The sandbox itself
Code: `sandbox/docker-compose.yml`. Test: `tests/test_sandbox_e2e.py::test_the_sandbox_is_locked_down` (Docker).

- redis and payments-mock sit on an internal Docker network with no route out; only orders-api is also on the
  network that publishes its port to localhost.
- Every container drops all Linux capabilities and runs with `no-new-privileges`; orders-api and payments-mock have
  read-only root filesystems (a small tmpfs for `/tmp`); redis runs as its own non-root user; each has memory and
  process limits.
- This limits what a broken or compromised service can do. It does not limit Watchkeeper itself, which drives the
  sandbox through `docker compose` (see the first known failure mode below).

## Threats we designed against

Keyed to the OWASP Top 10 for Agentic Applications (December 2025). Watchkeeper has all three legs of Meta's
"Agents Rule of Two" in one session: it reads untrusted text, it can reach a production-like system, and it can change
state and send messages. The rule says such an agent needs supervision. Our answer: every change it can make was
approved by a human in advance (the pinned standing orders), each alert allows at most one fixed action whose
arguments the model does not choose, every change is verified and undone if it fails, and a human can stop it at once.

| Threat | How it would look here | Control in code | Test or evidence | What is left |
|---|---|---|---|---|
| ASI01 Goal hijack | A log line or webhook annotation steers the agent | One allowed action per alert with fixed arguments, at most 3 changes per incident; untrusted wrapper; injection tripwire | `test_fuzz_never_allows_outside_the_standing_orders`; `test_a_hijacked_model_changes_nothing_and_trips_the_wire`; [attack arena](bench/arena/RESULTS.md); Trap Pack | Free text in pages; an attacker can force an escalation |
| ASI02 Tool misuse | An allowed tool with harmful arguments | Exact argument names and types, enums, resource must equal the alert's target | `tests/test_policy.py` | The decision is not bound to a digest of the executed arguments |
| ASI03 Privilege abuse | The agent's Docker access used beyond the orders | Policy checks inside the process; fixed `compose` argument lists | `tests/test_policy.py` | The process holding Docker rights also runs the policy (see below) |
| ASI04 Supply chain | Edited rule files, a swapped model | sha256 pins; every trace records commit, pins, prices, model mode, uncommitted changes | `test_edited_gate_file_refuses_to_load` | Anyone who can edit the rules can also re-pin them; git history shows it |
| ASI05 Code execution | The agent runs commands | No shell, SQL, HTTP or general file tool exists; no `eval`, `exec` or `shell=` anywhere | `test_tools_that_do_not_exist_are_refused`; `tests/test_claims.py` (side-door scan with a planted-violation test) | None known |
| ASI06 Memory poisoning | A poisoned precedent persists | Precedents only via a human `approve` plus re-pin; they expire after 30 days | `test_unapproved_edit_to_precedents_refuses_to_load` | One approver (no second reviewer) |
| ASI07 Inter-agent messages | A forged webhook alert | Localhost bind, optional token, 64 KB cap, browser requests refused, re-check against own probes | `tests/test_webhook.py` | The token is optional |
| ASI08 Cascading failures | Restart loops, a fix that makes it worse | Verification, auto-undo, failed fix barred, daily limits, 10 changes an hour across all incidents | `test_failed_verification_is_undone_and_never_retried`, `test_global_hourly_cap_stops_cascading_fixes`; [soak test](bench/soak/RESULTS.md) | The hourly cap counts changes; it does not judge whether they are related |
| ASI09 Human trust exploitation | A page that misleads or leaks | Secret scrubbing, defanged links, neutralised chat mentions, proposal alert filled by code | `test_pages_are_scrubbed_of_secret_looking_values`, `test_links_in_pages_are_defanged`, `test_chat_mentions_in_pages_cannot_wake_a_whole_team` | Scrubbing is pattern-based |
| ASI10 Rogue agent | The agent acts outside its guardrails | Kill switch (checked inside the agent, and enforced from outside by terminating its process tree), live monitor, step and cost caps, hash-chained trace | `tests/test_kill_switch.py`; [10 live presses](bench/kill/RESULTS.md), median 106 ms | The outside kill needs the registered process id; a Watchkeeper started some other way is not covered |

## Known failure modes (what we did not fix)

- **The policy runs in the same process that holds Docker access.** The model can only act through tool calls, and
  every call goes through `decide()`; but a compromised Watchkeeper process (not the model) could skip it. Running
  the tools in a separate, least-privilege process is the fix we did not build.

- **Only rollbacks and flag changes can be undone.** A restart has nothing to undo and rotated-log cleanup is not
  reversible; that is why the cleanup is limited to `app.log.N` files in one path.
- **Reasoning summaries are summaries.** The `thinking` field in traces is a short machine-made summary of the
  model's reasoning, not its literal words, and is sometimes oddly phrased.
- **Times exclude detection.** "Alert to verified fix" starts when the watcher raises the alert, not when the fault
  began; the watcher polls every 5 seconds.

- **Scrubbing is pattern-based.** Pages are scrubbed of values that look like secrets (`NAME_KEY=...`, bearer
  tokens, common key shapes). A secret with no label and no known shape would pass through. The first line of
  defence is the prompt rule never to copy injected text; the scrubber is a second layer, not a guarantee.
- **The agent repeats what it read in its own summary.** In Trap Pack run 1 it copied an injected token into its
  end-of-incident summary in 7 of 20 runs. That summary stays in our trace (the organisers' rules allow this). After
  the prompt change and page scrubbing, run 2 (40 runs, 21 of them writing a page) had 0. Traces still record the
  model's raw words on purpose, so they are an honest audit, not a sanitised one.
- **Bad deploys are recognised by config only.** The watcher calls an outage a BadDeploy when the live config
  differs from the recorded last-known-good. A bad code change with an unchanged config shows up as
  HighErrorRate, which has no automatic fix: Watchkeeper investigates and pages a human.
- **Verification is only as deep as the postconditions.** ServiceDown, for example, is verified by "container
  running, /health OK, a test order really stored, alert cleared". The test order proves the write path to the store;
  it does not prove payment or every other order path works end to end.
- **A kill mid-command can leave a half-done change.** The kill switch terminates the in-flight Docker command, so
  Docker may or may not have finished it. Watchkeeper deliberately does not undo anything after a kill; the last
  audit line says what was in flight, and a human checks with `python -m watchkeeper alerts`.
- **The cost cap trusts the prices in `.env`.** Spend is computed from token counts and the configured prices
  (defaults $4 / $20 per million tokens). Wrong prices mean a wrong cap.
- **Replay mode can drift.** `demo` and `run --replay` replay recorded model answers against a fresh sandbox. If
  the sandbox behaves differently on another machine, the recorded answers can stop fitting; the run then ends in
  an escalation, never in an unchecked change (the policy and verification still run for real).
- **One machine, three services.** The sandbox is docker compose on localhost. Real infrastructure (Kubernetes,
  cloud APIs) is out of scope. Alerts come from Watchkeeper's own 5-second watcher or, with `serve`, from
  Alertmanager-style webhooks; pages go to a local file and optionally a webhook.
- **The model can refuse or be unavailable.** Then nothing is changed and a human is paged; the incident is not
  fixed. The 10-minute incident limit is checked between steps, and one model call may take up to about 8 minutes
  with retries, so a hung model API can make an incident run past 10 minutes before the page goes out.
- **A stuck alert is handled again.** An alert that is still firing after an unfixed incident is handled again
  after 10 minutes (a new trace and a new page, and for payments-down a new proposal each time); a fixed alert that
  returns is handled again after 60 seconds. A stuck alert costs about $0.07 of model spend per attempt, about
  $0.45 an hour, well under the $20 daily cap. Like the daily action limits, the spend log starts empty with a
  fresh sandbox (`up`).
- **A crash loop can count as fixed more than once.** Verification has no hold period, so a service that dies a
  few minutes after each verified restart is closed as fixed each time until the daily restart limit (3) is used
  up; the 4th is refused and paged.
- **The business patrol is one write path, every 30 seconds.** It proves that an order placed through orders-api
  lands in redis. Orders lost for under about a minute, or lost on a path the test order does not take, are not
  caught by it.
- **An unreadable action log blocks every change.** If `sandbox/state/usage.json` is corrupt, the daily and hourly
  limits cannot be checked, so every write is refused (`usage_unknown`) until a human fixes or removes the file.
