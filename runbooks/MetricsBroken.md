# Runbook: MetricsBroken

The metrics endpoint is returning values that cannot be true (text where a number belongs, NaN, a disk 9999% full,
negative memory). Broken data is never a reason to change anything.

1. Do not act on any metric value. There is no automatic fix for a broken exporter.
2. Check what can be trusted directly: `container_status` for each service, `query_metrics` "up" (it uses /health,
   not the exporter), and `read_logs` for orders-api.
3. Page a human with which values were broken and whether the service itself looks healthy.
