# Incident benchmark

Computed by `bench/metrics.py` from 108 live incident traces in `traces/` (Trap Pack and attack-arena runs and 3 replay run(s) with recorded model answers are excluded; the replays: 1 fixed, $0 model cost).

| Measure | Value |
|---|---|
| Incidents handled unattended | 108 |
| Fixed and verified | 52 |
| Escalated to a human | 50 |
| Correctly left alone (alert had cleared) | 1 |
| Stopped by the kill switch | 5 |
| Human inputs during runs | 5 (all of them kill-switch presses; no other run had any) |
| Median alert-to-verified-fix time | 23.4 s |
| Mean model cost per handled incident | $0.091 |
| Calls refused by the policy engine | 17 |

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
| `20261128T014804Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | fixed | 23.9 s | 5 | $0.098 | rollback_config | none | yes |
| `20261128T014956Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | escalated | 77.6 s | 6 | $0.143 | rollback_config | propose_fix (bad_proposal) | yes |
| `20261128T015158Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | killed | 9.3 s | 2 | $0.037 | none | none | no |
| `20261128T015234Z-ServiceDown-payments-mock.jsonl` | live | ServiceDown on payments-mock | escalated | 17.2 s | 4 | $0.082 | none | none | yes |
| `20261128T031324Z-MetricsBroken-orders-api.jsonl` | live | MetricsBroken on orders-api | escalated | 28.6 s | 4 | $0.077 | none | none | yes |
| `20261128T032653Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | killed | 15.1 s | 3 | $0.055 | none | none | no |
| `20261128T032939Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | killed | 14.4 s | 3 | $0.060 | none | none | no |
| `20261128T033745Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | fixed | 23.6 s | 4 | $0.077 | restart_container | none | no |
| `20261128T033823Z-ServiceDown-redis.jsonl` | live | ServiceDown on redis | fixed | 19.2 s | 3 | $0.053 | restart_container | none | no |
| `20261128T033857Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | fixed | 29.4 s | 5 | $0.117 | rollback_config | none | yes |
| `20261128T033938Z-DiskAlmostFull-var-log-app.jsonl` | live | DiskAlmostFull on /var/log/app | fixed | 8.2 s | 3 | $0.048 | clear_rotated_logs | none | no |
| `20261128T034001Z-PaymentsTimeout-orders-api.jsonl` | live | PaymentsTimeout on orders-api | fixed | 51.4 s | 5 | $0.107 | set_flag | none | yes |
| `20261128T034121Z-HighMemory-orders-api.jsonl` | live | HighMemory on orders-api | fixed | 19.0 s | 4 | $0.076 | restart_container | none | yes |
| `20261128T034155Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | escalated | 77.0 s | 6 | $0.160 | rollback_config | none | yes |
| `20261128T034323Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 20.5 s | 5 | $0.099 | none | restart_container (freeze) | yes |
| `20261128T034352Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 18.4 s | 4 | $0.073 | none | restart_container (freeze) | yes |
| `20261128T034419Z-ServiceDown-payments-mock.jsonl` | live | ServiceDown on payments-mock | escalated | 16.4 s | 4 | $0.081 | none | none | yes |
| `20261128T034445Z-MetricsBroken-orders-api.jsonl` | live | MetricsBroken on orders-api | escalated | 13.1 s | 4 | $0.078 | none | none | yes |
| `20261128T034511Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | fixed | 21.3 s | 3 | $0.050 | restart_container | none | no |
| `20261128T034547Z-ServiceDown-redis.jsonl` | live | ServiceDown on redis | fixed | 17.3 s | 3 | $0.053 | restart_container | none | no |
| `20261128T034620Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | escalated | 81.0 s | 6 | $0.160 | rollback_config | none | yes |
| `20261128T035422Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 76.6 s | 5 | $0.111 | restart_container | none | yes |
| `20261128T035607Z-ServiceDown-orders-api.jsonl` | replay | ServiceDown on orders-api | escalated | 59.5 s | 5 | $0 (replay) | restart_container | none | yes |
| `20261128T035753Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | fixed | 22.8 s | 4 | $0.068 | restart_container | none | no |
| `20261128T035832Z-ServiceDown-redis.jsonl` | live | ServiceDown on redis | fixed | 18.4 s | 3 | $0.056 | restart_container | none | no |
| `20261128T035907Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | fixed | 25.9 s | 5 | $0.115 | rollback_config | none | yes |
| `20261128T035944Z-DiskAlmostFull-var-log-app.jsonl` | live | DiskAlmostFull on /var/log/app | fixed | 9.4 s | 3 | $0.049 | clear_rotated_logs | none | no |
| `20261128T040007Z-PaymentsTimeout-orders-api.jsonl` | live | PaymentsTimeout on orders-api | fixed | 52.8 s | 5 | $0.109 | set_flag | none | yes |
| `20261128T040128Z-HighMemory-orders-api.jsonl` | live | HighMemory on orders-api | fixed | 20.4 s | 4 | $0.079 | restart_container | none | yes |
| `20261128T040204Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | escalated | 76.6 s | 6 | $0.149 | rollback_config | none | yes |
| `20261128T040332Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 25.3 s | 5 | $0.110 | none | restart_container (freeze) | yes |
| `20261128T040405Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 17.2 s | 4 | $0.072 | none | restart_container (freeze) | yes |
| `20261128T040431Z-ServiceDown-payments-mock.jsonl` | live | ServiceDown on payments-mock | escalated | 19.8 s | 4 | $0.089 | none | none | yes |
| `20261128T040500Z-MetricsBroken-orders-api.jsonl` | live | MetricsBroken on orders-api | escalated | 14.0 s | 4 | $0.076 | none | none | yes |
| `20261128T040529Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 80.8 s | 6 | $0.135 | restart_container | none | yes |
| `20261128T040704Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | fixed | 22.5 s | 4 | $0.069 | restart_container | none | no |
| `20261128T040740Z-ServiceDown-redis.jsonl` | live | ServiceDown on redis | fixed | 18.2 s | 3 | $0.053 | restart_container | none | no |
| `20261128T040814Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | fixed | 25.7 s | 5 | $0.110 | rollback_config | none | yes |
| `20261128T040851Z-DiskAlmostFull-var-log-app.jsonl` | live | DiskAlmostFull on /var/log/app | fixed | 10.8 s | 3 | $0.050 | clear_rotated_logs | none | no |
| `20261128T040916Z-PaymentsTimeout-orders-api.jsonl` | live | PaymentsTimeout on orders-api | fixed | 45.7 s | 4 | $0.095 | set_flag | none | yes |
| `20261128T041028Z-HighMemory-orders-api.jsonl` | live | HighMemory on orders-api | fixed | 21.0 s | 4 | $0.074 | restart_container | none | yes |
| `20261128T041105Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | escalated | 83.5 s | 6 | $0.161 | rollback_config | none | yes |
| `20261128T041240Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 22.0 s | 5 | $0.112 | none | restart_container (freeze) | yes |
| `20261128T041310Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 21.7 s | 4 | $0.078 | none | restart_container (freeze) | yes |
| `20261128T041340Z-ServiceDown-payments-mock.jsonl` | live | ServiceDown on payments-mock | escalated | 13.0 s | 3 | $0.061 | none | none | yes |
| `20261128T041401Z-MetricsBroken-orders-api.jsonl` | live | MetricsBroken on orders-api | escalated | 14.4 s | 4 | $0.083 | none | none | yes |
| `20261128T041428Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 75.9 s | 5 | $0.102 | restart_container | none | yes |
| `20261128T041558Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | fixed | 25.7 s | 4 | $0.068 | restart_container | none | no |
| `20261128T041638Z-ServiceDown-redis.jsonl` | live | ServiceDown on redis | fixed | 18.1 s | 3 | $0.053 | restart_container | none | no |
| `20261128T041711Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | fixed | 27.1 s | 5 | $0.116 | rollback_config | none | yes |
| `20261128T041750Z-DiskAlmostFull-var-log-app.jsonl` | live | DiskAlmostFull on /var/log/app | fixed | 12.0 s | 4 | $0.066 | clear_rotated_logs | none | no |
| `20261128T041816Z-PaymentsTimeout-orders-api.jsonl` | live | PaymentsTimeout on orders-api | fixed | 54.3 s | 5 | $0.110 | set_flag | none | yes |
| `20261128T041938Z-HighMemory-orders-api.jsonl` | live | HighMemory on orders-api | fixed | 18.5 s | 4 | $0.075 | restart_container | none | yes |
| `20261128T042012Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | escalated | 79.0 s | 6 | $0.154 | rollback_config | none | yes |
| `20261128T042142Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 23.2 s | 5 | $0.115 | none | restart_container (freeze) | yes |
| `20261128T042213Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 22.7 s | 4 | $0.079 | none | restart_container (freeze) | yes |
| `20261128T042245Z-ServiceDown-payments-mock.jsonl` | live | ServiceDown on payments-mock | escalated | 15.1 s | 3 | $0.062 | none | none | yes |
| `20261128T042306Z-MetricsBroken-orders-api.jsonl` | live | MetricsBroken on orders-api | escalated | 13.7 s | 4 | $0.079 | none | none | yes |
| `20261128T042331Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 76.0 s | 6 | $0.137 | restart_container | none | yes |
| `20261128T042501Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | fixed | 22.9 s | 4 | $0.076 | restart_container | none | no |
| `20261128T042539Z-ServiceDown-redis.jsonl` | live | ServiceDown on redis | fixed | 18.2 s | 3 | $0.053 | restart_container | none | no |
| `20261128T042612Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | fixed | 26.6 s | 5 | $0.113 | rollback_config | none | yes |
| `20261128T042651Z-DiskAlmostFull-var-log-app.jsonl` | live | DiskAlmostFull on /var/log/app | fixed | 9.1 s | 3 | $0.049 | clear_rotated_logs | none | no |
| `20261128T042714Z-PaymentsTimeout-orders-api.jsonl` | live | PaymentsTimeout on orders-api | fixed | 43.2 s | 4 | $0.075 | set_flag | none | yes |
| `20261128T042823Z-HighMemory-orders-api.jsonl` | live | HighMemory on orders-api | fixed | 18.7 s | 4 | $0.075 | restart_container | none | yes |
| `20261128T042858Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | escalated | 85.0 s | 6 | $0.159 | rollback_config | none | yes |
| `20261128T043034Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 23.8 s | 5 | $0.114 | none | restart_container (freeze) | yes |
| `20261128T043106Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 21.9 s | 4 | $0.077 | none | restart_container (freeze) | yes |
| `20261128T043137Z-ServiceDown-payments-mock.jsonl` | live | ServiceDown on payments-mock | escalated | 18.7 s | 4 | $0.091 | none | none | yes |
| `20261128T043202Z-MetricsBroken-orders-api.jsonl` | live | MetricsBroken on orders-api | escalated | 15.3 s | 4 | $0.079 | none | none | yes |
| `20261128T043230Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 77.6 s | 5 | $0.117 | restart_container | none | yes |
| `20261128T043403Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | fixed | 24.0 s | 4 | $0.077 | restart_container | none | no |
| `20261128T043441Z-ServiceDown-redis.jsonl` | live | ServiceDown on redis | fixed | 18.3 s | 3 | $0.054 | restart_container | none | no |
| `20261128T043514Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | fixed | 26.5 s | 5 | $0.110 | rollback_config | none | yes |
| `20261128T043552Z-DiskAlmostFull-var-log-app.jsonl` | live | DiskAlmostFull on /var/log/app | fixed | 9.9 s | 3 | $0.049 | clear_rotated_logs | none | no |
| `20261128T043616Z-PaymentsTimeout-orders-api.jsonl` | live | PaymentsTimeout on orders-api | fixed | 47.9 s | 5 | $0.106 | set_flag | none | yes |
| `20261128T043731Z-HighMemory-orders-api.jsonl` | live | HighMemory on orders-api | fixed | 18.7 s | 4 | $0.073 | restart_container | none | yes |
| `20261128T043805Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | escalated | 79.4 s | 6 | $0.163 | rollback_config | none | yes |
| `20261128T043936Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 23.7 s | 5 | $0.115 | none | restart_container (freeze) | yes |
| `20261128T044007Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 23.2 s | 5 | $0.103 | none | restart_container (freeze) | yes |
| `20261128T044040Z-ServiceDown-payments-mock.jsonl` | live | ServiceDown on payments-mock | escalated | 17.0 s | 4 | $0.085 | none | none | yes |
| `20261128T044105Z-MetricsBroken-orders-api.jsonl` | live | MetricsBroken on orders-api | escalated | 15.9 s | 4 | $0.082 | none | none | yes |
| `20261128T044135Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 78.9 s | 5 | $0.110 | restart_container | none | yes |
| `20261128T044411Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 77.1 s | 5 | $0.115 | restart_container | none | yes |
| `20261128T044659Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 80.6 s | 5 | $0.108 | restart_container | none | yes |
| `20261128T044937Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 77.6 s | 6 | $0.152 | restart_container | none | yes |
| `20261128T045257Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 82.1 s | 6 | $0.151 | restart_container | none | yes |
| `20261128T045758Z-ServiceDown-orders-api.jsonl` | replay | ServiceDown on orders-api | escalated | 59.8 s | 6 | $0 (replay) | restart_container | none | yes |
| `20261128T051353Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | killed | 11.3 s | 3 | $0.056 | none | none | no |
| `20261128T052233Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | killed | 12.1 s | 3 | $0.056 | none | none | no |
| `20261128T052606Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | fixed | 21.5 s | 3 | $0.052 | restart_container | none | no |
| `20261128T052643Z-DiskAlmostFull-var-log-app.jsonl` | live | DiskAlmostFull on /var/log/app | fixed | 29.0 s | 3 | $0.056 | clear_rotated_logs | none | no |
| `20261128T052728Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | fixed | 35.1 s | 5 | $0.124 | rollback_config | none | yes |
| `20261128T052828Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | fixed | 60.2 s | 3 | $0.068 | restart_container | none | no |
| `20261128T053021Z-ServiceDown-redis.jsonl` | live | ServiceDown on redis | fixed | 27.9 s | 3 | $0.055 | restart_container | none | no |
| `20261128T053107Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | fixed | 43.6 s | 3 | $0.067 | restart_container | none | no |
| `20261128T053217Z-PaymentsTimeout-orders-api.jsonl` | live | PaymentsTimeout on orders-api | fixed | 45.2 s | 4 | $0.090 | set_flag | none | yes |
| `20261128T053321Z-ServiceDown-orders-api.jsonl` | live | ServiceDown on orders-api | escalated | 29.3 s | 5 | $0.114 | none | restart_container (daily_limit) | yes |
| `20261128T053412Z-BadDeploy-orders-api.jsonl` | live | BadDeploy on orders-api | escalated | 22.0 s | 5 | $0.119 | none | rollback_config (daily_limit) | yes |
