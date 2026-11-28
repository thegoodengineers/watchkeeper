"""payments-mock: a fake payment provider. Its delay comes from /config/payments_delay, so chaos can slow it down."""

import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DELAY_FILE = Path("/config/payments_delay")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 (stdlib name)
        try:
            delay = float(DELAY_FILE.read_text().strip() or 0)
        except (OSError, ValueError):
            delay = 0.0
        time.sleep(min(delay, 30))
        body = b'{"ok": true}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("payments-mock listening on 8081", flush=True)
    ThreadingHTTPServer(("0.0.0.0", 8081), Handler).serve_forever()
