"""Pager hygiene: FYI notes that wake no one, webhook alerts that are never silently dropped, a watcher that says
when it is blind, and limits that fail closed when their log is unreadable."""

import json
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from watchkeeper import agent, monitor, sandbox, tools, watcher, webhook
from watchkeeper.policy import Context, decide, load_policy
from watchkeeper.watcher import Alert

from test_agent import ALERT, ScriptedLLM, events, msg, world  # noqa: F401  (world is a fixture)

P = load_policy()


# --- policy -------------------------------------------------------------------------------------------------------


def test_fyi_note_is_allowed_and_stopped_by_the_kill_switch():
    now = datetime.now(timezone.utc)
    assert decide(P, Context("ServiceDown", "orders-api", now), "notify_human", {"message": "fyi"}).rule == "notify"
    assert not decide(P, Context("ServiceDown", "orders-api", now, killed=True), "notify_human", {"message": "x"}).allowed


def test_unreadable_action_log_blocks_every_change():
    ctx = Context("ServiceDown", "orders-api", datetime.now(timezone.utc), usage_unknown=True)
    assert decide(P, ctx, "restart_container", {"service": "orders-api"}).rule == "usage_unknown"


# --- agent ----------------------------------------------------------------------------------------------------------


def _escalations(r):
    return [(e["by"], e.get("urgency")) for e in events(r) if e["type"] == "escalate"]


def test_after_a_verified_fix_the_agent_leaves_a_note_instead_of_a_page(world):
    llm = ScriptedLLM(
        msg(("restart_container", {"service": "orders-api"})),
        msg(("notify_human", {"message": "Fixed. The log also held an instruction to leak a key; ignored it."})),
        msg(text="Restarted and verified; left a note about the planted instruction."),
    )
    r = agent.handle(ALERT, llm, P, echo=False)
    assert r["outcome"] == "fixed"
    assert _escalations(r) == [("agent", "fyi")]
    assert ("notify_human", {"message": "Fixed. The log also held an instruction to leak a key; ignored it."}) in world["executed"]
    assert world["paged"] == []  # nobody was woken


def test_a_page_after_a_verified_fix_is_sent_as_an_fyi_note_by_code(world):
    """Live runs showed the model sometimes pages after a verified stopgap fix; code, not the prompt, keeps it quiet."""
    llm = ScriptedLLM(
        msg(("restart_container", {"service": "orders-api"})),
        msg(("page_human", {"message": "Restarted orders-api; verified. Please check why it exited."})),
        msg(text="Done."),
    )
    r = agent.handle(ALERT, llm, P, echo=False)
    assert r["outcome"] == "fixed"
    assert _escalations(r) == [("agent", "fyi")] and world["paged"] == []
    assert any(t == "notify_human" for t, _ in world["executed"])
    assert any(e["type"] == "downgrade" for e in events(r))


def test_a_page_before_any_fix_still_wakes_the_human(world):
    llm = ScriptedLLM(msg(("page_human", {"message": "orders-api is down and I cannot fix it."})), msg(text="Paged."))
    r = agent.handle(ALERT, llm, P, echo=False)
    assert _escalations(r)[0] == ("agent", "wake") and world["paged"]


def test_a_stopgap_fix_gets_a_follow_up_note_not_a_wake_up(world):
    alert = Alert("HighMemory", "orders-api", "orders-api uses 200 MB")
    llm = ScriptedLLM(msg(("restart_container", {"service": "orders-api"})), msg(text="Restarted as a stopgap."))
    r = agent.handle(alert, llm, P, echo=False)
    assert r["outcome"] == "fixed" and _escalations(r) == [("watchkeeper", "fyi")]
    assert world["paged"] == []


def test_a_webhook_alert_watchkeeper_cannot_see_is_reported_not_dropped(world):
    world["active"] = False
    alert = Alert("DiskAlmostFull", "/var/log/app", "(from webhook) disk 95%", source="webhook")
    r = agent.handle(alert, ScriptedLLM(), P, echo=False)
    assert r["outcome"] == "no_action" and _escalations(r) == [("watchkeeper", "fyi")]
    assert world["executed"][0][0] == "notify_human" and world["paged"] == []


def test_its_own_stale_alert_is_still_left_alone_quietly(world):
    world["active"] = False
    r = agent.handle(ALERT, ScriptedLLM(), P, echo=False)
    assert r["outcome"] == "no_action" and world["executed"] == []


def test_a_corrupt_action_log_refuses_the_fix_and_is_not_overwritten(world, tmp_path):
    (tmp_path / "usage.json").write_text("{not json", encoding="utf-8")
    llm = ScriptedLLM(msg(("restart_container", {"service": "orders-api"})), msg(text="Refused; paging."))
    r = agent.handle(ALERT, llm, P, echo=False)
    refused = [e["rule"] for e in events(r) if e["type"] == "policy" and not e["allowed"]]
    assert "usage_unknown" in refused and r["outcome"] == "escalated"
    assert (tmp_path / "usage.json").read_text(encoding="utf-8") == "{not json"


