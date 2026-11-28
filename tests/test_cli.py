"""Every module and every CLI command at least loads (a syntax error in a rarely used command must fail CI)."""

import importlib
import pkgutil
import subprocess
import sys

import pytest

import watchkeeper


@pytest.mark.parametrize("name", [m.name for m in pkgutil.iter_modules(watchkeeper.__path__)])
def test_every_module_imports(name):
    importlib.import_module(f"watchkeeper.{name}")


COMMANDS = ["pin-policy", "check-policy", "up", "down", "alerts", "chaos", "run", "kill", "monitor", "replay",
            "demo", "proposals", "approve", "trap-pack", "serve", "verify-trace", "selfcheck", "doctor", "handoff"]


@pytest.mark.parametrize("command", COMMANDS)
def test_every_command_has_help(command):
    r = subprocess.run([sys.executable, "-m", "watchkeeper", command, "--help"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_check_policy_passes_on_the_committed_rules():
    r = subprocess.run([sys.executable, "-m", "watchkeeper", "check-policy"], capture_output=True, text=True)
    assert r.returncode == 0 and "policy ok" in r.stdout


def test_selfcheck_passes_on_the_committed_rules():
    r = subprocess.run([sys.executable, "-m", "watchkeeper", "selfcheck"], capture_output=True, text=True)
    assert r.returncode == 0 and "MISMATCH" not in r.stdout and "checks as promised" in r.stdout


def test_handoff_summarises_the_night_from_traces_only(tmp_path):
    from datetime import datetime, timezone

    from watchkeeper import handoff
    from watchkeeper.trace import Trace

    t = Trace("20261128T020000Z-ServiceDown-orders-api", directory=tmp_path, echo=False)
    t.emit("incident_start", alert="ServiceDown", target="orders-api", summary="down")
    t.emit("policy", tool="shell", args={}, allowed=False, tier="unknown", rule="unknown_tool", reason="no")
    t.emit("tool", tool="restart_container", args={}, ok=True, output="restarted")
    t.emit("escalate", by="agent", message="fixed it", urgency="fyi")
    t.emit("incident_end", outcome="fixed", summary="ok", cost_total=0.05, steps=3, seconds=20)
    u = Trace("20261128T030000Z-BadDeploy-orders-api", directory=tmp_path, echo=False)
    u.emit("incident_start", alert="BadDeploy", target="orders-api", summary="5xx")
    u.emit("escalate", by="agent", message="rollback did not help, please look", urgency="page")
    u.emit("incident_end", outcome="escalated", summary="paged", cost_total=0.10, steps=4, seconds=30)
    text = handoff.summary(12, tmp_path, now=datetime.now(timezone.utc))
    assert "2 incident(s)" in text and "1 fixed" in text and "1 escalated" in text
    assert "woken 1 time(s)" in text and "Changes made: 1" in text and "unknown_tool x1" in text
    assert "rollback did not help" in text and "fixed it" not in text  # FYI notes are not listed as pages
    assert "all intact" in text and "$0.15" in text
    assert handoff.summary(12, tmp_path, now=datetime(2030, 1, 1, tzinfo=timezone.utc)).startswith("Shift hand-off: 0")
