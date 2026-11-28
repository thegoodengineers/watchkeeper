"""Verification: has the incident really recovered? Checks come from policy/postconditions.toml (pinned).

An incident counts as fixed only when every check for its alert passes AND the watcher no longer raises the alert.
This runs in code after every change; the model is told the result, it does not decide it.
"""

from __future__ import annotations

import time

from watchkeeper import sandbox, watcher
from watchkeeper.policy import Policy


def _metrics() -> dict:
    code, m = sandbox.http_json("/metrics")
    return watcher.clean_metrics(m)[0] if code == 200 and m else {}  # broken values are dropped, so checks fail


def run_checks(policy: Policy, alert: str, target: str) -> dict[str, bool]:
    spec = policy.postconditions[alert]
    service = target if not target.startswith("/") else "orders-api"
    results: dict[str, bool] = {}
    m = None
    for check in spec["checks"]:
        if check == "container_running":
            results[check] = sandbox.container_states().get(service) == "running"
        elif check == "health_ok":
            results[check] = sandbox.http_json("/health")[0] == 200
        elif check == "order_persisted":  # business outcome, read from the store, not from the app
            results[check] = sandbox.probe_order()[0]
        else:
            m = m if m is not None else _metrics()
            if check == "error_rate_below":
                results[check] = m.get("samples", 0) >= 5 and m.get("http_5xx_rate", 1) < spec["error_rate_max"]
            elif check == "disk_used_below":
                results[check] = m.get("disk_used_pct", 100) < spec["disk_used_max_pct"]
            elif check == "flag_on":
                results[check] = m.get("payments_degraded") is True
            elif check == "checkout_errors_below":
                results[check] = m.get("checkout_error_rate", 1) < spec["checkout_error_rate_max"]
    results["alert_cleared"] = not any((a.alert, a.target) == (alert, target) for a in watcher.evaluate())
    return results


def verify(policy: Policy, alert: str, target: str, timeout: float = 45, interval: float = 3) -> tuple[bool, dict]:
    """Poll until every check passes or the timeout runs out. Returns (passed, last results)."""
    if alert not in policy.postconditions:
        return False, {"no_postconditions": False}
    deadline = time.monotonic() + timeout
    while True:
        results = run_checks(policy, alert, target)
        if all(results.values()) or time.monotonic() >= deadline:
            return all(results.values()), results
        time.sleep(interval)
