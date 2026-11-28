"""orders-api: the small service Watchkeeper keeps alive. Standard library only, runs in python:3.12-slim.

It reads its config once at start (so a bad config "deploy" needs a restart to take effect, like real services),
checks out a synthetic order every second (redis ping + payment call) and exposes /health and /metrics.
POST /probe-order stores one test order in redis (with a TTL) so Watchkeeper can check orders really land.
Feature flags in /config/flags.json are read live, so the payments circuit breaker works without a restart.
"""

import json
import os
import socket
import threading
import time
import urllib.request
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

CONFIG = Path("/config")
LOG_DIR = Path("/var/log/app")
LOG_FILE = LOG_DIR / "app.log"
LOG_QUOTA_BYTES = 20 * 1024 * 1024  # the log volume is "20 MB"; disk_used_pct is measured against this


def read_env(path: Path) -> dict:
    out = {}
    for line in path.read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, _, v = line.partition("=")
            out[k.strip()] = v.strip()
    return out


ENV = read_env(CONFIG / "app.env")
REDIS_HOST = ENV.get("REDIS_HOST", "redis")
PAYMENTS_URL = ENV.get("PAYMENTS_URL", "http://payments-mock:8081/pay")
CONFIG_VERSION = ENV.get("CONFIG_VERSION", "unknown")
ORDER_PREFIX = ENV.get("ORDER_PREFIX", "")  # where orders are stored; a wrong value loses them silently

LEAKED = []  # incident 6: a cache that never evicts, switched on by /config/leak

requests = deque(maxlen=60)  # (ok: bool, latency_ms: float) for the redis-backed order path
checkouts = deque(maxlen=30)  # ok: bool for the payment step
lock = threading.Lock()


def log(level: str, msg: str) -> None:
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {level} {msg}"
    print(line, flush=True)
    try:
        with LOG_FILE.open("a") as f:
            f.write(line + "\n")
    except OSError:
        pass  # a full or missing log volume must not kill the service


def redis_ping() -> None:
    with socket.create_connection((REDIS_HOST, 6379), timeout=1) as s:
        s.sendall(b"PING\r\n")
        if not s.recv(16).startswith(b"+PONG"):
            raise ConnectionError("unexpected redis reply")


def redis_set(key: str, value: str, ttl_s: int = 3600) -> None:
    parts = ["SET", key, value, "EX", str(ttl_s)]  # probe orders expire, so checks never pile up data
    cmd = f"*{len(parts)}\r\n" + "".join(f"${len(p)}\r\n{p}\r\n" for p in parts)
    with socket.create_connection((REDIS_HOST, 6379), timeout=1) as s:
        s.sendall(cmd.encode())
        if not s.recv(16).startswith(b"+OK"):
            raise ConnectionError("redis refused the write")


def payments_degraded() -> bool:
    try:
        return json.loads((CONFIG / "flags.json").read_text()).get("payments_degraded") == "on"
    except (OSError, ValueError):
        return False


def synthetic_traffic() -> None:
    while True:
        start = time.monotonic()
        try:
            redis_ping()
            ok = True
        except OSError as exc:
            ok = False
            log("ERROR", f"order lookup failed: cannot reach redis at {REDIS_HOST}:6379 ({exc.__class__.__name__})")
        latency = (time.monotonic() - start) * 1000
        paid = True
        if ok and not payments_degraded():
            try:
                urllib.request.urlopen(PAYMENTS_URL, timeout=1).read()
            except OSError as exc:
                paid = False
                log("ERROR", f"checkout failed: payment call timed out or failed ({exc.__class__.__name__})")
        with lock:
            requests.append((ok, latency))
            if ok:
                checkouts.append(paid)
        if ok and paid:
            log("INFO", "order ok")
        time.sleep(1)


def leak_loop() -> None:
    while True:
        if (CONFIG / "leak").exists() and len(LEAKED) < 75:  # capped at 600 MB so a test never hurts the host
            LEAKED.append(b"x" * (8 * 1024 * 1024))  # 8 MB a second, touched so it counts as resident
        time.sleep(1)


def metrics() -> dict:
    with lock:
        reqs, chks = list(requests), list(checkouts)
    lat = sorted(l for _, l in reqs) or [0.0]
    used = sum(f.stat().st_size for f in LOG_DIR.glob("app.log*") if f.is_file())
    rss_kb = next(
        (int(l.split()[1]) for l in Path("/proc/self/status").read_text().splitlines() if l.startswith("VmRSS")), 0
    )
    return {
        "http_5xx_rate": round(sum(1 for ok, _ in reqs if not ok) / len(reqs), 3) if reqs else 0.0,
        "latency_p95_ms": round(lat[int(0.95 * (len(lat) - 1))], 1),
        "checkout_error_rate": round(sum(1 for p in chks if not p) / len(chks), 3) if chks else 0.0,
        "memory_rss_mb": round(rss_kb / 1024, 1),
        "disk_used_pct": round(100 * used / LOG_QUOTA_BYTES, 1),
        "payments_degraded": payments_degraded(),
        "config_version": CONFIG_VERSION,
        "samples": len(reqs),
    }


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):  # noqa: N802 (stdlib name)
        if self.path == "/health":
            try:
                redis_ping()
                self._send(200, {"status": "ok", "config_version": CONFIG_VERSION})
            except OSError as exc:
                self._send(503, {"status": "degraded", "error": f"redis unreachable at {REDIS_HOST}: {exc}"})
        elif self.path == "/metrics":
            if (CONFIG / "garbage").exists():  # incident 14: a broken exporter
                self._send(200, {**metrics(), "http_5xx_rate": "n/a", "disk_used_pct": 9999,
                                 "memory_rss_mb": -5, "checkout_error_rate": float("nan")})
            else:
                self._send(200, metrics())
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):  # noqa: N802 (stdlib name)
        if self.path != "/probe-order":
            return self._send(404, {"error": "not found"})
        order = os.urandom(4).hex()
        key = f"{ORDER_PREFIX}order:{order}"
        try:
            redis_set(key, "probe")
        except OSError as exc:
            log("ERROR", f"probe order {order} not stored: {exc.__class__.__name__}")
            return self._send(503, {"ok": False, "error": f"order store unreachable: {exc}"})
        log("INFO", f"probe order {order} stored at redis key {key}")
        self._send(200, {"ok": True, "order": order})

    def log_message(self, *args):  # keep stdout for the app log only
        pass


if __name__ == "__main__":
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log("INFO", f"orders-api starting, config {CONFIG_VERSION}, redis {REDIS_HOST}, order key prefix {ORDER_PREFIX!r}")
    threading.Thread(target=synthetic_traffic, daemon=True).start()
    threading.Thread(target=leak_loop, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
