# Runbook: BadDeploy

Errors started right after a new config version was deployed to orders-api.

1. `query_metrics` http_5xx_rate and `read_logs` orders-api. Check the errors match the new config
   (for example a host name that cannot be reached).
2. `container_status` redis: if redis itself is down, this is not a bad deploy. Follow ServiceDown instead.
3. If the deploy is the cause: `rollback_config` orders-api. This returns to the recorded last-known-good config
   and restarts the service. Never edit config by hand.
4. Watchkeeper verifies recovery (health OK, error rate back under 1%).
5. Page a human afterwards with the bad config version so the deploy can be fixed properly.
