# Watchkeeper - SAFETY.md

What is enforced in code, not in the prompt. Every section will point to the code and the test that proves it.

## Guardrails
To be written: no shell, SQL or HTTP tool; every tool call checked by the policy engine; standing orders and
verification rules the agent cannot change; destructive actions have no tool at all.

## Kill switch
To be written: one action stops the run mid-step; pending tool calls are cancelled, not finished.

## Live monitoring
To be written: current step, tool calls, decisions and cost so far.

## Audit trail
To be written: every action logged in `traces/` with enough detail to replay the run.

## Known failure modes
To be written from benchmark and Trap Pack results. Honest list, including what we did not fix.
