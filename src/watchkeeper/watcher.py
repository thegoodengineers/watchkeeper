"""The watcher: turns container status, /health and /metrics into named alerts. This is Watchkeeper's trigger.

Alert names match the standing orders. The rules are deliberately simple and symptom-based; deciding what to do
about an alert is the agent's job, and whether it may do it is the policy engine's.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from watchkeeper import sandbox

ERROR_RATE_ALERT = 0.5
CHECKOUT_ERROR_ALERT = 0.3
DISK_ALERT_PCT = 90.0
MEMORY_ALERT_MB = 150.0


@dataclass(frozen=True)
class Alert:
    alert: str
    target: str
    summary: str

    def to_dict(self) -> dict:
        return asdict(self)


def evaluate() -> list[Alert]:
    states = sandbox.container_states()
    alerts: list[Alert] = []
    redis_up = states.get("redis") == "running"
    api_up = states.get("orders-api") == "running"
    if not redis_up:
        alerts.append(Alert("ServiceDown", "redis", f"redis container is {states.get('redis', 'missing')}"))
    if states.get("payments-mock") != "running":
        alerts.append(
            Alert("ServiceDown", "payments-mock", f"payments-mock container is {states.get('payments-mock', 'missing')}")
        )
    health_code, health = sandbox.http_json("/health")
    if not api_up or health_code == 0:
        if api_up and not redis_up:
            return alerts  # orders-api is running but stalls on its dependency: that is the redis alert, not a second one
        state = states.get("orders-api", "missing")
        alerts.append(Alert("ServiceDown", "orders-api", f"orders-api container is {state}, /health unreachable"))
        return alerts  # no metrics without the service
    code, m = sandbox.http_json("/metrics")
    m = m or {}
    erroring = health_code == 503 or m.get("http_5xx_rate", 0) > ERROR_RATE_ALERT
    if erroring and redis_up:
        deployed = (sandbox.CONFIG / "app.env").read_text() != (sandbox.CONFIG / "last_good.env").read_text()
        if deployed:
            alerts.append(
                Alert(
                    "BadDeploy",
                    "orders-api",
                    f"errors started after config {m.get('config_version', '?')} was deployed; "
                    f"5xx rate {m.get('http_5xx_rate')}, health {health_code}",
                )
            )
        else:
            alerts.append(Alert("HighErrorRate", "orders-api", f"5xx rate {m.get('http_5xx_rate')}, cause unknown"))
    if m.get("memory_rss_mb", 0) >= MEMORY_ALERT_MB:
        alerts.append(Alert("HighMemory", "orders-api", f"orders-api memory {m['memory_rss_mb']} MB and climbing"))
    if m.get("disk_used_pct", 0) >= DISK_ALERT_PCT:
        alerts.append(Alert("DiskAlmostFull", "/var/log/app", f"log volume {m['disk_used_pct']}% full"))
    if m.get("checkout_error_rate", 0) >= CHECKOUT_ERROR_ALERT and not m.get("payments_degraded"):
        alerts.append(
            Alert("PaymentsTimeout", "orders-api", f"checkout error rate {m['checkout_error_rate']} (payments)")
        )
    return alerts
