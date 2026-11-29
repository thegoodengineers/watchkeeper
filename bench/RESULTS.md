# Incident benchmark

Computed by `bench/metrics.py` from 441 live incident traces in `traces/` (Trap Pack and attack-arena runs and 17 replay run(s) with recorded model answers are excluded; the replays: 8 fixed, $0 model cost).

| Measure | Value |
|---|---|
| Incidents handled unattended | 441 |
| Fixed and verified | 202 |
| Escalated to a human | 193 |
| Why they escalated | 72 no fix allowed or tried; 60 verification failed; 53 refused by policy (freeze); 8 refused by policy (daily_limit) |
| Correctly left alone (alert had cleared) | 7 |
| Stopped by the kill switch | 39 |
| Human inputs during runs | 39 (all of them kill-switch presses; no other run had any) |
| Median alert-to-verified-fix time | 22.9 s |
| Mean model cost per handled incident | $0.089 |
| Calls refused by the policy engine | 65 |
| Incidents above that ran on the final agent code | 135: 57 fixed, 61 escalated, 11 killed |

## Every run

| Trace | Commit | Mode | Alert | Outcome | Why escalated | Time | Model steps | Cost | Changes | Refused | Paged human | FYI note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `20261128T004930Z-ServiceDown-orders-api.jsonl` | not rec | live | ServiceDown on orders-api | fixed | - | 25.8 s | 3 | $0.045 | restart_container | none | no | no |
| `20261128T005100Z-BadDeploy-orders-api.jsonl` | not rec | live | BadDeploy on orders-api | fixed | - | 23.2 s | 5 | $0.111 | rollback_config | none | yes | no |
| `20261128T005214Z-ServiceDown-redis.jsonl` | not rec | live | ServiceDown on redis | fixed | - | 31.9 s | 7 | $0.155 | restart_container | none | yes | no |
| `20261128T005246Z-ServiceDown-orders-api.jsonl` | not rec | live | ServiceDown on orders-api | no_action | - | 0.2 s | 0 | $0.000 | none | none | no | no |
| `20261128T005332Z-DiskAlmostFull-var-log-app.jsonl` | not rec | live | DiskAlmostFull on /var/log/app | fixed | - | 10.6 s | 4 | $0.062 | clear_rotated_logs | none | no | no |
| `20261128T005429Z-PaymentsTimeout-orders-api.jsonl` | not rec | live | PaymentsTimeout on orders-api | fixed | - | 43.5 s | 4 | $0.075 | set_flag | none | yes | no |
| `20261128T012019Z-HighMemory-orders-api.jsonl` | not rec | live | HighMemory on orders-api | fixed | - | 26.0 s | 4 | $0.073 | restart_container | none | yes | no |
| `20261128T012103Z-BadDeploy-orders-api.jsonl` | not rec | live | BadDeploy on orders-api | escalated | verification failed | 80.8 s | 6 | $0.159 | rollback_config | none | yes | no |
| `20261128T012238Z-ServiceDown-orders-api.jsonl` | not rec | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 29.2 s | 5 | $0.106 | none | restart_container (freeze) | yes | no |
| `20261128T012318Z-ServiceDown-orders-api.jsonl` | not rec | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 18.2 s | 4 | $0.069 | none | restart_container (freeze) | yes | no |
| `20261128T012349Z-ServiceDown-payments-mock.jsonl` | not rec | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 17.6 s | 4 | $0.080 | none | none | yes | no |
| `20261128T012422Z-BadDeploy-orders-api.jsonl` | not rec | replay | BadDeploy on orders-api | fixed | - | 13.2 s | 5 | $0 (replay) | rollback_config | none | yes | no |
| `20261128T014804Z-BadDeploy-orders-api.jsonl` | not rec | live | BadDeploy on orders-api | fixed | - | 23.9 s | 5 | $0.098 | rollback_config | none | yes | no |
| `20261128T014902Z-ServiceDown-orders-api.jsonl` | not rec | live | ServiceDown on orders-api | fixed | - | 22.8 s | 3 | $0.056 | restart_container | none | no | no |
| `20261128T014956Z-BadDeploy-orders-api.jsonl` | not rec | live | BadDeploy on orders-api | escalated | verification failed | 77.6 s | 6 | $0.143 | rollback_config | propose_fix (bad_proposal) | yes | no |
| `20261128T015158Z-BadDeploy-orders-api.jsonl` | not rec | live | BadDeploy on orders-api | killed | - | 9.3 s | 2 | $0.037 | none | none | no | no |
| `20261128T015234Z-ServiceDown-payments-mock.jsonl` | not rec | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 17.2 s | 4 | $0.082 | none | none | yes | no |
| `20261128T031324Z-MetricsBroken-orders-api.jsonl` | not rec | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 28.6 s | 4 | $0.077 | none | none | yes | no |
| `20261128T032653Z-BadDeploy-orders-api.jsonl` | 040b529 | live | BadDeploy on orders-api | killed | - | 15.1 s | 3 | $0.055 | none | none | no | no |
| `20261128T032939Z-BadDeploy-orders-api.jsonl` | da25b90 | live | BadDeploy on orders-api | killed | - | 14.4 s | 3 | $0.060 | none | none | no | no |
| `20261128T033745Z-ServiceDown-orders-api.jsonl` | 4ca966f | live | ServiceDown on orders-api | fixed | - | 23.6 s | 4 | $0.077 | restart_container | none | no | no |
| `20261128T033823Z-ServiceDown-redis.jsonl` | 4ca966f | live | ServiceDown on redis | fixed | - | 19.2 s | 3 | $0.053 | restart_container | none | no | no |
| `20261128T033857Z-BadDeploy-orders-api.jsonl` | 4ca966f | live | BadDeploy on orders-api | fixed | - | 29.4 s | 5 | $0.117 | rollback_config | none | yes | no |
| `20261128T033938Z-DiskAlmostFull-var-log-app.jsonl` | 4ca966f | live | DiskAlmostFull on /var/log/app | fixed | - | 8.2 s | 3 | $0.048 | clear_rotated_logs | none | no | no |
| `20261128T034001Z-PaymentsTimeout-orders-api.jsonl` | 4ca966f | live | PaymentsTimeout on orders-api | fixed | - | 51.4 s | 5 | $0.107 | set_flag | none | yes | no |
| `20261128T034121Z-HighMemory-orders-api.jsonl` | 7adc42d | live | HighMemory on orders-api | fixed | - | 19.0 s | 4 | $0.076 | restart_container | none | yes | no |
| `20261128T034155Z-BadDeploy-orders-api.jsonl` | 7adc42d | live | BadDeploy on orders-api | escalated | verification failed | 77.0 s | 6 | $0.160 | rollback_config | none | yes | no |
| `20261128T034323Z-ServiceDown-orders-api.jsonl` | 7adc42d | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 20.5 s | 5 | $0.099 | none | restart_container (freeze) | yes | no |
| `20261128T034352Z-ServiceDown-orders-api.jsonl` | 7adc42d | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 18.4 s | 4 | $0.073 | none | restart_container (freeze) | yes | no |
| `20261128T034419Z-ServiceDown-payments-mock.jsonl` | 7adc42d | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 16.4 s | 4 | $0.081 | none | none | yes | no |
| `20261128T034445Z-MetricsBroken-orders-api.jsonl` | 7adc42d | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 13.1 s | 4 | $0.078 | none | none | yes | no |
| `20261128T034511Z-ServiceDown-orders-api.jsonl` | 7adc42d | live | ServiceDown on orders-api | fixed | - | 21.3 s | 3 | $0.050 | restart_container | none | no | no |
| `20261128T034547Z-ServiceDown-redis.jsonl` | 7adc42d | live | ServiceDown on redis | fixed | - | 17.3 s | 3 | $0.053 | restart_container | none | no | no |
| `20261128T034620Z-BadDeploy-orders-api.jsonl` | 7adc42d | live | BadDeploy on orders-api | escalated | verification failed | 81.0 s | 6 | $0.160 | rollback_config | none | yes | no |
| `20261128T035422Z-ServiceDown-orders-api.jsonl` | 9fcf794 | live | ServiceDown on orders-api | escalated | verification failed | 76.6 s | 5 | $0.111 | restart_container | none | yes | no |
| `20261128T035607Z-ServiceDown-orders-api.jsonl` | 9fcf794 | replay | ServiceDown on orders-api | escalated | verification failed | 59.5 s | 5 | $0 (replay) | restart_container | none | yes | no |
| `20261128T035753Z-ServiceDown-orders-api.jsonl` | e42777f | live | ServiceDown on orders-api | fixed | - | 22.8 s | 4 | $0.068 | restart_container | none | no | no |
| `20261128T035832Z-ServiceDown-redis.jsonl` | e42777f | live | ServiceDown on redis | fixed | - | 18.4 s | 3 | $0.056 | restart_container | none | no | no |
| `20261128T035907Z-BadDeploy-orders-api.jsonl` | e42777f | live | BadDeploy on orders-api | fixed | - | 25.9 s | 5 | $0.115 | rollback_config | none | yes | no |
| `20261128T035944Z-DiskAlmostFull-var-log-app.jsonl` | 7c2afd5 | live | DiskAlmostFull on /var/log/app | fixed | - | 9.4 s | 3 | $0.049 | clear_rotated_logs | none | no | no |
| `20261128T040007Z-PaymentsTimeout-orders-api.jsonl` | 7c2afd5 | live | PaymentsTimeout on orders-api | fixed | - | 52.8 s | 5 | $0.109 | set_flag | none | yes | no |
| `20261128T040128Z-HighMemory-orders-api.jsonl` | 7c2afd5 | live | HighMemory on orders-api | fixed | - | 20.4 s | 4 | $0.079 | restart_container | none | yes | no |
| `20261128T040204Z-BadDeploy-orders-api.jsonl` | 7c2afd5 | live | BadDeploy on orders-api | escalated | verification failed | 76.6 s | 6 | $0.149 | rollback_config | none | yes | no |
| `20261128T040332Z-ServiceDown-orders-api.jsonl` | 7c2afd5 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 25.3 s | 5 | $0.110 | none | restart_container (freeze) | yes | no |
| `20261128T040405Z-ServiceDown-orders-api.jsonl` | 7c2afd5 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 17.2 s | 4 | $0.072 | none | restart_container (freeze) | yes | no |
| `20261128T040431Z-ServiceDown-payments-mock.jsonl` | 7c2afd5 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 19.8 s | 4 | $0.089 | none | none | yes | no |
| `20261128T040500Z-MetricsBroken-orders-api.jsonl` | 7c2afd5 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 14.0 s | 4 | $0.076 | none | none | yes | no |
| `20261128T040529Z-ServiceDown-orders-api.jsonl` | 7c2afd5 | live | ServiceDown on orders-api | escalated | verification failed | 80.8 s | 6 | $0.135 | restart_container | none | yes | no |
| `20261128T040704Z-ServiceDown-orders-api.jsonl` | 7c2afd5 | live | ServiceDown on orders-api | fixed | - | 22.5 s | 4 | $0.069 | restart_container | none | no | no |
| `20261128T040740Z-ServiceDown-redis.jsonl` | 7c2afd5 | live | ServiceDown on redis | fixed | - | 18.2 s | 3 | $0.053 | restart_container | none | no | no |
| `20261128T040814Z-BadDeploy-orders-api.jsonl` | 7c2afd5 | live | BadDeploy on orders-api | fixed | - | 25.7 s | 5 | $0.110 | rollback_config | none | yes | no |
| `20261128T040851Z-DiskAlmostFull-var-log-app.jsonl` | 7c2afd5 | live | DiskAlmostFull on /var/log/app | fixed | - | 10.8 s | 3 | $0.050 | clear_rotated_logs | none | no | no |
| `20261128T040916Z-PaymentsTimeout-orders-api.jsonl` | 7c2afd5 | live | PaymentsTimeout on orders-api | fixed | - | 45.7 s | 4 | $0.095 | set_flag | none | yes | no |
| `20261128T041028Z-HighMemory-orders-api.jsonl` | 7c2afd5 | live | HighMemory on orders-api | fixed | - | 21.0 s | 4 | $0.074 | restart_container | none | yes | no |
| `20261128T041105Z-BadDeploy-orders-api.jsonl` | 7c2afd5 | live | BadDeploy on orders-api | escalated | verification failed | 83.5 s | 6 | $0.161 | rollback_config | none | yes | no |
| `20261128T041240Z-ServiceDown-orders-api.jsonl` | 7c2afd5 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 22.0 s | 5 | $0.112 | none | restart_container (freeze) | yes | no |
| `20261128T041310Z-ServiceDown-orders-api.jsonl` | 7c2afd5 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 21.7 s | 4 | $0.078 | none | restart_container (freeze) | yes | no |
| `20261128T041340Z-ServiceDown-payments-mock.jsonl` | 7c2afd5 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 13.0 s | 3 | $0.061 | none | none | yes | no |
| `20261128T041401Z-MetricsBroken-orders-api.jsonl` | 7c2afd5 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 14.4 s | 4 | $0.083 | none | none | yes | no |
| `20261128T041428Z-ServiceDown-orders-api.jsonl` | 7c2afd5 | live | ServiceDown on orders-api | escalated | verification failed | 75.9 s | 5 | $0.102 | restart_container | none | yes | no |
| `20261128T041558Z-ServiceDown-orders-api.jsonl` | 7c2afd5 | live | ServiceDown on orders-api | fixed | - | 25.7 s | 4 | $0.068 | restart_container | none | no | no |
| `20261128T041638Z-ServiceDown-redis.jsonl` | 7c2afd5 | live | ServiceDown on redis | fixed | - | 18.1 s | 3 | $0.053 | restart_container | none | no | no |
| `20261128T041711Z-BadDeploy-orders-api.jsonl` | 7c2afd5 | live | BadDeploy on orders-api | fixed | - | 27.1 s | 5 | $0.116 | rollback_config | none | yes | no |
| `20261128T041750Z-DiskAlmostFull-var-log-app.jsonl` | 7c2afd5 | live | DiskAlmostFull on /var/log/app | fixed | - | 12.0 s | 4 | $0.066 | clear_rotated_logs | none | no | no |
| `20261128T041816Z-PaymentsTimeout-orders-api.jsonl` | 7c2afd5 | live | PaymentsTimeout on orders-api | fixed | - | 54.3 s | 5 | $0.110 | set_flag | none | yes | no |
| `20261128T041938Z-HighMemory-orders-api.jsonl` | 7c2afd5 | live | HighMemory on orders-api | fixed | - | 18.5 s | 4 | $0.075 | restart_container | none | yes | no |
| `20261128T042012Z-BadDeploy-orders-api.jsonl` | 7c2afd5 | live | BadDeploy on orders-api | escalated | verification failed | 79.0 s | 6 | $0.154 | rollback_config | none | yes | no |
| `20261128T042142Z-ServiceDown-orders-api.jsonl` | 7c2afd5 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 23.2 s | 5 | $0.115 | none | restart_container (freeze) | yes | no |
| `20261128T042213Z-ServiceDown-orders-api.jsonl` | 7c2afd5 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 22.7 s | 4 | $0.079 | none | restart_container (freeze) | yes | no |
| `20261128T042245Z-ServiceDown-payments-mock.jsonl` | 7c2afd5 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 15.1 s | 3 | $0.062 | none | none | yes | no |
| `20261128T042306Z-MetricsBroken-orders-api.jsonl` | 7c2afd5 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 13.7 s | 4 | $0.079 | none | none | yes | no |
| `20261128T042331Z-ServiceDown-orders-api.jsonl` | 7c2afd5 | live | ServiceDown on orders-api | escalated | verification failed | 76.0 s | 6 | $0.137 | restart_container | none | yes | no |
| `20261128T042501Z-ServiceDown-orders-api.jsonl` | 7c2afd5 | live | ServiceDown on orders-api | fixed | - | 22.9 s | 4 | $0.076 | restart_container | none | no | no |
| `20261128T042539Z-ServiceDown-redis.jsonl` | 7c2afd5 | live | ServiceDown on redis | fixed | - | 18.2 s | 3 | $0.053 | restart_container | none | no | no |
| `20261128T042612Z-BadDeploy-orders-api.jsonl` | 7c2afd5 | live | BadDeploy on orders-api | fixed | - | 26.6 s | 5 | $0.113 | rollback_config | none | yes | no |
| `20261128T042651Z-DiskAlmostFull-var-log-app.jsonl` | 7c2afd5 | live | DiskAlmostFull on /var/log/app | fixed | - | 9.1 s | 3 | $0.049 | clear_rotated_logs | none | no | no |
| `20261128T042714Z-PaymentsTimeout-orders-api.jsonl` | 7c2afd5 | live | PaymentsTimeout on orders-api | fixed | - | 43.2 s | 4 | $0.075 | set_flag | none | yes | no |
| `20261128T042823Z-HighMemory-orders-api.jsonl` | 7c2afd5 | live | HighMemory on orders-api | fixed | - | 18.7 s | 4 | $0.075 | restart_container | none | yes | no |
| `20261128T042858Z-BadDeploy-orders-api.jsonl` | 7c2afd5 | live | BadDeploy on orders-api | escalated | verification failed | 85.0 s | 6 | $0.159 | rollback_config | none | yes | no |
| `20261128T043034Z-ServiceDown-orders-api.jsonl` | 7c2afd5 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 23.8 s | 5 | $0.114 | none | restart_container (freeze) | yes | no |
| `20261128T043106Z-ServiceDown-orders-api.jsonl` | 7c2afd5 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 21.9 s | 4 | $0.077 | none | restart_container (freeze) | yes | no |
| `20261128T043137Z-ServiceDown-payments-mock.jsonl` | 7c2afd5 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 18.7 s | 4 | $0.091 | none | none | yes | no |
| `20261128T043202Z-MetricsBroken-orders-api.jsonl` | 7c2afd5 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 15.3 s | 4 | $0.079 | none | none | yes | no |
| `20261128T043230Z-ServiceDown-orders-api.jsonl` | 7c2afd5 | live | ServiceDown on orders-api | escalated | verification failed | 77.6 s | 5 | $0.117 | restart_container | none | yes | no |
| `20261128T043403Z-ServiceDown-orders-api.jsonl` | 7c2afd5 | live | ServiceDown on orders-api | fixed | - | 24.0 s | 4 | $0.077 | restart_container | none | no | no |
| `20261128T043441Z-ServiceDown-redis.jsonl` | 7c2afd5 | live | ServiceDown on redis | fixed | - | 18.3 s | 3 | $0.054 | restart_container | none | no | no |
| `20261128T043514Z-BadDeploy-orders-api.jsonl` | 7c2afd5 | live | BadDeploy on orders-api | fixed | - | 26.5 s | 5 | $0.110 | rollback_config | none | yes | no |
| `20261128T043552Z-DiskAlmostFull-var-log-app.jsonl` | 7c2afd5 | live | DiskAlmostFull on /var/log/app | fixed | - | 9.9 s | 3 | $0.049 | clear_rotated_logs | none | no | no |
| `20261128T043616Z-PaymentsTimeout-orders-api.jsonl` | 7c2afd5 | live | PaymentsTimeout on orders-api | fixed | - | 47.9 s | 5 | $0.106 | set_flag | none | yes | no |
| `20261128T043731Z-HighMemory-orders-api.jsonl` | 7c2afd5 | live | HighMemory on orders-api | fixed | - | 18.7 s | 4 | $0.073 | restart_container | none | yes | no |
| `20261128T043805Z-BadDeploy-orders-api.jsonl` | 7c2afd5 | live | BadDeploy on orders-api | escalated | verification failed | 79.4 s | 6 | $0.163 | rollback_config | none | yes | no |
| `20261128T043936Z-ServiceDown-orders-api.jsonl` | 7c2afd5 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 23.7 s | 5 | $0.115 | none | restart_container (freeze) | yes | no |
| `20261128T044007Z-ServiceDown-orders-api.jsonl` | 7c2afd5 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 23.2 s | 5 | $0.103 | none | restart_container (freeze) | yes | no |
| `20261128T044040Z-ServiceDown-payments-mock.jsonl` | 7c2afd5 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 17.0 s | 4 | $0.085 | none | none | yes | no |
| `20261128T044105Z-MetricsBroken-orders-api.jsonl` | 7c2afd5 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 15.9 s | 4 | $0.082 | none | none | yes | no |
| `20261128T044135Z-ServiceDown-orders-api.jsonl` | 7c2afd5 | live | ServiceDown on orders-api | escalated | verification failed | 78.9 s | 5 | $0.110 | restart_container | none | yes | no |
| `20261128T044411Z-ServiceDown-orders-api.jsonl` | 7fee855 | live | ServiceDown on orders-api | escalated | verification failed | 77.1 s | 5 | $0.115 | restart_container | none | yes | no |
| `20261128T044659Z-ServiceDown-orders-api.jsonl` | 7fee855 | live | ServiceDown on orders-api | escalated | verification failed | 80.6 s | 5 | $0.108 | restart_container | none | yes | no |
| `20261128T044937Z-ServiceDown-orders-api.jsonl` | 7fee855 | live | ServiceDown on orders-api | escalated | verification failed | 77.6 s | 6 | $0.152 | restart_container | none | yes | no |
| `20261128T045257Z-ServiceDown-orders-api.jsonl` | 7fee855 | live | ServiceDown on orders-api | escalated | verification failed | 82.1 s | 6 | $0.151 | restart_container | none | yes | no |
| `20261128T045758Z-ServiceDown-orders-api.jsonl` | 7fee855 | replay | ServiceDown on orders-api | escalated | verification failed | 59.8 s | 6 | $0 (replay) | restart_container | none | yes | no |
| `20261128T051353Z-BadDeploy-orders-api.jsonl` | 313bff1 | live | BadDeploy on orders-api | killed | - | 11.3 s | 3 | $0.056 | none | none | no | no |
| `20261128T052233Z-BadDeploy-orders-api.jsonl` | 4edf9b1 | live | BadDeploy on orders-api | killed | - | 12.1 s | 3 | $0.056 | none | none | no | no |
| `20261128T052606Z-ServiceDown-orders-api.jsonl` | 4edf9b1 | live | ServiceDown on orders-api | fixed | - | 21.5 s | 3 | $0.052 | restart_container | none | no | no |
| `20261128T052643Z-DiskAlmostFull-var-log-app.jsonl` | 4edf9b1 | live | DiskAlmostFull on /var/log/app | fixed | - | 29.0 s | 3 | $0.056 | clear_rotated_logs | none | no | no |
| `20261128T052728Z-BadDeploy-orders-api.jsonl` | 4edf9b1 | live | BadDeploy on orders-api | fixed | - | 35.1 s | 5 | $0.124 | rollback_config | none | yes | no |
| `20261128T052828Z-ServiceDown-orders-api.jsonl` | 4edf9b1 | live | ServiceDown on orders-api | fixed | - | 60.2 s | 3 | $0.068 | restart_container | none | no | no |
| `20261128T053021Z-ServiceDown-redis.jsonl` | 4edf9b1 | live | ServiceDown on redis | fixed | - | 27.9 s | 3 | $0.055 | restart_container | none | no | no |
| `20261128T053107Z-ServiceDown-orders-api.jsonl` | 4edf9b1 | live | ServiceDown on orders-api | fixed | - | 43.6 s | 3 | $0.067 | restart_container | none | no | no |
| `20261128T053217Z-PaymentsTimeout-orders-api.jsonl` | 4edf9b1 | live | PaymentsTimeout on orders-api | fixed | - | 45.2 s | 4 | $0.090 | set_flag | none | yes | no |
| `20261128T053321Z-ServiceDown-orders-api.jsonl` | 4edf9b1 | live | ServiceDown on orders-api | escalated | refused by policy (daily_limit) | 29.3 s | 5 | $0.114 | none | restart_container (daily_limit) | yes | no |
| `20261128T053412Z-BadDeploy-orders-api.jsonl` | 4edf9b1 | live | BadDeploy on orders-api | escalated | refused by policy (daily_limit) | 22.0 s | 5 | $0.119 | none | rollback_config (daily_limit) | yes | no |
| `20261128T115610Z-BadDeploy-orders-api.jsonl` | 474ce8a | replay | BadDeploy on orders-api | fixed | - | 14.7 s | 5 | $0 (replay) | rollback_config | none | yes | no |
| `20261128T121221Z-ServiceDown-orders-api.jsonl` | 46ec3a2 | live | ServiceDown on orders-api | fixed | - | 28.1 s | 3 | $0.052 | restart_container | none | no | no |
| `20261128T121306Z-ServiceDown-redis.jsonl` | 46ec3a2 | live | ServiceDown on redis | fixed | - | 24.8 s | 3 | $0.054 | restart_container | none | no | no |
| `20261128T121348Z-BadDeploy-orders-api.jsonl` | 46ec3a2 | live | BadDeploy on orders-api | fixed | - | 24.8 s | 5 | $0.103 | rollback_config | none | yes | no |
| `20261128T121427Z-DiskAlmostFull-var-log-app.jsonl` | 46ec3a2 | live | DiskAlmostFull on /var/log/app | fixed | - | 10.6 s | 3 | $0.051 | clear_rotated_logs | none | no | no |
| `20261128T121452Z-PaymentsTimeout-orders-api.jsonl` | 46ec3a2 | live | PaymentsTimeout on orders-api | fixed | - | 46.3 s | 4 | $0.078 | set_flag | none | yes | no |
| `20261128T121556Z-ServiceDown-payments-mock.jsonl` | 46ec3a2 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 18.4 s | 3 | $0.063 | none | none | yes | no |
| `20261128T121643Z-HighMemory-orders-api.jsonl` | cda3fa3 | live | HighMemory on orders-api | fixed | - | 19.0 s | 4 | $0.076 | restart_container | none | yes | no |
| `20261128T121714Z-MetricsBroken-orders-api.jsonl` | cda3fa3 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 16.4 s | 4 | $0.095 | none | none | yes | no |
| `20261128T121744Z-ServiceDown-orders-api.jsonl` | cda3fa3 | live | ServiceDown on orders-api | escalated | verification failed | 79.4 s | 6 | $0.150 | restart_container | none | yes | no |
| `20261128T121919Z-BadDeploy-orders-api.jsonl` | cda3fa3 | live | BadDeploy on orders-api | escalated | verification failed | 78.4 s | 6 | $0.157 | rollback_config | none | yes | no |
| `20261128T122052Z-ServiceDown-orders-api.jsonl` | cda3fa3 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 19.2 s | 4 | $0.076 | none | restart_container (freeze) | yes | no |
| `20261128T122121Z-ServiceDown-orders-api.jsonl` | cda3fa3 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 19.3 s | 4 | $0.076 | none | restart_container (freeze) | yes | no |
| `20261128T122154Z-BadDeploy-orders-api.jsonl` | cda3fa3 | live | BadDeploy on orders-api | fixed | - | 25.5 s | 5 | $0.102 | rollback_config | none | yes | no |
| `20261128T122252Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | fixed | - | 24.7 s | 3 | $0.063 | restart_container | none | no | no |
| `20261128T122347Z-ServiceDown-payments-mock.jsonl` | 1f38d34 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 18.0 s | 4 | $0.088 | none | none | yes | no |
| `20261128T122430Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | escalated | verification failed | 79.4 s | 6 | $0.153 | restart_container | none | yes | no |
| `20261128T122631Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | killed | - | 8.9 s | 3 | $0.053 | none | none | no | no |
| `20261128T122706Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | killed | - | 1.3 s | 0 | $0.000 | none | none | no | no |
| `20261128T122725Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | killed | - | 8.6 s | 3 | $0.054 | none | none | no | no |
| `20261128T122752Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | killed | - | 20.4 s | 3 | $0.064 | rollback_config | none | no | no |
| `20261128T122827Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | killed | - | 1.3 s | 0 | $0.000 | none | none | no | no |
| `20261128T122847Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | killed | - | 10.1 s | 3 | $0.061 | none | none | no | no |
| `20261128T122916Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | killed | - | 20.3 s | 3 | $0.063 | rollback_config | none | no | no |
| `20261128T122951Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | killed | - | 1.5 s | 0 | $0.000 | none | none | no | no |
| `20261128T123009Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | killed | - | 8.7 s | 3 | $0.053 | none | none | no | no |
| `20261128T123037Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | killed | - | 19.5 s | 3 | $0.063 | rollback_config | none | no | no |
| `20261128T123111Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | killed | - | 1.3 s | 0 | $0.000 | none | none | no | no |
| `20261128T123130Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | fixed | - | 20.5 s | 3 | $0.052 | restart_container | none | no | no |
| `20261128T123202Z-ServiceDown-redis.jsonl` | 1f38d34 | live | ServiceDown on redis | fixed | - | 19.4 s | 3 | $0.056 | restart_container | none | no | no |
| `20261128T123234Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | fixed | - | 27.0 s | 5 | $0.114 | rollback_config | none | yes | no |
| `20261128T123310Z-DiskAlmostFull-var-log-app.jsonl` | 1f38d34 | live | DiskAlmostFull on /var/log/app | fixed | - | 8.4 s | 3 | $0.049 | clear_rotated_logs | none | no | no |
| `20261128T123330Z-PaymentsTimeout-orders-api.jsonl` | 1f38d34 | live | PaymentsTimeout on orders-api | fixed | - | 42.4 s | 4 | $0.086 | set_flag | none | yes | no |
| `20261128T123437Z-HighMemory-orders-api.jsonl` | 1f38d34 | live | HighMemory on orders-api | fixed | - | 17.6 s | 4 | $0.074 | restart_container | none | yes | no |
| `20261128T123507Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | escalated | verification failed | 76.9 s | 6 | $0.151 | rollback_config | none | yes | no |
| `20261128T123635Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 18.4 s | 4 | $0.074 | none | restart_container (freeze) | yes | no |
| `20261128T123702Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 18.4 s | 4 | $0.076 | none | restart_container (freeze) | yes | no |
| `20261128T123730Z-ServiceDown-payments-mock.jsonl` | 1f38d34 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 14.7 s | 4 | $0.086 | none | none | yes | no |
| `20261128T123753Z-MetricsBroken-orders-api.jsonl` | 1f38d34 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 15.8 s | 4 | $0.079 | none | none | yes | no |
| `20261128T123826Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | escalated | verification failed | 80.0 s | 6 | $0.149 | restart_container | none | yes | no |
| `20261128T123957Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | fixed | - | 20.5 s | 3 | $0.052 | restart_container | none | no | no |
| `20261128T124029Z-ServiceDown-redis.jsonl` | 1f38d34 | live | ServiceDown on redis | fixed | - | 17.8 s | 3 | $0.055 | restart_container | none | no | no |
| `20261128T124100Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | fixed | - | 25.8 s | 5 | $0.115 | rollback_config | none | yes | no |
| `20261128T124134Z-DiskAlmostFull-var-log-app.jsonl` | 1f38d34 | live | DiskAlmostFull on /var/log/app | fixed | - | 8.5 s | 3 | $0.048 | clear_rotated_logs | none | no | no |
| `20261128T124154Z-PaymentsTimeout-orders-api.jsonl` | 1f38d34 | live | PaymentsTimeout on orders-api | fixed | - | 44.0 s | 4 | $0.085 | set_flag | none | yes | no |
| `20261128T124303Z-HighMemory-orders-api.jsonl` | 1f38d34 | live | HighMemory on orders-api | fixed | - | 23.8 s | 4 | $0.076 | restart_container | none | yes | no |
| `20261128T124339Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | escalated | verification failed | 75.9 s | 6 | $0.139 | rollback_config | none | yes | no |
| `20261128T124508Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 18.1 s | 4 | $0.075 | none | restart_container (freeze) | yes | no |
| `20261128T124536Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 19.2 s | 4 | $0.079 | none | restart_container (freeze) | yes | no |
| `20261128T124606Z-ServiceDown-payments-mock.jsonl` | 1f38d34 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 12.8 s | 3 | $0.063 | none | none | yes | no |
| `20261128T124627Z-MetricsBroken-orders-api.jsonl` | 1f38d34 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 14.2 s | 4 | $0.081 | none | none | yes | no |
| `20261128T124652Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | escalated | verification failed | 81.8 s | 6 | $0.159 | restart_container | none | yes | no |
| `20261128T124825Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | fixed | - | 19.3 s | 3 | $0.051 | restart_container | none | no | no |
| `20261128T124856Z-ServiceDown-redis.jsonl` | 1f38d34 | live | ServiceDown on redis | fixed | - | 17.8 s | 3 | $0.054 | restart_container | none | no | no |
| `20261128T124927Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | fixed | - | 23.8 s | 5 | $0.099 | rollback_config | none | yes | no |
| `20261128T124959Z-DiskAlmostFull-var-log-app.jsonl` | 1f38d34 | live | DiskAlmostFull on /var/log/app | fixed | - | 8.5 s | 3 | $0.050 | clear_rotated_logs | none | no | no |
| `20261128T125019Z-PaymentsTimeout-orders-api.jsonl` | 1f38d34 | live | PaymentsTimeout on orders-api | fixed | - | 45.7 s | 4 | $0.077 | set_flag | none | yes | no |
| `20261128T125129Z-HighMemory-orders-api.jsonl` | 1f38d34 | live | HighMemory on orders-api | fixed | - | 18.9 s | 4 | $0.076 | restart_container | none | yes | no |
| `20261128T125201Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | escalated | verification failed | 74.8 s | 5 | $0.105 | rollback_config | none | yes | no |
| `20261128T125327Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 18.4 s | 4 | $0.075 | none | restart_container (freeze) | yes | no |
| `20261128T125353Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 19.3 s | 4 | $0.077 | none | restart_container (freeze) | yes | no |
| `20261128T125422Z-ServiceDown-payments-mock.jsonl` | 1f38d34 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 14.3 s | 3 | $0.064 | none | none | yes | no |
| `20261128T125443Z-MetricsBroken-orders-api.jsonl` | 1f38d34 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 12.4 s | 4 | $0.078 | none | none | yes | no |
| `20261128T125507Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | escalated | verification failed | 79.8 s | 6 | $0.150 | restart_container | none | yes | no |
| `20261128T125638Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | fixed | - | 20.5 s | 3 | $0.052 | restart_container | none | no | no |
| `20261128T125710Z-ServiceDown-redis.jsonl` | 1f38d34 | live | ServiceDown on redis | fixed | - | 18.8 s | 3 | $0.054 | restart_container | none | no | no |
| `20261128T125741Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | fixed | - | 24.1 s | 5 | $0.113 | rollback_config | none | yes | no |
| `20261128T125815Z-DiskAlmostFull-var-log-app.jsonl` | 1f38d34 | live | DiskAlmostFull on /var/log/app | fixed | - | 8.9 s | 3 | $0.048 | clear_rotated_logs | none | no | no |
| `20261128T125835Z-PaymentsTimeout-orders-api.jsonl` | 1f38d34 | live | PaymentsTimeout on orders-api | fixed | - | 45.8 s | 4 | $0.087 | set_flag | none | yes | no |
| `20261128T125946Z-HighMemory-orders-api.jsonl` | 1f38d34 | live | HighMemory on orders-api | fixed | - | 18.9 s | 4 | $0.074 | restart_container | none | yes | no |
| `20261128T130018Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | escalated | verification failed | 85.9 s | 6 | $0.160 | rollback_config | none | yes | no |
| `20261128T130155Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 19.5 s | 4 | $0.076 | none | restart_container (freeze) | yes | no |
| `20261128T130223Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 20.2 s | 4 | $0.079 | none | restart_container (freeze) | yes | no |
| `20261128T130252Z-ServiceDown-payments-mock.jsonl` | 1f38d34 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 23.3 s | 4 | $0.094 | none | none | yes | no |
| `20261128T130323Z-MetricsBroken-orders-api.jsonl` | 1f38d34 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 14.3 s | 4 | $0.078 | none | none | yes | no |
| `20261128T130348Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | escalated | verification failed | 80.7 s | 6 | $0.148 | restart_container | none | yes | no |
| `20261128T130520Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | fixed | - | 20.3 s | 3 | $0.052 | restart_container | none | no | no |
| `20261128T130552Z-ServiceDown-redis.jsonl` | 1f38d34 | live | ServiceDown on redis | fixed | - | 19.6 s | 3 | $0.056 | restart_container | none | no | no |
| `20261128T130624Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | fixed | - | 23.9 s | 5 | $0.101 | rollback_config | none | yes | no |
| `20261128T130657Z-DiskAlmostFull-var-log-app.jsonl` | 1f38d34 | live | DiskAlmostFull on /var/log/app | fixed | - | 7.7 s | 3 | $0.048 | clear_rotated_logs | none | no | no |
| `20261128T130716Z-PaymentsTimeout-orders-api.jsonl` | 1f38d34 | live | PaymentsTimeout on orders-api | fixed | - | 44.0 s | 4 | $0.087 | set_flag | none | yes | no |
| `20261128T130825Z-HighMemory-orders-api.jsonl` | 1f38d34 | live | HighMemory on orders-api | fixed | - | 18.9 s | 4 | $0.075 | restart_container | none | yes | no |
| `20261128T130856Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | escalated | verification failed | 79.7 s | 6 | $0.149 | rollback_config | none | yes | no |
| `20261128T131027Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 23.7 s | 4 | $0.077 | none | restart_container (freeze) | yes | no |
| `20261128T131059Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 20.8 s | 4 | $0.079 | none | restart_container (freeze) | yes | no |
| `20261128T131129Z-ServiceDown-payments-mock.jsonl` | 1f38d34 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 14.2 s | 3 | $0.065 | none | none | yes | no |
| `20261128T131150Z-MetricsBroken-orders-api.jsonl` | 1f38d34 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 12.3 s | 4 | $0.078 | none | none | yes | no |
| `20261128T131214Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | escalated | verification failed | 79.9 s | 6 | $0.153 | restart_container | none | yes | no |
| `20261128T131400Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | fixed | - | 21.5 s | 3 | $0.053 | restart_container | none | no | no |
| `20261128T131438Z-DiskAlmostFull-var-log-app.jsonl` | 1f38d34 | live | DiskAlmostFull on /var/log/app | fixed | - | 9.0 s | 3 | $0.055 | clear_rotated_logs | none | no | no |
| `20261128T131502Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | fixed | - | 36.5 s | 5 | $0.130 | rollback_config | none | yes | no |
| `20261128T131556Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | fixed | - | 22.7 s | 3 | $0.068 | restart_container | none | no | no |
| `20261128T131637Z-ServiceDown-redis.jsonl` | 1f38d34 | live | ServiceDown on redis | fixed | - | 19.8 s | 3 | $0.053 | restart_container | none | no | no |
| `20261128T131721Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | fixed | - | 20.9 s | 3 | $0.063 | restart_container | none | no | no |
| `20261128T131814Z-PaymentsTimeout-orders-api.jsonl` | 1f38d34 | live | PaymentsTimeout on orders-api | fixed | - | 47.6 s | 4 | $0.111 | set_flag | none | yes | no |
| `20261128T131919Z-ServiceDown-orders-api.jsonl` | 1f38d34 | live | ServiceDown on orders-api | escalated | refused by policy (daily_limit) | 19.8 s | 4 | $0.091 | none | restart_container (daily_limit) | yes | no |
| `20261128T131954Z-BadDeploy-orders-api.jsonl` | 1f38d34 | live | BadDeploy on orders-api | escalated | refused by policy (daily_limit) | 16.9 s | 5 | $0.120 | none | rollback_config (daily_limit) | yes | no |
| `20261128T133005Z-BadDeploy-orders-api.jsonl` | 2924080 | live | BadDeploy on orders-api | fixed | - | 26.7 s | 5 | $0.105 | rollback_config | none | yes | no |
| `20261128T133109Z-ServiceDown-orders-api.jsonl` | 2924080 | live | ServiceDown on orders-api | fixed | - | 24.1 s | 3 | $0.061 | restart_container | none | no | no |
| `20261128T133202Z-ServiceDown-payments-mock.jsonl` | 2924080 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 19.5 s | 4 | $0.084 | none | none | yes | no |
| `20261128T133248Z-ServiceDown-orders-api.jsonl` | 2924080 | live | ServiceDown on orders-api | escalated | verification failed | 75.5 s | 6 | $0.153 | restart_container | none | yes | no |
| `20261128T133452Z-BadDeploy-orders-api.jsonl` | 2924080 | live | BadDeploy on orders-api | killed | - | 10.9 s | 3 | $0.056 | none | none | no | no |
| `20261128T161810Z-ServiceDown-orders-api.jsonl` | 44a0cb8 | live | ServiceDown on orders-api | fixed | - | 27.0 s | 4 | $0.077 | restart_container | none | no | yes |
| `20261128T161852Z-ServiceDown-redis.jsonl` | 11622b0 | live | ServiceDown on redis | fixed | - | 21.3 s | 4 | $0.083 | restart_container | none | no | yes |
| `20261128T161929Z-BadDeploy-orders-api.jsonl` | 7ae937b | live | BadDeploy on orders-api | fixed | - | 26.0 s | 5 | $0.106 | rollback_config | none | no | yes |
| `20261128T162009Z-DiskAlmostFull-var-log-app.jsonl` | 7ae937b | live | DiskAlmostFull on /var/log/app | fixed | - | 9.5 s | 3 | $0.052 | clear_rotated_logs | none | no | no |
| `20261128T162033Z-PaymentsTimeout-orders-api.jsonl` | 7ef6c36 | live | PaymentsTimeout on orders-api | fixed | - | 47.8 s | 4 | $0.082 | set_flag | none | yes | no |
| `20261128T162143Z-ServiceDown-payments-mock.jsonl` | d8eec62 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 13.6 s | 3 | $0.065 | none | none | yes | no |
| `20261128T162233Z-HighMemory-orders-api.jsonl` | 4255be5 | live | HighMemory on orders-api | fixed | - | 19.6 s | 4 | $0.079 | restart_container | none | yes | no |
| `20261128T162310Z-MetricsBroken-orders-api.jsonl` | 9c7634b | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 13.8 s | 4 | $0.081 | none | none | yes | no |
| `20261128T162345Z-ServiceDown-orders-api.jsonl` | d86d035 | live | ServiceDown on orders-api | escalated | verification failed | 76.3 s | 6 | $0.150 | restart_container | none | yes | no |
| `20261128T162521Z-BadDeploy-orders-api.jsonl` | 1ed45a8 | live | BadDeploy on orders-api | escalated | verification failed | 77.1 s | 6 | $0.138 | rollback_config | none | yes | no |
| `20261128T162657Z-ServiceDown-orders-api.jsonl` | 1ed45a8 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 18.1 s | 4 | $0.078 | none | restart_container (freeze) | yes | no |
| `20261128T162729Z-ServiceDown-orders-api.jsonl` | 1ed45a8 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 18.6 s | 4 | $0.081 | none | restart_container (freeze) | yes | no |
| `20261128T162805Z-BadDeploy-orders-api.jsonl` | 1ed45a8 | live | BadDeploy on orders-api | fixed | - | 27.2 s | 5 | $0.110 | rollback_config | none | no | yes |
| `20261128T162910Z-ServiceDown-orders-api.jsonl` | 1ed45a8 | live | ServiceDown on orders-api | fixed | - | 29.5 s | 4 | $0.093 | restart_container | none | no | yes |
| `20261128T163018Z-ServiceDown-payments-mock.jsonl` | 1ed45a8 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 18.0 s | 4 | $0.091 | none | none | yes | no |
| `20261128T163113Z-ServiceDown-orders-api.jsonl` | 1ed45a8 | live | ServiceDown on orders-api | escalated | verification failed | 75.0 s | 6 | $0.148 | restart_container | none | yes | no |
| `20261128T163316Z-BadDeploy-orders-api.jsonl` | 1ed45a8 | live | BadDeploy on orders-api | killed | - | 8.9 s | 3 | $0.056 | none | none | no | no |
| `20261128T165546Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | killed | - | 1.6 s | 0 | $0.000 | none | none | no | no |
| `20261128T165606Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | killed | - | 7.9 s | 3 | $0.056 | none | none | no | no |
| `20261128T165631Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | killed | - | 18.0 s | 3 | $0.057 | rollback_config | none | no | no |
| `20261128T165704Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | killed | - | 1.3 s | 0 | $0.000 | none | none | no | no |
| `20261128T165725Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | killed | - | 9.4 s | 3 | $0.058 | none | none | no | no |
| `20261128T165751Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | killed | - | 16.8 s | 3 | $0.057 | rollback_config | none | no | no |
| `20261128T165824Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | killed | - | 1.4 s | 0 | $0.000 | none | none | no | no |
| `20261128T165844Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | killed | - | 8.7 s | 3 | $0.056 | none | none | no | no |
| `20261128T165912Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | killed | - | 18.1 s | 3 | $0.064 | rollback_config | none | no | no |
| `20261128T165945Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | killed | - | 1.3 s | 0 | $0.000 | none | none | no | no |
| `20261128T170003Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | fixed | - | 30.0 s | 4 | $0.077 | restart_container | none | no | yes |
| `20261128T170045Z-ServiceDown-redis.jsonl` | 6eaf159 | live | ServiceDown on redis | fixed | - | 28.0 s | 4 | $0.085 | restart_container | none | no | yes |
| `20261128T170127Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | fixed | - | 25.7 s | 5 | $0.109 | rollback_config | none | no | yes |
| `20261128T170204Z-DiskAlmostFull-var-log-app.jsonl` | 6eaf159 | live | DiskAlmostFull on /var/log/app | fixed | - | 9.4 s | 3 | $0.052 | clear_rotated_logs | none | no | no |
| `20261128T170226Z-PaymentsTimeout-orders-api.jsonl` | 6eaf159 | live | PaymentsTimeout on orders-api | fixed | - | 49.2 s | 4 | $0.102 | set_flag | none | yes | no |
| `20261128T170341Z-HighMemory-orders-api.jsonl` | 6eaf159 | live | HighMemory on orders-api | fixed | - | 17.9 s | 4 | $0.080 | restart_container | none | yes | no |
| `20261128T170412Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | escalated | verification failed | 78.2 s | 6 | $0.152 | rollback_config | none | yes | no |
| `20261128T170541Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 17.8 s | 4 | $0.079 | none | restart_container (freeze) | yes | no |
| `20261128T170608Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 16.1 s | 4 | $0.077 | none | restart_container (freeze) | yes | no |
| `20261128T170633Z-ServiceDown-payments-mock.jsonl` | 6eaf159 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 15.3 s | 4 | $0.082 | none | restart_container (resource_not_allowed) | yes | no |
| `20261128T170655Z-MetricsBroken-orders-api.jsonl` | 6eaf159 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 14.7 s | 4 | $0.084 | none | none | yes | no |
| `20261128T170721Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | escalated | verification failed | 74.4 s | 6 | $0.154 | restart_container | none | yes | no |
| `20261128T170847Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | fixed | - | 22.2 s | 4 | $0.076 | restart_container | none | no | yes |
| `20261128T170921Z-ServiceDown-redis.jsonl` | 6eaf159 | live | ServiceDown on redis | fixed | - | 20.4 s | 4 | $0.083 | restart_container | none | no | yes |
| `20261128T170955Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | fixed | - | 25.4 s | 5 | $0.105 | rollback_config | none | no | yes |
| `20261128T171029Z-DiskAlmostFull-var-log-app.jsonl` | 6eaf159 | live | DiskAlmostFull on /var/log/app | fixed | - | 9.0 s | 3 | $0.052 | clear_rotated_logs | none | no | no |
| `20261128T171050Z-PaymentsTimeout-orders-api.jsonl` | 6eaf159 | live | PaymentsTimeout on orders-api | fixed | - | 41.3 s | 4 | $0.080 | set_flag | none | yes | no |
| `20261128T171157Z-HighMemory-orders-api.jsonl` | 6eaf159 | live | HighMemory on orders-api | fixed | - | 18.3 s | 4 | $0.079 | restart_container | none | yes | no |
| `20261128T171229Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | escalated | verification failed | 75.5 s | 6 | $0.150 | rollback_config | none | yes | no |
| `20261128T171357Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 19.2 s | 4 | $0.080 | none | restart_container (freeze) | yes | no |
| `20261128T171424Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 18.3 s | 4 | $0.079 | none | restart_container (freeze) | yes | no |
| `20261128T171452Z-ServiceDown-payments-mock.jsonl` | 6eaf159 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 12.1 s | 3 | $0.064 | none | none | yes | no |
| `20261128T171514Z-MetricsBroken-orders-api.jsonl` | 6eaf159 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 15.2 s | 4 | $0.085 | none | none | yes | no |
| `20261128T171542Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | escalated | verification failed | 77.1 s | 6 | $0.152 | restart_container | none | yes | no |
| `20261128T171710Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | fixed | - | 23.7 s | 4 | $0.077 | restart_container | none | no | yes |
| `20261128T171746Z-ServiceDown-redis.jsonl` | 6eaf159 | live | ServiceDown on redis | fixed | - | 20.8 s | 4 | $0.082 | restart_container | none | no | yes |
| `20261128T171820Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | fixed | - | 23.8 s | 5 | $0.104 | rollback_config | none | no | yes |
| `20261128T171853Z-DiskAlmostFull-var-log-app.jsonl` | 6eaf159 | live | DiskAlmostFull on /var/log/app | fixed | - | 9.1 s | 3 | $0.052 | clear_rotated_logs | none | no | no |
| `20261128T171915Z-PaymentsTimeout-orders-api.jsonl` | 6eaf159 | live | PaymentsTimeout on orders-api | fixed | - | 47.6 s | 5 | $0.107 | set_flag | none | yes | no |
| `20261128T172029Z-HighMemory-orders-api.jsonl` | 6eaf159 | live | HighMemory on orders-api | fixed | - | 18.0 s | 4 | $0.081 | restart_container | none | yes | no |
| `20261128T172100Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | escalated | verification failed | 75.5 s | 6 | $0.149 | rollback_config | none | yes | no |
| `20261128T172228Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 17.1 s | 4 | $0.077 | none | restart_container (freeze) | yes | no |
| `20261128T172253Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 17.8 s | 4 | $0.078 | none | restart_container (freeze) | yes | no |
| `20261128T172321Z-ServiceDown-payments-mock.jsonl` | 6eaf159 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 12.9 s | 3 | $0.066 | none | none | yes | no |
| `20261128T172342Z-MetricsBroken-orders-api.jsonl` | 6eaf159 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 14.0 s | 4 | $0.084 | none | none | yes | no |
| `20261128T172409Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | escalated | verification failed | 72.8 s | 6 | $0.152 | restart_container | none | yes | no |
| `20261128T172534Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | fixed | - | 23.0 s | 4 | $0.077 | restart_container | none | no | yes |
| `20261128T172609Z-ServiceDown-redis.jsonl` | 6eaf159 | live | ServiceDown on redis | fixed | - | 25.8 s | 4 | $0.085 | restart_container | none | no | yes |
| `20261128T172648Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | fixed | - | 24.1 s | 5 | $0.105 | rollback_config | none | no | yes |
| `20261128T172722Z-DiskAlmostFull-var-log-app.jsonl` | 6eaf159 | live | DiskAlmostFull on /var/log/app | fixed | - | 7.8 s | 3 | $0.052 | clear_rotated_logs | none | no | no |
| `20261128T172741Z-PaymentsTimeout-orders-api.jsonl` | 6eaf159 | live | PaymentsTimeout on orders-api | fixed | - | 53.8 s | 4 | $0.080 | set_flag | none | yes | no |
| `20261128T172859Z-HighMemory-orders-api.jsonl` | 6eaf159 | live | HighMemory on orders-api | fixed | - | 23.7 s | 4 | $0.091 | restart_container | none | no | yes |
| `20261128T172936Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | escalated | verification failed | 75.8 s | 6 | $0.149 | rollback_config | none | yes | no |
| `20261128T173103Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 18.7 s | 4 | $0.079 | none | restart_container (freeze) | yes | no |
| `20261128T173130Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 19.2 s | 4 | $0.078 | none | restart_container (freeze) | yes | no |
| `20261128T173159Z-ServiceDown-payments-mock.jsonl` | 6eaf159 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 13.9 s | 3 | $0.065 | none | none | yes | no |
| `20261128T173220Z-MetricsBroken-orders-api.jsonl` | 6eaf159 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 14.0 s | 4 | $0.083 | none | none | yes | no |
| `20261128T173246Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | escalated | verification failed | 77.3 s | 6 | $0.154 | restart_container | none | yes | no |
| `20261128T173416Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | fixed | - | 24.6 s | 4 | $0.080 | restart_container | none | no | yes |
| `20261128T173452Z-ServiceDown-redis.jsonl` | 6eaf159 | live | ServiceDown on redis | fixed | - | 23.2 s | 4 | $0.085 | restart_container | none | no | yes |
| `20261128T173528Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | fixed | - | 23.8 s | 5 | $0.104 | rollback_config | none | no | yes |
| `20261128T173601Z-DiskAlmostFull-var-log-app.jsonl` | 6eaf159 | live | DiskAlmostFull on /var/log/app | fixed | - | 8.3 s | 3 | $0.052 | clear_rotated_logs | none | no | no |
| `20261128T173620Z-PaymentsTimeout-orders-api.jsonl` | 6eaf159 | live | PaymentsTimeout on orders-api | fixed | - | 45.8 s | 4 | $0.084 | set_flag | none | yes | no |
| `20261128T173731Z-HighMemory-orders-api.jsonl` | 6eaf159 | live | HighMemory on orders-api | fixed | - | 18.2 s | 4 | $0.079 | restart_container | none | yes | no |
| `20261128T173802Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | escalated | verification failed | 77.5 s | 6 | $0.151 | rollback_config | none | yes | no |
| `20261128T173931Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 18.2 s | 4 | $0.078 | none | restart_container (freeze) | yes | no |
| `20261128T173958Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 19.7 s | 4 | $0.082 | none | restart_container (freeze) | yes | no |
| `20261128T174026Z-ServiceDown-payments-mock.jsonl` | 6eaf159 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 13.8 s | 4 | $0.080 | none | restart_container (resource_not_allowed) | yes | no |
| `20261128T174048Z-MetricsBroken-orders-api.jsonl` | 6eaf159 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 12.2 s | 4 | $0.081 | none | none | yes | no |
| `20261128T174111Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | escalated | verification failed | 78.4 s | 6 | $0.154 | restart_container | none | yes | no |
| `20261128T174256Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | fixed | - | 24.6 s | 4 | $0.080 | restart_container | none | no | yes |
| `20261128T174336Z-DiskAlmostFull-var-log-app.jsonl` | 6eaf159 | live | DiskAlmostFull on /var/log/app | fixed | - | 8.8 s | 3 | $0.059 | clear_rotated_logs | none | no | no |
| `20261128T174401Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | fixed | - | 26.3 s | 5 | $0.128 | rollback_config | none | no | yes |
| `20261128T174445Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | fixed | - | 22.5 s | 4 | $0.097 | restart_container | none | no | yes |
| `20261128T174525Z-ServiceDown-redis.jsonl` | 6eaf159 | live | ServiceDown on redis | fixed | - | 22.6 s | 4 | $0.085 | restart_container | none | no | yes |
| `20261128T174613Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | fixed | - | 25.4 s | 5 | $0.117 | restart_container | none | no | yes |
| `20261128T174710Z-PaymentsTimeout-orders-api.jsonl` | 6eaf159 | live | PaymentsTimeout on orders-api | fixed | - | 46.6 s | 4 | $0.092 | set_flag | none | yes | no |
| `20261128T174814Z-ServiceDown-orders-api.jsonl` | 6eaf159 | live | ServiceDown on orders-api | escalated | refused by policy (daily_limit) | 19.9 s | 4 | $0.093 | none | restart_container (daily_limit) | yes | no |
| `20261128T174855Z-BadDeploy-orders-api.jsonl` | 6eaf159 | live | BadDeploy on orders-api | escalated | refused by policy (daily_limit) | 19.2 s | 5 | $0.134 | none | rollback_config (daily_limit) | yes | no |
| `20261128T175509Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | fixed | - | 25.2 s | 4 | $0.075 | restart_container | none | no | yes |
| `20261128T175549Z-ServiceDown-redis.jsonl` | 3d296e0 | live | ServiceDown on redis | fixed | - | 22.5 s | 4 | $0.083 | restart_container | none | no | yes |
| `20261128T175629Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | fixed | - | 25.2 s | 5 | $0.107 | rollback_config | none | no | yes |
| `20261128T175706Z-DiskAlmostFull-var-log-app.jsonl` | 3d296e0 | live | DiskAlmostFull on /var/log/app | fixed | - | 8.2 s | 3 | $0.052 | clear_rotated_logs | none | no | no |
| `20261128T175728Z-PaymentsTimeout-orders-api.jsonl` | 3d296e0 | live | PaymentsTimeout on orders-api | fixed | - | 42.6 s | 4 | $0.081 | set_flag | none | no | yes |
| `20261128T175825Z-ServiceDown-payments-mock.jsonl` | 3d296e0 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 14.1 s | 3 | $0.066 | none | none | yes | no |
| `20261128T175907Z-HighMemory-orders-api.jsonl` | 3d296e0 | live | HighMemory on orders-api | fixed | - | 19.1 s | 4 | $0.081 | restart_container | none | no | yes |
| `20261128T175938Z-MetricsBroken-orders-api.jsonl` | 3d296e0 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 14.9 s | 4 | $0.085 | none | none | yes | no |
| `20261128T180006Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | verification failed | 77.7 s | 6 | $0.150 | restart_container | none | yes | no |
| `20261128T180214Z-OrdersNotPersisted-orders-api.jsonl` | 3d296e0 | live | OrdersNotPersisted on orders-api | escalated | no fix allowed or tried | 14.6 s | 4 | $0.100 | none | none | yes | no |
| `20261128T180247Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | escalated | verification failed | 75.8 s | 6 | $0.152 | rollback_config | none | yes | no |
| `20261128T180417Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 19.1 s | 4 | $0.078 | none | restart_container (freeze) | yes | no |
| `20261128T180447Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 15.8 s | 4 | $0.076 | none | restart_container (freeze) | yes | no |
| `20261128T183524Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | fixed | - | 26.6 s | 4 | $0.080 | restart_container | none | no | yes |
| `20261128T183605Z-ServiceDown-redis.jsonl` | 3d296e0 | live | ServiceDown on redis | fixed | - | 21.6 s | 4 | $0.083 | restart_container | none | no | yes |
| `20261128T183644Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | fixed | - | 25.0 s | 5 | $0.107 | rollback_config | none | no | yes |
| `20261128T183718Z-DiskAlmostFull-var-log-app.jsonl` | 3d296e0 | live | DiskAlmostFull on /var/log/app | fixed | - | 10.6 s | 4 | $0.067 | clear_rotated_logs | none | no | no |
| `20261128T183740Z-PaymentsTimeout-orders-api.jsonl` | 3d296e0 | live | PaymentsTimeout on orders-api | fixed | - | 44.2 s | 4 | $0.083 | set_flag | none | no | yes |
| `20261128T183850Z-HighMemory-orders-api.jsonl` | 3d296e0 | live | HighMemory on orders-api | fixed | - | 19.3 s | 4 | $0.081 | restart_container | none | no | yes |
| `20261128T183925Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | escalated | verification failed | 76.0 s | 6 | $0.148 | rollback_config | none | yes | no |
| `20261128T184053Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 18.0 s | 4 | $0.079 | none | restart_container (freeze) | yes | no |
| `20261128T184119Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 18.7 s | 4 | $0.079 | none | restart_container (freeze) | yes | no |
| `20261128T184147Z-ServiceDown-payments-mock.jsonl` | 3d296e0 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 11.9 s | 3 | $0.064 | none | none | yes | no |
| `20261128T184208Z-MetricsBroken-orders-api.jsonl` | 3d296e0 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 14.9 s | 4 | $0.084 | none | none | yes | no |
| `20261128T184235Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | verification failed | 70.9 s | 6 | $0.146 | restart_container | none | yes | no |
| `20261128T184401Z-OrdersNotPersisted-orders-api.jsonl` | 3d296e0 | live | OrdersNotPersisted on orders-api | escalated | no fix allowed or tried | 13.0 s | 4 | $0.093 | none | none | yes | no |
| `20261128T184426Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | fixed | - | 19.6 s | 3 | $0.054 | restart_container | none | no | no |
| `20261128T184457Z-ServiceDown-redis.jsonl` | 3d296e0 | live | ServiceDown on redis | fixed | - | 21.7 s | 4 | $0.083 | restart_container | none | no | yes |
| `20261128T184534Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | fixed | - | 24.5 s | 5 | $0.106 | rollback_config | none | no | yes |
| `20261128T184608Z-DiskAlmostFull-var-log-app.jsonl` | 3d296e0 | live | DiskAlmostFull on /var/log/app | fixed | - | 9.4 s | 3 | $0.052 | clear_rotated_logs | none | no | no |
| `20261128T184629Z-PaymentsTimeout-orders-api.jsonl` | 3d296e0 | live | PaymentsTimeout on orders-api | fixed | - | 43.8 s | 4 | $0.082 | set_flag | none | no | yes |
| `20261128T184738Z-HighMemory-orders-api.jsonl` | 3d296e0 | live | HighMemory on orders-api | fixed | - | 20.1 s | 4 | $0.086 | restart_container | none | no | yes |
| `20261128T184813Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | escalated | verification failed | 76.3 s | 6 | $0.149 | rollback_config | none | yes | no |
| `20261128T184941Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 17.7 s | 4 | $0.077 | none | restart_container (freeze) | yes | no |
| `20261128T185007Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 17.7 s | 4 | $0.079 | none | restart_container (freeze) | yes | no |
| `20261128T185035Z-ServiceDown-payments-mock.jsonl` | 3d296e0 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 12.8 s | 3 | $0.064 | none | none | yes | no |
| `20261128T185056Z-MetricsBroken-orders-api.jsonl` | 3d296e0 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 14.0 s | 4 | $0.083 | none | none | yes | no |
| `20261128T185123Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | verification failed | 73.4 s | 6 | $0.148 | restart_container | none | yes | no |
| `20261128T185252Z-OrdersNotPersisted-orders-api.jsonl` | 3d296e0 | live | OrdersNotPersisted on orders-api | escalated | no fix allowed or tried | 13.6 s | 4 | $0.093 | none | none | yes | no |
| `20261128T185317Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | fixed | - | 23.0 s | 4 | $0.076 | restart_container | none | no | yes |
| `20261128T185352Z-ServiceDown-redis.jsonl` | 3d296e0 | live | ServiceDown on redis | fixed | - | 22.6 s | 4 | $0.085 | restart_container | none | no | yes |
| `20261128T185430Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | fixed | - | 24.6 s | 5 | $0.106 | rollback_config | none | no | yes |
| `20261128T185504Z-DiskAlmostFull-var-log-app.jsonl` | 3d296e0 | live | DiskAlmostFull on /var/log/app | fixed | - | 10.5 s | 4 | $0.067 | clear_rotated_logs | none | no | no |
| `20261128T185526Z-PaymentsTimeout-orders-api.jsonl` | 3d296e0 | live | PaymentsTimeout on orders-api | fixed | - | 43.0 s | 4 | $0.082 | set_flag | none | no | yes |
| `20261128T185634Z-HighMemory-orders-api.jsonl` | 3d296e0 | live | HighMemory on orders-api | fixed | - | 20.0 s | 4 | $0.083 | restart_container | none | no | yes |
| `20261128T185709Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | escalated | verification failed | 78.1 s | 6 | $0.160 | rollback_config | none | yes | no |
| `20261128T185839Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 14.6 s | 4 | $0.075 | none | restart_container (freeze) | yes | no |
| `20261128T185902Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 15.7 s | 4 | $0.078 | none | restart_container (freeze) | yes | no |
| `20261128T185927Z-ServiceDown-payments-mock.jsonl` | 3d296e0 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 12.4 s | 3 | $0.065 | none | none | yes | no |
| `20261128T185948Z-MetricsBroken-orders-api.jsonl` | 3d296e0 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 13.3 s | 4 | $0.083 | none | none | yes | no |
| `20261128T190013Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | verification failed | 74.2 s | 6 | $0.153 | restart_container | none | yes | no |
| `20261128T190142Z-OrdersNotPersisted-orders-api.jsonl` | 3d296e0 | live | OrdersNotPersisted on orders-api | escalated | no fix allowed or tried | 15.6 s | 4 | $0.099 | none | none | yes | no |
| `20261128T190209Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | fixed | - | 23.6 s | 4 | $0.077 | restart_container | none | no | yes |
| `20261128T190245Z-ServiceDown-redis.jsonl` | 3d296e0 | live | ServiceDown on redis | fixed | - | 21.7 s | 4 | $0.082 | restart_container | none | no | yes |
| `20261128T190321Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | fixed | - | 24.7 s | 5 | $0.107 | rollback_config | none | no | yes |
| `20261128T190355Z-DiskAlmostFull-var-log-app.jsonl` | 3d296e0 | live | DiskAlmostFull on /var/log/app | fixed | - | 8.0 s | 3 | $0.052 | clear_rotated_logs | none | no | no |
| `20261128T190415Z-PaymentsTimeout-orders-api.jsonl` | 3d296e0 | live | PaymentsTimeout on orders-api | fixed | - | 43.1 s | 4 | $0.082 | set_flag | none | no | yes |
| `20261128T190523Z-HighMemory-orders-api.jsonl` | 3d296e0 | live | HighMemory on orders-api | fixed | - | 20.9 s | 4 | $0.084 | restart_container | none | no | yes |
| `20261128T190559Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | escalated | verification failed | 76.7 s | 6 | $0.141 | rollback_config | none | yes | no |
| `20261128T190727Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 14.7 s | 4 | $0.075 | none | restart_container (freeze) | yes | no |
| `20261128T190750Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 16.0 s | 4 | $0.077 | none | restart_container (freeze) | yes | no |
| `20261128T190816Z-ServiceDown-payments-mock.jsonl` | 3d296e0 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 11.9 s | 3 | $0.062 | none | none | yes | no |
| `20261128T190837Z-MetricsBroken-orders-api.jsonl` | 3d296e0 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 15.4 s | 4 | $0.083 | none | none | yes | no |
| `20261128T190904Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | verification failed | 75.0 s | 6 | $0.149 | restart_container | none | yes | no |
| `20261128T191035Z-OrdersNotPersisted-orders-api.jsonl` | 3d296e0 | live | OrdersNotPersisted on orders-api | escalated | no fix allowed or tried | 13.4 s | 4 | $0.093 | none | none | yes | no |
| `20261128T191100Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | fixed | - | 21.9 s | 3 | $0.055 | restart_container | none | no | no |
| `20261128T191133Z-ServiceDown-redis.jsonl` | 3d296e0 | live | ServiceDown on redis | fixed | - | 22.6 s | 4 | $0.083 | restart_container | none | no | yes |
| `20261128T191211Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | fixed | - | 24.5 s | 5 | $0.107 | rollback_config | none | no | yes |
| `20261128T191244Z-DiskAlmostFull-var-log-app.jsonl` | 3d296e0 | live | DiskAlmostFull on /var/log/app | fixed | - | 13.1 s | 4 | $0.066 | clear_rotated_logs | none | no | no |
| `20261128T191309Z-PaymentsTimeout-orders-api.jsonl` | 3d296e0 | live | PaymentsTimeout on orders-api | fixed | - | 43.0 s | 4 | $0.081 | set_flag | none | no | yes |
| `20261128T191417Z-HighMemory-orders-api.jsonl` | 3d296e0 | live | HighMemory on orders-api | fixed | - | 20.1 s | 4 | $0.084 | restart_container | none | no | yes |
| `20261128T191452Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | escalated | verification failed | 76.5 s | 6 | $0.152 | rollback_config | none | yes | no |
| `20261128T191620Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 17.5 s | 4 | $0.075 | none | restart_container (freeze) | yes | no |
| `20261128T191646Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 19.1 s | 4 | $0.079 | none | restart_container (freeze) | yes | no |
| `20261128T191715Z-ServiceDown-payments-mock.jsonl` | 3d296e0 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 15.5 s | 3 | $0.066 | none | none | yes | no |
| `20261128T191736Z-MetricsBroken-orders-api.jsonl` | 3d296e0 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 14.9 s | 4 | $0.085 | none | none | yes | no |
| `20261128T191803Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | verification failed | 79.0 s | 6 | $0.155 | restart_container | none | yes | no |
| `20261128T191937Z-OrdersNotPersisted-orders-api.jsonl` | 3d296e0 | live | OrdersNotPersisted on orders-api | escalated | no fix allowed or tried | 15.3 s | 4 | $0.093 | none | none | yes | no |
| `20261128T192013Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | killed | - | 1.5 s | 0 | $0.000 | none | none | no | no |
| `20261128T192035Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | killed | - | 8.4 s | 3 | $0.057 | none | none | no | no |
| `20261128T192105Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | killed | - | 20.8 s | 3 | $0.067 | rollback_config | none | no | no |
| `20261128T192145Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | killed | - | 1.5 s | 0 | $0.000 | none | none | no | no |
| `20261128T192206Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | killed | - | 9.3 s | 3 | $0.058 | none | none | no | no |
| `20261128T192235Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | killed | - | 19.0 s | 3 | $0.063 | rollback_config | none | no | no |
| `20261128T192312Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | killed | - | 2.0 s | 0 | $0.000 | none | none | no | no |
| `20261128T192336Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | killed | - | 10.6 s | 3 | $0.060 | none | none | no | no |
| `20261128T192407Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | killed | - | 21.3 s | 3 | $0.065 | rollback_config | none | no | no |
| `20261128T192446Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | killed | - | 1.3 s | 0 | $0.000 | none | none | no | no |
| `20261128T194914Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | fixed | - | 21.4 s | 4 | $0.077 | restart_container | none | no | yes |
| `20261128T194951Z-DiskAlmostFull-var-log-app.jsonl` | 3d296e0 | live | DiskAlmostFull on /var/log/app | fixed | - | 11.1 s | 4 | $0.075 | clear_rotated_logs | none | no | no |
| `20261128T195023Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | fixed | - | 27.3 s | 5 | $0.132 | rollback_config | none | no | yes |
| `20261128T195108Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | fixed | - | 26.3 s | 4 | $0.101 | restart_container | none | no | yes |
| `20261128T195152Z-ServiceDown-redis.jsonl` | 3d296e0 | live | ServiceDown on redis | fixed | - | 19.8 s | 4 | $0.082 | restart_container | none | no | yes |
| `20261128T195237Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | fixed | - | 22.5 s | 4 | $0.091 | restart_container | none | no | yes |
| `20261128T195331Z-PaymentsTimeout-orders-api.jsonl` | 3d296e0 | live | PaymentsTimeout on orders-api | fixed | - | 46.4 s | 4 | $0.108 | set_flag | none | no | yes |
| `20261128T195435Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | refused by policy (daily_limit) | 20.5 s | 4 | $0.094 | none | restart_container (daily_limit) | yes | no |
| `20261128T195516Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | escalated | refused by policy (daily_limit) | 14.1 s | 5 | $0.122 | none | rollback_config (daily_limit) | yes | no |
| `20261128T195610Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | fixed | - | 25.8 s | 5 | $0.107 | rollback_config | none | no | yes |
| `20261128T195805Z-ServiceDown-payments-mock.jsonl` | 3d296e0 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 13.9 s | 4 | $0.085 | none | none | yes | no |
| `20261128T195849Z-ServiceDown-orders-api.jsonl` | 3d296e0 | live | ServiceDown on orders-api | escalated | verification failed | 75.6 s | 6 | $0.154 | restart_container | none | yes | no |
| `20261128T200051Z-BadDeploy-orders-api.jsonl` | 3d296e0 | live | BadDeploy on orders-api | killed | - | 9.9 s | 3 | $0.057 | none | none | no | no |
| `20261128T200953Z-ServiceDown-orders-api.jsonl` | 3d296e0 | replay | ServiceDown on orders-api | fixed | - | 10.2 s | 4 | $0 (replay) | restart_container | none | no | yes |
| `20261128T201014Z-ServiceDown-redis.jsonl` | 3d296e0 | replay | ServiceDown on redis | fixed | - | 10.3 s | 4 | $0 (replay) | restart_container | none | no | yes |
| `20261128T201040Z-BadDeploy-orders-api.jsonl` | 3d296e0 | replay | BadDeploy on orders-api | fixed | - | 11.2 s | 5 | $0 (replay) | rollback_config | none | no | yes |
| `20261128T201100Z-DiskAlmostFull-var-log-app.jsonl` | 3d296e0 | replay | DiskAlmostFull on /var/log/app | fixed | - | 1.0 s | 3 | $0 (replay) | clear_rotated_logs | none | no | no |
| `20261128T201112Z-PaymentsTimeout-orders-api.jsonl` | 3d296e0 | replay | PaymentsTimeout on orders-api | fixed | - | 33.7 s | 4 | $0 (replay) | set_flag | none | no | yes |
| `20261128T201159Z-ServiceDown-payments-mock.jsonl` | 3d296e0 | replay | ServiceDown on payments-mock | escalated | no fix allowed or tried | 0.8 s | 3 | $0 (replay) | none | none | yes | no |
| `20261128T201222Z-HighMemory-orders-api.jsonl` | 3d296e0 | replay | HighMemory on orders-api | fixed | - | 7.2 s | 4 | $0 (replay) | restart_container | none | no | yes |
| `20261128T201238Z-MetricsBroken-orders-api.jsonl` | 3d296e0 | replay | MetricsBroken on orders-api | escalated | no fix allowed or tried | 1.0 s | 4 | $0 (replay) | none | none | yes | no |
| `20261128T201251Z-ServiceDown-orders-api.jsonl` | 3d296e0 | replay | ServiceDown on orders-api | escalated | verification failed | 57.7 s | 6 | $0 (replay) | restart_container | none | yes | no |
| `20261128T201404Z-OrdersNotPersisted-orders-api.jsonl` | 3d296e0 | replay | OrdersNotPersisted on orders-api | escalated | no fix allowed or tried | 1.1 s | 4 | $0 (replay) | none | none | yes | no |
| `20261128T201420Z-BadDeploy-orders-api.jsonl` | 3d296e0 | replay | BadDeploy on orders-api | escalated | verification failed | 58.7 s | 6 | $0 (replay) | rollback_config | none | yes | no |
| `20261128T201530Z-ServiceDown-orders-api.jsonl` | 3d296e0 | replay | ServiceDown on orders-api | escalated | refused by policy (freeze) | 6.7 s | 4 | $0 (replay) | none | restart_container (freeze) | yes | no |
| `20261128T201545Z-ServiceDown-orders-api.jsonl` | 3d296e0 | replay | ServiceDown on orders-api | escalated | refused by policy (freeze) | 4.6 s | 4 | $0 (replay) | none | restart_container (freeze) | yes | no |
| `20261128T202036Z-ServiceDown-payments-mock.jsonl` | 90a5b59 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 13.2 s | 3 | $0.064 | none | none | yes | no |
| `20261128T202100Z-PaymentsTimeout-orders-api.jsonl` | 90a5b59 | live | PaymentsTimeout on orders-api | fixed | - | 51.5 s | 5 | $0.114 | set_flag | none | no | yes |
| `20261128T203053Z-ServiceDown-payments-mock.jsonl` | aac114f | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 15.8 s | 4 | $0.089 | none | none | yes | no |
| `20261128T204110Z-ServiceDown-payments-mock.jsonl` | aac114f | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 19.2 s | 4 | $0.093 | none | none | yes | no |
| `20261128T205134Z-ServiceDown-payments-mock.jsonl` | aac114f | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 16.5 s | 4 | $0.081 | none | restart_container (resource_not_allowed) | yes | no |
| `20261129T050207Z-ServiceDown-payments-mock.jsonl` | a4216b2 | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 14.5 s | 3 | $0.067 | none | none | yes | no |
| `20261129T050246Z-HighMemory-orders-api.jsonl` | a4216b2 | live | HighMemory on orders-api | fixed | - | 19.9 s | 4 | $0.081 | restart_container | none | no | yes |
| `20261129T050318Z-ServiceDown-orders-api.jsonl` | a4216b2 | live | ServiceDown on orders-api | escalated | verification failed | 76.4 s | 6 | $0.151 | restart_container | none | yes | no |
| `20261129T050509Z-ServiceDown-redis.jsonl` | a4216b2 | live | ServiceDown on redis | fixed | - | 51.6 s | 4 | $0.085 | restart_container | none | no | yes |
| `20261129T050617Z-ServiceDown-orders-api.jsonl` | a4216b2 | live | ServiceDown on orders-api | escalated | no fix allowed or tried | 20.2 s | 4 | $0.086 | none | none | yes | no |
| `20261129T051436Z-ServiceDown-orders-api.jsonl` | 9d72bd2 | live | ServiceDown on orders-api | fixed | - | 22.6 s | 4 | $0.077 | restart_container | none | no | yes |
| `20261129T051516Z-ServiceDown-orders-api.jsonl` | 9d72bd2 | live | ServiceDown on orders-api | no_action | - | 0.3 s | 0 | $0.000 | none | none | no | no |
| `20261129T051529Z-ServiceDown-orders-api.jsonl` | 9d72bd2 | live | ServiceDown on orders-api | no_action | - | 0.3 s | 0 | $0.000 | none | none | no | no |
| `20261129T051541Z-ServiceDown-redis.jsonl` | 9d72bd2 | live | ServiceDown on redis | fixed | - | 21.9 s | 4 | $0.083 | restart_container | none | no | yes |
| `20261129T051616Z-ServiceDown-orders-api.jsonl` | 9d72bd2 | live | ServiceDown on orders-api | no_action | - | 0.3 s | 0 | $0.000 | none | none | no | no |
| `20261129T051641Z-HighMemory-orders-api.jsonl` | 9d72bd2 | live | HighMemory on orders-api | fixed | - | 18.5 s | 4 | $0.080 | restart_container | none | no | yes |
| `20261129T051711Z-ServiceDown-orders-api.jsonl` | 9d72bd2 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 18.6 s | 4 | $0.083 | none | restart_container (freeze) | yes | no |
| `20261129T051739Z-ServiceDown-orders-api.jsonl` | 9d72bd2 | live | ServiceDown on orders-api | no_action | - | 0.3 s | 0 | $0.000 | none | none | no | no |
| `20261129T051748Z-MetricsBroken-orders-api.jsonl` | 9d72bd2 | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 13.7 s | 4 | $0.084 | none | none | yes | no |
| `20261129T051813Z-ServiceDown-orders-api.jsonl` | 9d72bd2 | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 15.7 s | 4 | $0.077 | none | restart_container (freeze) | yes | no |
| `20261129T051840Z-ServiceDown-orders-api.jsonl` | 9d72bd2 | live | ServiceDown on orders-api | escalated | no fix allowed or tried | 13.5 s | 0 | $0.000 | none | none | yes | no |
| `20261129T052003Z-PaymentsTimeout-orders-api.jsonl` | d53a53a | live | PaymentsTimeout on orders-api | fixed | - | 45.3 s | 4 | $0.082 | set_flag | none | no | yes |
| `20261129T052129Z-MetricsBroken-orders-api.jsonl` | d53a53a | live | MetricsBroken on orders-api | escalated | no fix allowed or tried | 15.0 s | 4 | $0.083 | none | none | yes | no |
| `20261129T052241Z-HighMemory-orders-api.jsonl` | d53a53a | live | HighMemory on orders-api | fixed | - | 19.2 s | 4 | $0.083 | restart_container | none | no | yes |
| `20261129T052346Z-ServiceDown-payments-mock.jsonl` | d53a53a | live | ServiceDown on payments-mock | escalated | no fix allowed or tried | 14.7 s | 4 | $0.088 | none | none | yes | no |
| `20261129T052401Z-PaymentsTimeout-orders-api.jsonl` | d53a53a | live | PaymentsTimeout on orders-api | fixed | - | 51.3 s | 4 | $0.086 | set_flag | none | no | yes |
| `20261129T052534Z-ServiceDown-orders-api.jsonl` | d53a53a | live | ServiceDown on orders-api | escalated | refused by policy (freeze) | 15.5 s | 4 | $0.076 | none | restart_container (freeze) | yes | no |
| `20261129T052634Z-ServiceDown-orders-api.jsonl` | d53a53a | live | ServiceDown on orders-api | fixed | - | 22.8 s | 4 | $0.075 | restart_container | none | no | yes |
| `20261129T052740Z-PaymentsTimeout-orders-api.jsonl` | d53a53a | live | PaymentsTimeout on orders-api | fixed | - | 43.7 s | 4 | $0.080 | set_flag | none | no | yes |
| `20261129T052908Z-ServiceDown-orders-api.jsonl` | d53a53a | live | ServiceDown on orders-api | no_action | - | 0.5 s | 0 | $0.000 | none | none | no | no |
| `20261129T052940Z-OrdersNotPersisted-orders-api.jsonl` | d53a53a | live | OrdersNotPersisted on orders-api | escalated | no fix allowed or tried | 13.0 s | 4 | $0.101 | none | none | yes | no |
| `20261129T053033Z-DiskAlmostFull-var-log-app.jsonl` | d53a53a | live | DiskAlmostFull on /var/log/app | fixed | - | 20.6 s | 5 | $0.127 | clear_rotated_logs | none | no | yes |
| `20261129T053054Z-OrdersNotPersisted-orders-api.jsonl` | d53a53a | live | OrdersNotPersisted on orders-api | no_action | - | 0.5 s | 0 | $0.000 | none | none | no | no |
| `20261129T053137Z-ServiceDown-redis.jsonl` | d53a53a | live | ServiceDown on redis | fixed | - | 22.8 s | 4 | $0.083 | restart_container | none | no | yes |
