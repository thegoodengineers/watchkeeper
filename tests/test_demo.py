"""The no-key demo a judge runs first: an alert that flaps during the re-check is watched for again, like `run`."""

from watchkeeper import demo
from watchkeeper.watcher import Alert


def test_a_flapping_alert_is_watched_for_again_and_handled(monkeypatch, capsys):
    alert = Alert("BadDeploy", "orders-api", "errors after config v42")
    outcomes = iter(["no_action", "fixed"])  # CI, 29 Nov: /health was slow for one poll, so the re-check missed it
    handled = []
    monkeypatch.setattr(demo.sandbox, "up", lambda: None)
    monkeypatch.setattr(demo.sandbox, "chaos", lambda name: "broken")
    monkeypatch.setattr(demo, "evaluate", lambda: [alert])
    monkeypatch.setattr(demo.agent, "killed", lambda: False)
    monkeypatch.setattr(demo, "LLM", lambda **kw: object())

    def handle(a, llm):
        handled.append(a)
        return {"outcome": next(outcomes), "trace": "traces/x.jsonl"}

    monkeypatch.setattr(demo.agent, "handle", handle)
    assert demo.run("bad-deploy", live=False) == 0
    out = capsys.readouterr().out
    assert len(handled) == 2 and "Watching for it again" in out and "Outcome: FIXED" in out


def test_a_real_escalation_is_not_retried(monkeypatch, capsys):
    alert = Alert("ServiceDown", "orders-api", "down")
    handled = []
    monkeypatch.setattr(demo.sandbox, "up", lambda: None)
    monkeypatch.setattr(demo.sandbox, "chaos", lambda name: "broken")
    monkeypatch.setattr(demo, "evaluate", lambda: [alert])
    monkeypatch.setattr(demo.agent, "killed", lambda: False)
    monkeypatch.setattr(demo, "LLM", lambda **kw: object())
    monkeypatch.setattr(demo.agent, "handle", lambda a, llm: handled.append(a) or {"outcome": "escalated", "trace": "t"})
    assert demo.run("freeze", live=False) == 0
    assert len(handled) == 1 and "Outcome: ESCALATED" in capsys.readouterr().out
