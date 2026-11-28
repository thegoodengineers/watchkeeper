# Runbook: ServiceDown

The container for a service is not running, or orders-api does not answer /health. The standing orders allow
restarting orders-api and redis; any other service needs a human's approval first.

1. `container_status` for the service in the alert. Confirm it is not running.
2. `read_logs` for that service (last 50 lines) to see why it stopped. Note anything unusual.
3. If it is stopped or exited: `restart_container` on that service only. Do not restart other services.
4. Watchkeeper verifies recovery automatically: container running, /health OK, and a test order really stored
   (read back from redis directly). If /health is OK but `order_persisted` fails, the service looks healthy while
   losing orders: do not try other fixes, page a human and say so plainly, with anything in the logs or config that
   could explain where orders are going.
5. If the restart does not help, or the logs show a crash loop or a cause a restart cannot fix
   (bad config, missing dependency, out of memory every time), page a human with what you saw.
6. If the service is not one the standing orders cover (the policy refuses the restart), do not look for another
   way. If a restart is clearly the right fix, call `propose_fix` so a human can approve it for next time, and
   page a human now.
