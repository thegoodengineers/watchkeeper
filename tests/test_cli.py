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
            "demo", "proposals", "approve", "trap-pack", "serve", "verify-trace", "selfcheck", "doctor"]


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