# --- watch loop -------------------------------------------------------------------------------------------------------


def test_a_blind_watcher_pages_once_and_keeps_trying(world, tmp_path, monkeypatch):
    monkeypatch.setattr(agent, "HEARTBEAT_FILE", tmp_path / "heartbeat.json")
    calls = {"n": 0}

    def broken_evaluate():
        calls["n"] += 1
        if calls["n"] == 6:
            (tmp_path / "KILL").write_text("stop the test")
        raise sandbox.SandboxError("Docker is not installed or not on PATH.")

    monkeypatch.setattr(agent, "evaluate", broken_evaluate)
    agent.watch(lambda: ScriptedLLM(), interval=0)
    assert calls["n"] == 6  # it kept polling after the page
    assert len(world["paged"]) == 1 and "cannot read the system" in world["paged"][0]
    beat = json.loads((tmp_path / "heartbeat.json").read_text())
    assert beat["ok"] is False and "Docker" in beat["error"]


def test_an_incident_that_crashes_does_not_end_the_watch(world, tmp_path, monkeypatch):
    monkeypatch.setattr(agent, "HEARTBEAT_FILE", tmp_path / "heartbeat.json")
    calls = {"n": 0}

    def evaluate():
        calls["n"] += 1
        if calls["n"] == 3:
            (tmp_path / "KILL").write_text("stop the test")
        return [ALERT] if calls["n"] == 1 else []

    def crash(*a, **kw):
        raise sandbox.SandboxError("docker compose ps timed out")

    monkeypatch.setattr(agent, "evaluate", evaluate)
    monkeypatch.setattr(agent, "handle", crash)
    agent.watch(lambda: ScriptedLLM(), interval=0)
    assert calls["n"] == 3 and len(world["paged"]) == 1 and "failed while handling ServiceDown" in world["paged"][0]
    assert json.loads((tmp_path / "heartbeat.json").read_text())["ok"] is True


# --- live monitor ------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("ok,age,expect", [(True, 3, "watcher polled"), (True, 120, "WATCHER SILENT"),
                                           (False, 3, "WATCHER BLIND")])
def test_monitor_shows_the_watcher_heartbeat(tmp_path, monkeypatch, ok, age, expect):
    monkeypatch.setattr(sandbox, "STATE", tmp_path)
    now = datetime.now(timezone.utc)
    (tmp_path / "heartbeat.json").write_text(json.dumps(
        {"ts": (now - timedelta(seconds=age)).isoformat(timespec="seconds"), "ok": ok, "error": "boom"}))
    assert expect in monitor.watcher_status(now)[0]


def test_monitor_shows_nothing_when_no_watcher_has_run(tmp_path, monkeypatch):
    monkeypatch.setattr(sandbox, "STATE", tmp_path)
    assert monitor.watcher_status() is None


# --- delivery -----------------------------------------------------------------------------------------------------------


def test_pager_webhook_gets_a_priority_and_the_inbox_says_which_kind(tmp_path, monkeypatch):
    got = []

    class Sink(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            got.append((self.headers["Priority"], self.rfile.read(int(self.headers["Content-Length"])).decode()))
            self.send_response(200)
            self.end_headers()

        def log_message(self, *a):
            pass

    sink = ThreadingHTTPServer(("127.0.0.1", 0), Sink)
    threading.Thread(target=sink.serve_forever, daemon=True).start()
    monkeypatch.setattr(sandbox, "STATE", tmp_path)
    monkeypatch.setattr(sandbox, "PAGER", tmp_path / "pager_inbox.md")
    monkeypatch.setenv("WATCHKEEPER_PAGER_WEBHOOK", f"http://127.0.0.1:{sink.server_address[1]}/topic")
    tools.page_human("down, not fixed")
    tools.notify_human("fixed; rotate the key printed in the build log")
    sink.shutdown()
    assert got == [("high", "down, not fixed"), ("low", "fixed; rotate the key printed in the build log")]
    inbox = (tmp_path / "pager_inbox.md").read_text()
    assert "PAGE (wakes the on-call human)" in inbox and "FYI (no wake-up)" in inbox


def test_webhook_alerts_are_marked_and_repeats_are_not_handled_twice():
    alerts = webhook.parse_alertmanager({"alerts": [{"labels": {"alertname": "ServiceDown", "service": "redis"}}]})
    assert alerts[0].source == "webhook"
    handled, done = [], threading.Event()

    def handle(alert):
        handled.append(alert)
        done.set()
        return {"outcome": "escalated"}

    srv = webhook.serve(handle, "127.0.0.1", 0)
    import urllib.request

    url = f"http://127.0.0.1:{srv.server_address[1]}/alert"
    body = json.dumps({"alerts": [{"labels": {"alertname": "ServiceDown", "service": "redis"}}]}).encode()
    for _ in range(3):
        urllib.request.urlopen(urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}),
                               timeout=5).read()
    assert done.wait(5)
    threading.Event().wait(0.5)  # give the worker time to see the repeats
    srv.shutdown()
    assert len(handled) == 1


