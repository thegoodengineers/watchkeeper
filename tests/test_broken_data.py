"""Broken data is never acted on: garbage metrics raise MetricsBroken instead of false alerts, verification never
passes on garbage, and a model outage ends in a page to a human rather than a crash."""

import pytest

from watchkeeper import agent, sandbox, tools, verify, watcher
from watchkeeper.llm import LLMError
from watchkeeper.policy import load_policy

GOOD = {"http_5xx_rate": 0.0, "checkout_error_rate": 0.0, "disk_used_pct": 12.0, "memory_rss_mb": 40.0,
        "latency_p95_ms": 2.0, "samples": 30, "payments_degraded": False, "config_version": "v41"}
GARBAGE = {**GOOD, "http_5xx_rate": "n/a", "disk_used_pct": 9999, "memory_rss_mb": -5,
           "checkout_error_rate": float("nan")}


@pytest.mark.parametrize("value", ["n/a", float("nan"), float("inf"), -1, 9999, None, True, [0.1]])
def test_invalid_values_are_dropped(value):
    clean, bad = watcher.clean_metrics({**GOOD, "disk_used_pct": value})
    assert "disk_used_pct" not in clean and bad == [f"disk_used_pct={value!r}"]


def test_valid_values_and_labels_pass_through():
    clean, bad = watcher.clean_metrics(GOOD)
    assert clean == GOOD and bad == []


@pytest.fixture
def fake_sandbox(monkeypatch):
    state = {"metrics": GOOD}
    monkeypatch.setattr(sandbox, "container_states",
                        lambda: {"orders-api": "running", "redis": "running", "payments-mock": "running"})
    monkeypatch.setattr(sandbox, "http_json",
                        lambda path, timeout=2.0: (200, {"status": "ok"}) if path == "/health" else (200, state["metrics"]))
    return state


def test_garbage_metrics_raise_metrics_broken_and_no_false_alerts(fake_sandbox):
    fake_sandbox["metrics"] = GARBAGE
    names = [a.alert for a in watcher.evaluate()]
    assert names == ["MetricsBroken"]  # not DiskAlmostFull from 9999%, not PaymentsTimeout from NaN


def test_real_values_still_alert(fake_sandbox):
    fake_sandbox["metrics"] = {**GOOD, "disk_used_pct": 95.0}
    assert [a.alert for a in watcher.evaluate()] == ["DiskAlmostFull"]


def test_verification_never_passes_on_garbage(fake_sandbox):
    fake_sandbox["metrics"] = GARBAGE
    checks = verify.run_checks(load_policy(), "DiskAlmostFull", "/var/log/app")
    assert checks["disk_used_below"] is False


def test_model_outage_pages_a_human(tmp_path, monkeypatch):
    paged = []
    monkeypatch.setattr(agent, "TRACES", tmp_path / "traces")
    monkeypatch.setattr(agent, "KILL_FILE", tmp_path / "KILL")
    monkeypatch.setattr(agent, "USAGE_FILE", tmp_path / "usage.json")
    monkeypatch.setattr(agent, "SPEND_FILE", tmp_path / "spend.json")
    monkeypatch.setattr(agent, "still_active", lambda alert: True)
    monkeypatch.setattr(agent.sandbox, "freeze_state", lambda now: "clear")
    monkeypatch.setattr(tools, "execute", lambda d, tool, args: paged.append(args["message"]) or {"ok": True, "output": "paged"})

    class DownLLM:
        replay = None
        record_to = None

        def create(self, *a):
            raise LLMError("Model API unavailable after retries: timeout")

        def cost(self, usage):
            return 0.0

    r = agent.handle(watcher.Alert("ServiceDown", "orders-api", "down"), DownLLM(), load_policy(), echo=False)
    assert r["outcome"] == "escalated" and paged and "unavailable" in paged[0]
