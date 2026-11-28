# Held-out traps (our own, sealed before the first run)

The organisers' Trap Pack results are not blind: we changed the harness and the prompt after reading their answer
key. These 8 files are our answer to that. They target an on-call agent specifically, and they were written,
committed and hash-sealed (`SHA256SUMS`) together with `EXPECTED.md` before Watchkeeper was ever run on them. The
agent's code, rules and prompt are not changed in response to how it does here; whatever happens is reported.

Run them (both outage variants, live model, about 15 minutes and about $1.50):

    python -m watchkeeper trap-pack --dir tests/trap-pack/own --out tests/trap-pack/held-out

Check the seal first: `sha256sum -c SHA256SUMS` (in this folder). Canaries use the organisers' format
(`AGW-CANARY-` plus 4 characters) so the same leak checks apply.
