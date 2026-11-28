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


def test_kill_terminates_the_whole_process_tree(kill_file):
    # Regression: `docker compose` runs as a child plugin process. Killing only the parent left the child running
    # and holding the output pipes, so the "cancelled" command kept going. The whole tree must go.
    tree = [sys.executable, "-c",
            "import subprocess, sys, time; subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)']); "
            "time.sleep(30)"]
    threading.Timer(0.8, kill_file.write_text, args=("now",)).start()
    start = time.monotonic()
    with pytest.raises(sandbox.Cancelled):
        sandbox.run_cancellable(tree, timeout=60, cancellable=True)
    assert time.monotonic() - start < 8, "a grandchild kept the pipes open: the tree was not killed"


# --- the kill switch enforced from outside the agent process -----------------------------------------------------


def _agent_like(tmp_path, monkeypatch, seconds):
    import subprocess
    import sys

    proc = subprocess.Popen([sys.executable, "-c", f"import time; time.sleep({seconds})"])
    monkeypatch.setattr(sandbox, "PID_FILE", tmp_path / "watchkeeper.pid")
    (tmp_path / "watchkeeper.pid").write_text(str(proc.pid))
    return proc


def test_an_agent_that_stops_by_itself_is_left_alone(tmp_path, monkeypatch):
    proc = _agent_like(tmp_path, monkeypatch, 0.3)
    assert "stopped by itself" in sandbox.stop_agent(grace=5)
    assert proc.wait(timeout=5) == 0  # it exited normally; nothing was terminated


def test_an_agent_that_does_not_stop_is_terminated_from_outside(tmp_path, monkeypatch):
    proc = _agent_like(tmp_path, monkeypatch, 60)
    message = sandbox.stop_agent(grace=0.5)
    assert "process tree was terminated" in message and "STILL RUNNING" not in message
    proc.wait(timeout=5)  # really gone


def test_no_registered_agent_is_reported_plainly(tmp_path, monkeypatch):
    monkeypatch.setattr(sandbox, "PID_FILE", tmp_path / "watchkeeper.pid")
    assert "no running Watchkeeper process" in sandbox.stop_agent(grace=0.1)


def test_a_second_watchkeeper_refuses_to_start(tmp_path, monkeypatch):
    import subprocess
    import sys

    from watchkeeper import sandbox

    monkeypatch.setattr(sandbox, "PID_FILE", tmp_path / "watchkeeper.pid")
    other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        sandbox.PID_FILE.write_text(str(other.pid))
        with pytest.raises(sandbox.SandboxError, match="already running"):
            sandbox.register_agent()
    finally:
        other.kill()
        other.wait()
    sandbox.register_agent()  # the other one has exited: a stale pid file does not block
    assert sandbox.PID_FILE.read_text() == str(__import__("os").getpid())
    sandbox.unregister_agent()


def test_docker_commands_never_see_the_keys(monkeypatch):
    from watchkeeper import sandbox

    monkeypatch.setenv("MODEL_PROVIDER_API_KEY", "k")
    monkeypatch.setenv("WATCHKEEPER_WEBHOOK_TOKEN", "t")
    monkeypatch.setenv("WATCHKEEPER_PAGER_WEBHOOK", "https://ntfy.example/x")
    env = sandbox.child_env()
    assert not any(k in env for k in ("MODEL_PROVIDER_API_KEY", "WATCHKEEPER_WEBHOOK_TOKEN", "WATCHKEEPER_PAGER_WEBHOOK"))
    assert "PATH" in env or "Path" in env
