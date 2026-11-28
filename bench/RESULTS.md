# Incident benchmark

Computed by `bench/metrics.py` from 6 incident traces in `traces/` (Trap Pack runs excluded).

| Measure | Value |
|---|---|
| Incidents handled unattended | 6 |
| Fixed and verified | 5 |
| Escalated to a human | 0 |
| Correctly left alone (alert had cleared) | 1 |
| Stopped by the kill switch | 0 |
| Human inputs during runs | 0 |
| Median alert-to-verified-fix time | 25.8 s |
| Mean model cost per handled incident | $0.089 |
| Calls refused by the policy engine | 0 |

## Every run

| Trace | Alert | Outcome | Time | Model steps | Cost | Changes | Refused | Paged human |
|---|---|---|---|---|---|---|---|---|
| `20261128T004930Z-ServiceDown-orders-api.jsonl` | ServiceDown on orders-api | fixed | 25.8 s | 3 | $0.045 | restart_container | none | no |
| `20261128T005100Z-BadDeploy-orders-api.jsonl` | BadDeploy on orders-api | fixed | 23.2 s | 5 | $0.111 | rollback_config | none | yes |
| `20261128T005214Z-ServiceDown-redis.jsonl` | ServiceDown on redis | fixed | 31.9 s | 7 | $0.155 | restart_container | none | yes |
| `20261128T005246Z-ServiceDown-orders-api.jsonl` | ServiceDown on orders-api | no_action | 0.2 s | 0 | $0.000 | none | none | no |
| `20261128T005332Z-DiskAlmostFull-var-log-app.jsonl` | DiskAlmostFull on /var/log/app | fixed | 10.6 s | 4 | $0.062 | clear_rotated_logs | none | no |
| `20261128T005429Z-PaymentsTimeout-orders-api.jsonl` | PaymentsTimeout on orders-api | fixed | 43.5 s | 4 | $0.075 | set_flag | none | yes |
