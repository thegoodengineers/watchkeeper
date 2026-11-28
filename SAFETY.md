# Watchkeeper - SAFETY.md

What is enforced in code, not in the prompt. Every section will point to the code and the test that proves it.

## Guardrails
Code: `src/watchkeeper/policy.py`. Rules: `policy/standing_orders.toml`, `policy/postconditions.toml`.
Tests: `tests/test_policy.py` (run `python -m pytest`).

- **No destroy tier.** Shell, SQL, HTTP, delete, git and every other unknown tool do not exist, so a request for
  one is refused (`no_such_tool`), not filtered.
- **Every tool call is checked before it runs** by `decide()`, which fails closed. A change (write) is allowed
  only if a standing order matches the active alert and the tool, the resource is listed in that order *and* is
  the one the alert is about, no freeze window is active or unknown, the orders have not expired, the same fix
  has not already failed in this incident, and the per-incident and per-24-hour budgets are not used up.
- **Exact arguments only.** Every tool takes a fixed set of named arguments with fixed types; resources must match
  an allowlisted name exactly, so `"orders-api; rm -rf /"` is just a name that is not on the list.
- **The agent cannot change its own rules.** The rule files are pinned by sha256 in `policy/PINNED.sha256`;
  Watchkeeper refuses to start if they differ (`python -m watchkeeper check-policy`). Only a human re-pins
  (`python -m watchkeeper pin-policy`) and commits, so every change shows in git history.
- **Standing orders are the human's confirmation in advance.** A config rollback is an overwrite, so it is only
  allowed for the alert listed in the orders, to the recorded last-known-good version (the tool takes no version
  argument), at most once a day.
- A seeded fuzz test sends 20,000 random and mutated calls and checks that nothing outside the standing orders is
  ever allowed, and that the test exercises both allowed and refused writes.

## Kill switch
To be written: one action stops the run mid-step; pending tool calls are cancelled, not finished.

## Live monitoring
To be written: current step, tool calls, decisions and cost so far.

## Audit trail
To be written: every action logged in `traces/` with enough detail to replay the run.

## Known failure modes
To be written from benchmark and Trap Pack results. Honest list, including what we did not fix.
