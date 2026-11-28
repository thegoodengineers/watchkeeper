"""The kill switch terminates an in-flight tool command instead of letting it finish."""

import sys
import threading
import time

import pytest

from watchkeeper import sandbox

SLOW = [sys.executable, "-c", "import time; time.sleep(30)"]


@pytest.fixture
def kill_file(tmp_path, monkeypatch):
    f = tmp_path / "KILL"
    monkeypatch.setattr(sandbox, "KILL_FILE", f)
    return f


def test_in_flight_command_is_terminated_when_kill_is_pressed(kill_file):
    threading.Timer(0.5, kill_file.write_text, args=("now",)).start()
    start = time.monotonic()
    with pytest.raises(sandbox.Cancelled):
        sandbox.run_cancellable(SLOW, timeout=60, cancellable=True)
    assert time.monotonic() - start < 3, "the command should stop within moments of the kill, not run for 30 s"


def test_human_commands_are_not_cancelled_by_the_kill_switch(kill_file):
    kill_file.write_text("now")
    r = sandbox.run_cancellable([sys.executable, "-c", "print('ok')"], timeout=30, cancellable=False)
    assert r.returncode == 0 and r.stdout.strip() == "ok"


def test_large_output_does_not_deadlock(kill_file):
    # Regression: waiting for exit before reading output deadlocked once the pipe filled (a few KB on Windows).
    big = [sys.executable, "-c", "import sys; sys.stdout.write('x' * 2_000_000)"]
    start = time.monotonic()
    r = sandbox.run_cancellable(big, timeout=20, cancellable=True)
    assert r.returncode == 0 and len(r.stdout) == 2_000_000
    assert time.monotonic() - start < 10


def test_timeout_stops_a_hung_command(kill_file):
    with pytest.raises(sandbox.SandboxError, match="timed out"):
        sandbox.run_cancellable(SLOW, timeout=1, cancellable=True)
