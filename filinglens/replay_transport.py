"""Authenticated loopback HTTP source simulator; no external provider connection."""

from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import secrets
import threading
import time

import httpx


class ReplaySource:
    def __enter__(self):
        self.token = secrets.token_urlsafe(32)
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                if self.headers.get("Authorization") != "Bearer " + owner.token:
                    self.send_response(403)
                    self.end_headers()
                    return
                response = deepcopy(owner.response)
                delay = response.get("delay_seconds", 0)
                if isinstance(delay, (int, float)) and 0 < delay <= 5:
                    time.sleep(delay)
                if response.get("status") == 0:
                    self.close_connection = True
                    return
                self.send_response(response.get("status", 500))
                self.send_header("Content-Type", "application/json")
                if "retry_after_seconds" in response:
                    self.send_header(
                        "Retry-After", str(response["retry_after_seconds"])
                    )
                self.end_headers()
                try:
                    self.wfile.write(json.dumps(response.get("record", {})).encode())
                except (BrokenPipeError, ConnectionResetError):
                    pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.thread = threading.Thread(
            target=lambda: self.server.serve_forever(poll_interval=0.05), daemon=True
        )
        self.thread.start()
        return self

    def fetch(self, response, identity):
        self.response = response
        try:
            result = httpx.get(
                f"http://127.0.0.1:{self.server.server_port}/record",
                headers={
                    "Authorization": "Bearer " + self.token,
                    "User-Agent": identity,
                },
                timeout=0.5,
                trust_env=False,
            )
            return {
                "status": result.status_code,
                "record": result.json(),
                "retry_after_seconds": int(result.headers.get("Retry-After", "0")),
            }
        except (httpx.HTTPError, ValueError):
            return {"status": 0}

    def __exit__(self, *args):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=1)
