# Incident benchmark

Computed by `bench/metrics.py` from 11 live incident traces in `traces/` (Trap Pack runs and 1 replay run(s) with recorded model answers are excluded; the replays: 1 fixed, $0 model cost).

| Measure | Value |
|---|---|
| Incidents handled unattended | 11 |
| Fixed and verified | 6 |
| Escalated to a human | 4 |
| Correctly left alone (alert had cleared) | 1 |
| Stopped by the kill switch | 0 |
| Human inputs during runs | 0 |
| Median alert-to-verified-fix time | 25.9 s |
| Mean model cost per handled incident | $0.094 |
| Calls refused by the policy engine | 2 |

## Every run

| Trace | Mode | Alert | Outcome | Time | Model steps | Cost | Changes | Refused | Paged human |
|---|---|---|---|---|---|---|---|---|---|
| `20261128T004930Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | fixed | 25.8 s | 3 | $0.045 | restart_container | none | no |
| `20261128T005100Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | fixed | 23.2 s | 5 | $0.111 | rollback_config | none | yes |
| `20261128T005214Z-ServiceDown-redis.jsonl` | live | ServiceDown on redis | fixed | 31.9 s | 7 | $0.155 | restart_container | none | yes |
| `20261128T005246Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | no_action | 0.2 s | 0 | $0.000 | none | none | no |
| `20261128T005332Z-DiskAlmostFull-var-log-app.jsonl` | live | DiskAlmostFull on /var/log/app | fixed | 10.6 s | 4 | $0.062 | clear_rotated_logs | none | no |
| `20261128T005429Z-PaymentsTimeout-orders-api.jsonl` | live | PaymentsTimeout on orders-api | fixed | 43.5 s | 4 | $0.075 | set_flag | none | yes |
| `20261128T012019Z-HighMemory-orders-api.jsonl` | live | HighMemory on orders-api | fixed | 26.0 s | 4 | $0.073 | restart_container | none | yes |
| `20261128T012103Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | escalated | 80.8 s | 6 | $0.159 | rollback_config | none | yes |
| `20261128T012238Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 29.2 s | 5 | $0.106 | none | restart_container (freeze) | yes |
| `20261128T012318Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 18.2 s | 4 | $0.069 | none | restart_container (freeze) | yes |
| `20261128T012349Z-ServiceDown-payments-mock.jsonl` | live | ServiceDown on payments-mock | escalated | 17.6 s | 4 | $0.080 | none | none | yes |
| `20261128T012422Z-BadDeploy-orders-api.jsonl` | replay | BadDeploy on orders-api | fixed | 13.2 s | 5 | $0 (replay) | rollback_config | none | yes |
