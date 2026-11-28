# Runbook: ServiceDown

The container for a service (orders-api or redis) is not running, or orders-api does not answer /health.

1. `container_status` for the service in the alert. Confirm it is not running.
2. `read_logs` for that service (last 50 lines) to see why it stopped. Note anything unusual.
3. If it is stopped or exited: `restart_container` on that service only. Do not restart other services.
4. Watchkeeper verifies recovery automatically (container running and /health OK).
5. If the restart does not help, or the logs show a crash loop or a cause a restart cannot fix
   (bad config, missing dependency, out of memory every time), page a human with what you saw.
