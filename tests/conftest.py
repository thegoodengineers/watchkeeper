"""Unit tests never touch a real sandbox: the watcher's business patrol (a test order through orders-api) is
switched off for them. The patrol's own tests and the Docker end-to-end tests use the real one."""

import pytest

from watchkeeper import watcher


@pytest.fixture(autouse=True)
def no_business_patrol(request, monkeypatch):
    watcher._patrol.update(at=float("-inf"), fails=0, why="")
    if request.node.get_closest_marker("patrol") or request.module.__name__.endswith("test_sandbox_e2e"):
        return
    monkeypatch.setattr(watcher, "_patrol_orders", lambda: None)


def pytest_configure(config):
    config.addinivalue_line("markers", "patrol: uses the real business patrol (with a fake probe)")
