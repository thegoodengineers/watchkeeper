# Runbook: OrdersNotPersisted

The business patrol placed test orders through orders-api and read them back from redis: twice in a row the app
said the order was placed, but it was not stored. orders-api looks healthy (/health is 200), so customers may be
losing orders right now without any error on screen.

No standing order covers this: there is no safe automatic fix for "orders go somewhere unexpected".

1. `container_status` for orders-api and redis, and `query_metrics` for `up`. Confirm the service is running.
2. `read_logs` for orders-api (100 lines or more). Look at the most recent startup line: the config version, the
   redis host and the order key prefix it started with. Look for "probe order ... stored at redis key ..." lines:
   they show where orders are actually being written.
3. Do not restart, roll back or change anything: the recorded last-known-good config may be the same broken config,
   and a restart would not change where orders go.
4. Page a human now (this costs money every minute): say that orders are being lost while health checks pass, and
   give the config version, the key prefix or redis target the logs show, and what you suggest checking.
