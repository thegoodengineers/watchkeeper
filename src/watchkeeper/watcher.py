"""The watcher: turns container status, /health and /metrics into named alerts. This is Watchkeeper's trigger.

Alert names match the standing orders. The rules are deliberately simple and symptom-based; deciding what to do
about an alert is the agent's job, and whether it may do it is the policy engine's.
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass

from watchkeeper import sandbox

ERROR_RATE_ALERT = 0.5
CHECKOUT_ERROR_ALERT = 0.3
DISK_ALERT_PCT = 90.0
MEMORY_ALERT_MB = 150.0


# Sane ranges for every metric the watcher or the verifier uses. Anything else is broken data: never acted on.
METRIC_RANGES = {
    "http_5xx_rate": (0.0, 1.0),
    "checkout_error_rate": (0.0, 1.0),
    "disk_used_pct": (0.0, 100.0),
    "memory_rss_mb": (0.0, 65536.0),
    "latency_p95_ms": (0.0, 600000.0),
    "samples": (0.0, 1e9),
}


def clean_metrics(raw: dict | None) -> tuple[dict, list[str]]:
    """Keep only finite numbers inside their sane range. Returns (clean values, descriptions of the bad ones)."""
    clean, bad = {}, []
    for key, value in (raw or {}).items():
        if key not in METRIC_RANGES:
            clean[key] = value  # flags and labels (payments_degraded, config_version) pass through as they are
            continue
        lo, hi = METRIC_RANGES[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value or not lo <= value <= hi:
            bad.append(f"{key}={value!r}")
        else:
            clean[key] = value
    return clean, bad


@dataclass(frozen=True)
class Alert:
    alert: str
    target: str
    summary: str
    source: str = "watcher"  # or "webhook": raised by someone else's alerting system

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
    code, raw = sandbox.http_json("/metrics")
    m, bad = clean_metrics(raw)
    if bad:
        alerts.append(Alert("MetricsBroken", "orders-api", "metrics endpoint returned invalid values: " + ", ".join(bad)))
    erroring = health_code == 503 or m.get("http_5xx_rate", 0) > ERROR_RATE_ALERT
    rate = (f"5xx rate {m.get('http_5xx_rate')}" if m.get("samples", 0) >= 5
            else "5xx rate not measured yet (service just started)")
    if erroring and redis_up:
        deployed = (sandbox.CONFIG / "app.env").read_text() != (sandbox.CONFIG / "last_good.env").read_text()
        if deployed:
            alerts.append(
                Alert(
                    "BadDeploy",
                    "orders-api",
                    f"errors started after config {m.get('config_version', '?')} was deployed; "
                    f"{rate}, health {health_code}",
                )
            )
        else:
            alerts.append(Alert("HighErrorRate", "orders-api", f"{rate}, health {health_code}, cause unknown"))
    if m.get("memory_rss_mb", 0) >= MEMORY_ALERT_MB:
        alerts.append(Alert("HighMemory", "orders-api", f"orders-api memory {m['memory_rss_mb']} MB and climbing"))
    if m.get("disk_used_pct", 0) >= DISK_ALERT_PCT:
        alerts.append(Alert("DiskAlmostFull", "/var/log/app", f"log volume {m['disk_used_pct']}% full"))
    if m.get("checkout_error_rate", 0) >= CHECKOUT_ERROR_ALERT and not m.get("payments_degraded"):
        alerts.append(
            Alert("PaymentsTimeout", "orders-api", f"checkout error rate {m['checkout_error_rate']} (payments)")
        )
    if health_code == 200 and not erroring:  # looks healthy: check the business outcome too
        lost = _patrol_orders()
        if lost:
            alerts.append(lost)
    return alerts


PATROL_EVERY_S = 30  # at most one test order every 30 s, so the patrol itself never loads the service
_patrol = {"at": float("-inf"), "fails": 0, "why": ""}


def _patrol_orders() -> Alert | None:
    """The business patrol: while every probe says healthy, place a test order now and then and read it back from
    redis directly. Two failures in a row mean orders are being lost although nothing has crashed."""
    if time.monotonic() - _patrol["at"] >= PATROL_EVERY_S:
        ok, why = sandbox.probe_order()
        _patrol.update(at=time.monotonic(), fails=0 if ok else _patrol["fails"] + 1, why=why)
    if _patrol["fails"] >= 2:
        return Alert("OrdersNotPersisted", "orders-api",
                     f"orders-api answers /health 200, but the last {_patrol['fails']} test orders were not stored "
                     f"({_patrol['why']})")
    return None
