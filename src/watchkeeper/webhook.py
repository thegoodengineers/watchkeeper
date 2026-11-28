"""Alert webhooks in, pages out: how Watchkeeper plugs into a real alerting setup.

    python -m watchkeeper serve --port 9093     # accepts Alertmanager-style webhooks on 127.0.0.1:9093/alert

An incoming alert is never trusted by itself: Watchkeeper re-checks it against its own probes before doing anything
(agent.handle starts with that re-check), so a forged or stale webhook cannot trigger a change. Annotations are
treated as untrusted text. Optional shared secret: set WATCHKEEPER_WEBHOOK_TOKEN and send it as X-Watchkeeper-Token.
"""

from __future__ import annotations

import hmac
import json
import os
import queue
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from watchkeeper.watcher import Alert

MAX_BODY = 64 * 1024
LOOPBACK = frozenset({"127.0.0.1", "localhost", "::1", "[::1]"})


class Refused(Exception):
    """The server will not start like this (for example: reachable from the network with no token)."""


def parse_alertmanager(payload: dict) -> list[Alert]:
    """Firing alerts from an Alertmanager webhook body. The target comes from the service, path or target label."""
    alerts = []
    for a in payload.get("alerts", []) if isinstance(payload, dict) else []:
        if not isinstance(a, dict) or a.get("status", "firing") != "firing":
            continue
        labels = a.get("labels") if isinstance(a.get("labels"), dict) else {}
        annotations = a.get("annotations") if isinstance(a.get("annotations"), dict) else {}
        name = str(labels.get("alertname", "")).strip()
        target = str(labels.get("service") or labels.get("path") or labels.get("target") or "").strip()
        if not name or not target or len(name) > 100 or len(target) > 200:
            continue
        summary = str(annotations.get("summary") or annotations.get("description") or "")[:2000]
        alerts.append(Alert(name, target, f"(from webhook) {summary}".strip(), source="webhook"))
    return alerts


def make_handler(inbox: "queue.Queue[Alert]", token: str | None, loopback: bool = True):
    class Handler(BaseHTTPRequestHandler):
        def _reply(self, code: int, body: dict) -> None:
            data = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):  # noqa: N802 (stdlib name)
            if self.path.rstrip("/") != "/alert":
                return self._reply(404, {"error": "POST alerts to /alert"})
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = -1
            if length <= 0 or length > MAX_BODY:
                self.close_connection = True  # do not read an oversized body; just refuse and close
                return self._reply(413, {"error": f"body must be 1 to {MAX_BODY} bytes"})
            body = self.rfile.read(length)  # read before any refusal, so the client is never cut off mid-send
            # A web page the on-call engineer has open can POST to localhost too. Alertmanager sends JSON and no
            # Origin; a browser cannot send JSON cross-site without a CORS preflight, which this server never answers.
            if self.headers.get("Origin"):
                return self._reply(403, {"error": "browser requests are refused"})
            host = (self.headers.get("Host") or "").strip().lower()
            name = host.rsplit(":", 1)[0] if host.count(":") == 1 or "]:" in host else host
            if loopback and name not in LOOPBACK:  # DNS rebinding: a page whose name points at 127.0.0.1
                return self._reply(403, {"error": "Host must be localhost"})
            if not (self.headers.get("Content-Type") or "").lower().startswith("application/json"):
                return self._reply(415, {"error": "Content-Type must be application/json"})
            if token and not hmac.compare_digest(self.headers.get("X-Watchkeeper-Token", ""), token):
                return self._reply(401, {"error": "bad or missing X-Watchkeeper-Token"})
            try:
                payload = json.loads(body)
            except (ValueError, UnicodeDecodeError):
                return self._reply(400, {"error": "body is not JSON"})
            alerts = parse_alertmanager(payload)
            for a in alerts:
                inbox.put(a)
            return self._reply(202, {"accepted": len(alerts)})

        def log_message(self, *args):
            pass

    return Handler


def serve(handle_alert, host: str = "127.0.0.1", port: int = 9093) -> ThreadingHTTPServer:
    """Start the webhook server and a single worker that hands alerts to `handle_alert` one at a time."""
    inbox: "queue.Queue[Alert]" = queue.Queue()
    token = os.environ.get("WATCHKEEPER_WEBHOOK_TOKEN") or None
    loopback = host in LOOPBACK
    if not loopback and not token:
        raise Refused(f"refusing to listen on {host} without a token: set WATCHKEEPER_WEBHOOK_TOKEN, or bind to "
                      "127.0.0.1 (the default)")
    server = ThreadingHTTPServer((host, port), make_handler(inbox, token, loopback))

    cooldown: dict[tuple[str, str], float] = {}  # like `run`: do not handle the same alert again straight away

    def worker() -> None:
        while True:
            alert = inbox.get()
            key = (alert.alert, alert.target)
            try:
                if time.monotonic() >= cooldown.get(key, 0):
                    result = handle_alert(alert) or {}
                    cooldown[key] = time.monotonic() + (60 if result.get("outcome") == "fixed" else 600)
            finally:
                inbox.task_done()

    threading.Thread(target=worker, daemon=True).start()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
