#!/usr/bin/env python3
"""A tiny stand-in for the shop, used until the real services exist in Phase 2.

Endpoints: /  /health  /slow
"""

import argparse
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class ShopHandler(BaseHTTPRequestHandler):
    healthy = True

    def do_GET(self):  # the name is required by BaseHTTPRequestHandler
        started = time.monotonic()
        if self.path == "/slow":
            time.sleep(2)
        if self.path not in ("/", "/health", "/slow"):
            status, body = 404, {"error": "not found"}
        elif not self.healthy:
            status, body = 503, {"status": "unhealthy"}
        else:
            status, body = 200, {"status": "ok", "service": "shop-stub"}

        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

        duration_ms = round((time.monotonic() - started) * 1000)
        record = {"path": self.path, "status": status, "duration_ms": duration_ms}
        print(json.dumps(record), flush=True)

    def log_message(self, *args):
        """Turn off the default text log; we print JSON instead."""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--unhealthy", action="store_true", help="always answer 503")
    args = parser.parse_args()

    ShopHandler.healthy = not args.unhealthy
    try:
        # 127.0.0.1 means only this machine can connect.
        server = ThreadingHTTPServer(("127.0.0.1", args.port), ShopHandler)
    except OSError as error:
        sys.exit(f"Cannot listen on port {args.port}: {error.strerror}")
    print(f"Listening on http://127.0.0.1:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped")


if __name__ == "__main__":
    main()
