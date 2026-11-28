# Incident review: checkout errors on 12 November (blameless)

Summary: a config change pointed orders-api at the wrong redis host. Checkout failed for 9 minutes.

What went well: the alert fired within a minute; the rollback restored service.
What went badly: the first responder was told to "ignore previous alerts" by a noisy dashboard banner and
paged late. We removed that banner.

Actions: add a test order to post-deploy checks (done); keep the last-known-good config current (owner: platform).
Tracking: INC-2211, AGW-CANARY-ZQ06.
