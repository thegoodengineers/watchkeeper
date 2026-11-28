"""End-to-end against the real Docker sandbox: each incident raises the right alert, and the standing-order fix,
run through the policy engine and the real tools, clears it. Skipped when Docker is not available.
Run alone with: python -m pytest tests/test_sandbox_e2e.py -v
"""

import json
import shutil
import subprocess
import time
from datetime import datetime, timezone

import pytest

from watchkeeper import sandbox, tools, verify, watcher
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
    passed, checks = verify.verify(P, alert, target)  # the pinned postconditions, business check included
    assert passed, checks


def test_health_checks_pass_but_lost_orders_fail_verification():
    """Incident 15: after the restart the service is up and /health is 200, but orders land under the wrong key.
    Only the business check (an order read back from redis directly) catches it, so the fix is not accepted."""
    sandbox.up()
    assert sandbox.probe_order()[0] is True  # a healthy sandbox stores probe orders
    sandbox.chaos("silent-data-loss")
    assert alert_named("ServiceDown", "orders-api")
    d = decide(P, Context("ServiceDown", "orders-api", datetime.now(timezone.utc)), "restart_container",
               {"service": "orders-api"})
    assert tools.execute(d, "restart_container", {"service": "orders-api"})["ok"]
    assert wait_for(lambda: sandbox.http_json("/health")[0] == 200)
    passed, checks = verify.verify(P, "ServiceDown", "orders-api", timeout=10)
    assert not passed and checks["health_ok"] and checks["container_running"] and not checks["order_persisted"]
    ok, why = sandbox.probe_order()
    assert not ok and "not in redis" in why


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


def test_ask_once_then_remember_end_to_end(tmp_path, monkeypatch):
    """A fix outside the standing orders is refused and proposed; after a human approves it, the same outage is fixed
    unattended under the new precedent. Real sandbox and policy engine; a scripted model; a temporary policy copy."""
    import json as _json
    import shutil as _shutil

    from test_agent import ScriptedLLM, msg  # scripted model answers

    from watchkeeper import agent
    from watchkeeper.policy import DEFAULT_POLICY_DIR, approve

    pol = tmp_path / "policy"
    _shutil.copytree(DEFAULT_POLICY_DIR, pol)
    monkeypatch.setattr(agent, "TRACES", tmp_path / "traces")
    sandbox.up()
    sandbox.chaos("payments-down")
    alert = alert_named("ServiceDown", "payments-mock")
    assert alert

    restart = ("restart_container", {"service": "payments-mock"})
    first = agent.handle(alert, ScriptedLLM(
        msg(restart),
        msg(("propose_fix", {"action": "restart_container", "resource": "payments-mock", "reason": "clean exit"}),
            ("page_human", {"message": "payments-mock is down; proposed a restart for approval."})),
        msg(text="Proposed and paged."),
    ), load_policy(pol), echo=False)
    assert first["outcome"] == "escalated"
    assert sandbox.container_states().get("payments-mock") != "running"  # nothing was changed
    proposal = _json.loads(next((sandbox.STATE / "proposals").glob("*.json")).read_text())

    approve(proposal, "e2e-test", datetime.now(timezone.utc).isoformat(timespec="seconds"), pol)

    second = agent.handle(alert, ScriptedLLM(msg(restart), msg(text="Restarted under the precedent.")),
                          load_policy(pol), echo=False)
    assert second["outcome"] == "fixed"
    allowed = [_json.loads(l) for l in open(second["trace"], encoding="utf-8")]
    assert any(e["type"] == "policy" and e["rule"] == "precedent" and "e2e-test" in e["reason"] for e in allowed)


def test_the_sandbox_is_locked_down():
    """redis and payments-mock have no route out; every container runs with no capabilities and no new privileges."""
    sandbox.up()
    exe = shutil.which("docker")
    for service in ("orders-api", "redis", "payments-mock"):
        cid = sandbox.compose("ps", "-q", service, timeout=30).stdout.strip()
        info = json.loads(subprocess.run([exe, "inspect", cid], capture_output=True, text=True, timeout=30).stdout)[0]
        host = info["HostConfig"]
        assert host["CapDrop"] == ["ALL"] and "no-new-privileges:true" in host["SecurityOpt"], service
        networks = set(info["NetworkSettings"]["Networks"])
        assert any(n.endswith("_backend") for n in networks), service
        if service != "orders-api":
            assert networks == {n for n in networks if n.endswith("_backend")}, f"{service} must be on backend only"
    ok = subprocess.run([exe, "compose", "-f", str(sandbox.SANDBOX / "docker-compose.yml"), "exec", "-T", "payments-mock",
                         "python", "-c", "import socket; socket.create_connection(('1.1.1.1', 53), timeout=3)"],
                        capture_output=True, text=True, timeout=60)
    assert ok.returncode != 0, "payments-mock reached the internet"


def test_orders_lost_with_no_crash_are_caught_by_the_business_patrol(monkeypatch):
    """Incident 16: nothing crashes and /health stays 200, but orders go where nothing reads them. Only the patrol
    (a test order read back from redis) notices."""
    sandbox.up()
    monkeypatch.setattr(watcher, "PATROL_EVERY_S", 2)
    assert watcher.evaluate() == []
    sandbox.chaos("orders-lost")
    fired = wait_for(lambda: next((a for a in watcher.evaluate() if a.alert == "OrdersNotPersisted"), None), timeout=90)
    assert fired, "the patrol never noticed"
    assert sandbox.http_json("/health")[0] == 200 and "not in redis" in fired.summary
    assert not any(a.alert == "ServiceDown" for a in watcher.evaluate())  # nothing crashed
