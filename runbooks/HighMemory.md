# Runbook: HighMemory

orders-api memory keeps climbing. That is usually a leak in the code, which no runbook action can fix.

1. `query_metrics` memory_rss_mb and `read_logs` orders-api to confirm.
2. `restart_container` orders-api once, as a stopgap to buy time.
3. Always page a human afterwards, even if the restart worked: the leak needs a code fix.
