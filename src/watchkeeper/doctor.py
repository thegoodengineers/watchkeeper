"""Preflight for anyone trying Watchkeeper: checks everything the demo needs, before you start it.

    python -m watchkeeper doctor

Prints one row per check (PASS, WARN or FAIL) and exits non-zero if anything the no-key demo needs is missing.
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys

from watchkeeper import sandbox
from watchkeeper.policy import PolicyIntegrityError, load_policy


def _run(cmd: list[str]) -> subprocess.CompletedProcess | None:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None


def checks() -> list[tuple[str, str, str]]:
    rows = []
    ok = sys.version_info >= (3, 11)
    rows.append(("Python 3.11 or newer", "PASS" if ok else "FAIL", sys.version.split()[0]))
    docker = shutil.which("docker")
    rows.append(("docker on PATH", "PASS" if docker else "FAIL", docker or "install Docker Desktop or Docker Engine"))
    if docker:
        info = _run([docker, "info", "--format", "{{.ServerVersion}}"])
        up = info is not None and info.returncode == 0
        rows.append(("Docker daemon running", "PASS" if up else "FAIL",
                     f"server {info.stdout.strip()}" if up else "start Docker Desktop (or the daemon) and retry"))
        comp = _run([docker, "compose", "version", "--short"])
        cok = comp is not None and comp.returncode == 0
        rows.append(("Docker Compose v2", "PASS" if cok else "FAIL", comp.stdout.strip() if cok else "docker compose not found"))
    with socket.socket() as s:
        busy = s.connect_ex(("127.0.0.1", 18080)) == 0
    ours = busy and sandbox.http_json("/health")[0] in (200, 503)
    rows.append(("Port 18080 free for the sandbox", "PASS" if not busy or ours else "FAIL",
                 "in use by Watchkeeper's own sandbox" if ours else ("in use by something else" if busy else "free")))
    try:
        p = load_policy()
        rows.append(("Policy files match their pins", "PASS", f"{len(p.orders)} standing orders"))
    except PolicyIntegrityError as exc:
        rows.append(("Policy files match their pins", "FAIL", str(exc)[:80]))
    rows.append(("Kill switch", "WARN" if sandbox.KILL_FILE.exists() else "PASS",
                 "SET: clear it with `python -m watchkeeper kill --clear`" if sandbox.KILL_FILE.exists() else "armed"))
    env_file = sandbox.REPO / ".env"
    values = {}
    if env_file.is_file():  # only checks that values are present; never prints them
        for line in env_file.read_text(encoding="utf-8").splitlines():
            name, sep, value = line.partition("=")
            if sep and not name.lstrip().startswith("#"):
                values[name.strip()] = value.strip()
    keyed = any(v for k, v in values.items() if k.endswith("_API_KEY")) or any(
        os.environ.get(k) for k in os.environ if k.endswith("_API_KEY"))
    model = os.environ.get("WATCHKEEPER_MODEL") or values.get("WATCHKEEPER_MODEL")
    rows.append(("Live mode configured (optional)", "PASS" if keyed and model else "WARN",
                 "API key and model set in .env" if keyed and model
                 else "not set: the no-key demo works; `--live` needs a key and WATCHKEEPER_MODEL in .env"))
    return rows


def run() -> int:
    rows = checks()
    width = max(len(r[0]) for r in rows)
    for name, status, detail in rows:
        print(f"{status:4}  {name.ljust(width)}  {detail}")
    failed = [r for r in rows if r[1] == "FAIL"]
    print("\nReady: try `python -m watchkeeper demo bad-deploy`." if not failed
          else f"\n{len(failed)} check(s) failed; fix them before the demo.")
    return 1 if failed else 0
