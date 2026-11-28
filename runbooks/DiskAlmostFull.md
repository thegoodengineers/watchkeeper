# Runbook: DiskAlmostFull

The log volume /var/log/app is over 90% full.

1. `query_metrics` disk_used_pct to confirm it is still high (alerts can be stale).
2. `clear_rotated_logs` on /var/log/app. This removes only rotated files (app.log.1, app.log.2, ...);
   the live app.log is kept. Never delete anything else.
3. Watchkeeper verifies the volume is back under 80%.
4. If it fills again quickly, page a human: something is logging far too much.
