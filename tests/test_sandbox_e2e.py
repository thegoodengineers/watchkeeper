"""End-to-end against the real Docker sandbox: each incident raises the right alert, and the standing-order fix,
run through the policy engine and the real tools, clears it. Skipped when Docker is not available.
Run alone with: python -m pytest tests/test_sandbox_e2e.py -v
"""

import shutil
import subprocess
import time
from datetime import datetime, timezone

import pytest

from watchkeeper import sandbox, tools, watcher
from watchkeeper.policy import Context, decide, load_policy


def _docker_ok() -> bool:
    exe = shutil.which("docker")
    return bool(exe) and subprocess.run([exe, "info"], capture_output=True, timeout=30).returncode == 0


pytestmark = pytest.mark.skipif(not _docker_ok(), reason="Docker not available")
P = load_policy()


@pytest.fixture(scope="module", autouse=True)
def sandbox_up():
    sandbox.up()
    yield
    sandbox.down()


def wait_for(pred, timeout=60):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = pred()
        if value:
            return value
        time.sleep(1)
    return None


def alert_named(name, target):
    return wait_for(lambda: next((a for a in watcher.evaluate() if (a.alert, a.target) == (name, target)), None))


CASES = [
    ("service-down", "ServiceDown", "orders-api", "restart_container", {"service": "orders-api"}),
    ("redis-down", "ServiceDown", "redis", "restart_container", {"service": "redis"}),
    ("bad-deploy", "BadDeploy", "orders-api", "rollback_config", {"service": "orders-api"}),
    ("disk-full", "DiskAlmostFull", "/var/log/app", "clear_rotated_logs", {"path": "/var/log/app"}),
    (
        "payments-slow",
        "PaymentsTimeout",
        "orders-api",
        "set_flag",
        {"service": "orders-api", "flag": "payments_degraded", "value": "on"},
    ),
]


@pytest.mark.parametrize("incident,alert,target,tool,args", CASES, ids=[c[0] for c in CASES])
def test_incident_fires_and_standing_order_fix_clears_it(incident, alert, target, tool, args):
    sandbox.up()  # clean state for every incident
    assert watcher.evaluate() == []
    sandbox.chaos(incident)
    fired = alert_named(alert, target)
    assert fired, f"{alert} on {target} never fired"
    d = decide(P, Context(alert=alert, target=target, now=datetime.now(timezone.utc)), tool, args)
    assert d.allowed, d
    result = tools.execute(d, tool, args)
    assert result["ok"], result
    assert wait_for(lambda: watcher.evaluate() == [], timeout=60), f"still alerting: {watcher.evaluate()}"


def test_rollback_undo_restores_the_previous_config():
    sandbox.up()
    sandbox.chaos("bad-deploy")
    assert alert_named("BadDeploy", "orders-api")
    d = decide(P, Context("BadDeploy", "orders-api", datetime.now(timezone.utc)), "rollback_config", {"service": "orders-api"})
    result = tools.execute(d, "rollback_config", {"service": "orders-api"})
    assert result["ok"] and result["undo"] == sandbox.BAD_ENV
    tools.undo("rollback_config", {"service": "orders-api"}, result["undo"])
    assert (sandbox.CONFIG / "app.env").read_text() == sandbox.BAD_ENV


def test_refused_call_never_reaches_docker():
    d = decide(P, Context("ServiceDown", "orders-api", datetime.now(timezone.utc)), "restart_container", {"service": "postgres"})
    assert not d.allowed
    with pytest.raises(tools.ToolError):
        tools.execute(d, "restart_container", {"service": "postgres"})
