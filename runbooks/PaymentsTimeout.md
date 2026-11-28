# Runbook: PaymentsTimeout

Checkouts are failing because the payment provider is slow or timing out.

1. `query_metrics` checkout_error_rate and `read_logs` orders-api to confirm payment calls are timing out.
2. `set_flag` payments_degraded=on for orders-api. This is the circuit breaker: orders are queued
   instead of calling the provider, so customers stop seeing errors.
3. Watchkeeper verifies the flag is on and checkout errors drop.
4. Always page a human: payments are degraded until the provider recovers, and someone must turn the flag off.