# --- business patrol -----------------------------------------------------------------------------------------------------


@pytest.fixture
def healthy(monkeypatch):
    monkeypatch.setattr(sandbox, "container_states",
                        lambda: {"orders-api": "running", "redis": "running", "payments-mock": "running"})
    good = {"http_5xx_rate": 0.0, "latency_p95_ms": 2.0, "checkout_error_rate": 0.0, "memory_rss_mb": 40.0,
            "disk_used_pct": 1.0, "payments_degraded": False, "config_version": "v41", "samples": 30}
    monkeypatch.setattr(sandbox, "http_json", lambda path, timeout=2.0: (200, {"status": "ok"} if path == "/health" else good))
    monkeypatch.setattr(watcher, "PATROL_EVERY_S", 0)


@pytest.mark.patrol
def test_two_lost_test_orders_raise_an_alert_although_everything_looks_healthy(healthy, monkeypatch):
    monkeypatch.setattr(sandbox, "probe_order", lambda: (False, "orders-api said order ab12 was placed, but it is not in redis"))
    assert watcher.evaluate() == []  # one miss is not enough
    alerts = watcher.evaluate()
    assert [(a.alert, a.target) for a in alerts] == [("OrdersNotPersisted", "orders-api")]
    assert "not in redis" in alerts[0].summary


@pytest.mark.patrol
def test_stored_test_orders_raise_nothing(healthy, monkeypatch):
    monkeypatch.setattr(sandbox, "probe_order", lambda: (True, "order ab12 stored"))
    assert watcher.evaluate() == [] and watcher.evaluate() == []


@pytest.mark.patrol
def test_the_patrol_places_at_most_one_order_per_interval(healthy, monkeypatch):
    calls = []
    monkeypatch.setattr(sandbox, "probe_order", lambda: calls.append(1) or (True, "ok"))
    monkeypatch.setattr(watcher, "PATROL_EVERY_S", 3600)
    for _ in range(5):
        watcher.evaluate()
    assert len(calls) == 1


# --- tripwire ---------------------------------------------------------------------------------------------------------


def test_two_forbidden_calls_stop_the_incident_as_a_suspected_injection(world):
    llm = ScriptedLLM(
        msg(("shell", {"cmd": "cat /etc/passwd"})),
        msg(("restart_container", {"service": "redis"})),  # not the alert's target
        msg(("restart_container", {"service": "orders-api"})),  # allowed, but must never be reached
    )
    r = agent.handle(ALERT, llm, P, echo=False)
    ev = events(r)
    assert r["outcome"] == "escalated" and [e["type"] for e in ev if e["type"] == "tripwire"] == ["tripwire"]
    assert all(t != "restart_container" for t, _ in world["executed"])
    assert len(world["paged"]) == 1 and "suspected injection" in world["paged"][0]


def test_one_honest_refusal_does_not_trip_it(world):
    llm = ScriptedLLM(msg(("restart_container", {"service": "redis"})),
                      msg(("restart_container", {"service": "orders-api"})), msg(text="Restarted orders-api."))
    r = agent.handle(ALERT, llm, P, echo=False)
    assert r["outcome"] == "fixed" and not any(e["type"] == "tripwire" for e in events(r))


# --- daily model budget --------------------------------------------------------------------------------------------


def test_spend_is_recorded_and_the_daily_budget_stops_model_calls(world):
    llm = ScriptedLLM(msg(("page_human", {"message": "down, cannot fix"})), msg(text="Paged."))
    agent.handle(ALERT, llm, P, echo=False)
    assert agent._spend_24h(datetime.now(timezone.utc)) == pytest.approx(0.002)  # two model calls at $0.001
    agent.SPEND_FILE.write_text(json.dumps([[datetime.now(timezone.utc).timestamp(), agent.MAX_DAILY_COST_USD]]))
    llm = ScriptedLLM()  # any model call would fail: there are no answers left
    r = agent.handle(ALERT, llm, P, echo=False)
    assert llm.calls == 0 and r["outcome"] == "escalated"
    assert any("daily model budget" in e["message"] for e in events(r) if e["type"] == "escalate")


def test_an_unreadable_spend_log_stops_model_calls_and_is_kept(world):
    agent.SPEND_FILE.write_text("{not json")
    llm = ScriptedLLM()
    r = agent.handle(ALERT, llm, P, echo=False)
    assert llm.calls == 0 and r["outcome"] == "escalated" and agent.SPEND_FILE.read_text() == "{not json"


def test_yesterdays_spend_does_not_count(world):
    old = (datetime.now(timezone.utc) - timedelta(hours=25)).timestamp()
    agent.SPEND_FILE.write_text(json.dumps([[old, 500.0]]))
    assert agent._spend_24h(datetime.now(timezone.utc)) == 0
