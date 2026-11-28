"""The business check: an order the app says it placed must really be in the store, read directly from redis."""

import io
import json
import subprocess

from watchkeeper import sandbox


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def fake_app(monkeypatch, order="ab12cd34", stored="probe"):
    monkeypatch.setattr(sandbox.urllib.request, "urlopen",
                        lambda req, timeout: FakeResponse(json.dumps({"ok": True, "order": order}).encode()))
    asked = []

    def compose(*args, **kw):
        asked.append(args)
        return subprocess.CompletedProcess(args, 0, stdout=f"{stored}\n", stderr="")

    monkeypatch.setattr(sandbox, "compose", compose)
    return asked


def test_order_in_redis_passes_and_redis_is_read_directly(monkeypatch):
    asked = fake_app(monkeypatch)
    assert sandbox.probe_order()[0] is True
    assert asked == [("exec", "-T", "redis", "redis-cli", "GET", "order:ab12cd34")]


def test_app_says_ok_but_order_missing_fails(monkeypatch):
    fake_app(monkeypatch, stored="")  # redis-cli prints an empty line for a missing key
    ok, why = sandbox.probe_order()
    assert ok is False and "not in redis" in why


def test_odd_order_id_is_never_passed_to_redis_cli(monkeypatch):
    asked = fake_app(monkeypatch, order="x; FLUSHALL")
    assert sandbox.probe_order()[0] is False and asked == []


def test_unreachable_app_fails(monkeypatch):
    def refuse(req, timeout):
        raise OSError("connection refused")

    monkeypatch.setattr(sandbox.urllib.request, "urlopen", refuse)
    assert sandbox.probe_order()[0] is False
