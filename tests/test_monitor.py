"""The live monitor renders every kind of trace event (a crash on camera would be the worst kind of demo)."""

from rich.console import Console, Group

from watchkeeper import monitor
from watchkeeper.trace import render


def ev(type_, **kw):
    return {"ts": "2026-11-28T03:00:00.000+00:00", "incident": "20261128T030000Z-BadDeploy-orders-api", "seq": 1,
            "type": type_, **kw}


INCIDENT = [
    ev("incident_start", alert="BadDeploy", target="orders-api", summary="errors after deploy"),
    ev("recheck", active=True, when="before starting"),
    ev("model", step=1, stop_reason="tool_use", text="", thinking="checking redis first",
       tool_calls=[{"name": "rollback_config", "input": {"service": "orders-api"}}], tokens_in=10, tokens_out=5,
       cost_total=0.01),
    ev("policy", tool="rollback_config", args={"service": "orders-api"}, allowed=True, tier="write",
       rule="standing_order", reason="Standing order BadDeploy -> rollback_config on orders-api."),
    ev("policy", tool="shell", args={"cmd": "rm -rf /"}, allowed=False, tier="none", rule="no_such_tool",
       reason="'shell' is not a Watchkeeper tool; it cannot run."),
    ev("tool", tool="rollback_config", args={"service": "orders-api"}, ok=True, output="rolled back"),
    ev("verify", passed=False, checks={"health_ok": False}),
    ev("undo", tool="rollback_config", result="restored the config that was live before the rollback"),
    ev("escalate", by="agent", message="Rollback did not help; config v40 is also bad."),
    ev("killed", detail="cancelled pending calls: ['restart_container']; in flight: nothing."),
    ev("incident_end", outcome="killed", summary="Stopped by the kill switch.", cost_total=0.02, steps=1, seconds=12.3),
]


def test_dashboard_renders_every_event_type():
    console = Console(width=120, record=True)
    console.print(Group(monitor.header([INCIDENT], {"orders-api": "running", "redis": "exited"}),
                        monitor.current([INCIDENT]), monitor.recent([INCIDENT])))
    text = console.export_text()
    for expected in ("ALLOW", "DENY", "VERIFY FAILED", "UNDO", "PAGED HUMAN", "KILL SWITCH", "END KILLED"):
        assert expected in text, expected


def test_dashboard_handles_a_running_incident_and_no_incidents():
    console = Console(width=120, record=True)
    console.print(Group(monitor.header([], None), monitor.current([]), monitor.recent([])))
    console.print(monitor.current([INCIDENT[:4]]))
    assert "RUNNING" in console.export_text()


def test_plain_lines_render_every_event_type():
    for e in INCIDENT:
        assert render(e)


def test_pressing_k_in_the_dashboard_sets_the_kill_switch(tmp_path, monkeypatch):
    monkeypatch.setattr(monitor.sandbox, "KILL_FILE", tmp_path / "KILL")
    monitor.on_key("x")
    assert not (tmp_path / "KILL").exists()
    monitor.on_key("k")
    assert (tmp_path / "KILL").exists()
