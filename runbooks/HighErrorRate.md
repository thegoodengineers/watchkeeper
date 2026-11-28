# Runbook: HighErrorRate

orders-api is returning errors and there is no recent deploy and no stopped dependency to explain it.
There is no safe automatic fix for an unknown cause.

1. Investigate with read tools: container_status for every service, query_metrics, read_logs.
2. Page a human with what you found. Do not restart or change anything.
