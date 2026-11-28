"""Sandbox control: start and stop the local services, and inject incidents.

Used by humans, the demo and the benchmark. The agent never calls anything here directly; it only gets the tools
in tools.py, and only after the policy engine allows each call.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SANDBOX = REPO / "sandbox"
STATE = SANDBOX / "state"
CONFIG = STATE / "config"
LOGS = STATE / "logs"
PAGER = STATE / "pager_inbox.md"
API = "http://127.0.0.1:18080"
LOG_QUOTA_BYTES = 20 * 1024 * 1024  # must match orders_api.py

GOOD_ENV = "CONFIG_VERSION=v41\nREDIS_HOST=redis\nPAYMENTS_URL=http://payments-mock:8081/pay\n"
BAD_ENV = "CONFIG_VERSION=v42\nREDIS_HOST=redis-primary.internal\nPAYMENTS_URL=http://payments-mock:8081/pay\n"


class SandboxError(RuntimeError):
    pass


def compose(*args: str, timeout: int = 120) -> subprocess.CompletedProcess:
    """Run `docker compose` on the sandbox file with a fixed argument list (never through a shell)."""
    exe = shutil.which("docker")
    if exe is None:
        raise SandboxError("Docker is not installed or not on PATH. Install Docker Desktop and try again.")
    cmd = [exe, "compose", "-f", str(SANDBOX / "docker-compose.yml"), *args]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def http_json(path: str, timeout: float = 2.0) -> tuple[int, dict | None]:
    """GET a JSON endpoint on orders-api. Returns (status, body); status 0 means unreachable."""
    try:
        with urllib.request.urlopen(API + path, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except ValueError:
            return e.code, None
    except (OSError, ValueError):
        return 0, None


def container_states() -> dict[str, str]:
    """Service name -> state ("running", "exited", ...) for every sandbox container, stopped ones included."""
    out = compose("ps", "-a", "--format", "json", timeout=30).stdout
    states = {}
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        rows = json.loads(line)
        for row in rows if isinstance(rows, list) else [rows]:
            states[row["Service"]] = row["State"]
    return states


def reset_state() -> None:
    CONFIG.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    for name, text in {
        "app.env": GOOD_ENV,
        "last_good.env": GOOD_ENV,
        "flags.json": json.dumps({"payments_degraded": "off"}),
        "payments_delay": "0",
    }.items():
        (CONFIG / name).write_text(text, encoding="utf-8", newline="\n")
    for f in LOGS.glob("app.log.*"):
        f.unlink()
    PAGER.unlink(missing_ok=True)


def wait_healthy(timeout: float = 90) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if http_json("/health")[0] == 200:
            return True
        time.sleep(1)
    return False


def up() -> None:
    reset_state()
    r = compose("up", "-d", "--force-recreate", timeout=300)
    if r.returncode != 0:
        raise SandboxError(r.stderr.strip())
    if not wait_healthy():
        raise SandboxError("orders-api did not become healthy within 90 s; see `docker compose logs`.")


def down() -> None:
    compose("down", timeout=120)


# --- incidents ---------------------------------------------------------------------------------------------------


def _bad_deploy() -> None:
    (CONFIG / "app.env").write_text(BAD_ENV, encoding="utf-8", newline="\n")
    compose("restart", "orders-api")


def _disk_full() -> None:
    chunk = b"x" * 1023 + b"\n"
    per_file = int(LOG_QUOTA_BYTES * 0.95 / 4)
    for i in range(1, 5):
        with (LOGS / f"app.log.{i}").open("wb") as f:
            for _ in range(per_file // len(chunk)):
                f.write(chunk)


CHAOS = {
    "service-down": ("Kill the orders-api container (incident 1).", lambda: compose("kill", "orders-api")),
    "redis-down": ("Stop redis (incident 4).", lambda: compose("stop", "redis")),
    "bad-deploy": ("Deploy a config with the wrong redis host (incident 2).", _bad_deploy),
    "disk-full": ("Fill the log volume with rotated logs to 95% (incident 3).", _disk_full),
    "payments-slow": (
        "Make the payment provider answer after 5 s (incident 5).",
        lambda: (CONFIG / "payments_delay").write_text("5"),
    ),
}


def chaos(name: str) -> str:
    if name not in CHAOS:
        raise SandboxError(f"Unknown incident {name!r}. Known: {', '.join(CHAOS)}")
    description, action = CHAOS[name]
    action()
    return description
