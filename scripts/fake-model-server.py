"""Minimal OpenAI-compatible server for deterministic dashboard smoke tests."""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

PROGRAM = (
    "```python\n"
    "import cadquery as cq\n"
    "result = cq.Workplane('XY').box(20, 20, 20)\n"
    "```"
)


class Handler(BaseHTTPRequestHandler):
    def _json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/v1/models":
            self._json(200, {"data": [{"id": "fake-cad-model"}]})
            return
        self._json(404, {"error": {"message": "not found"}})

    def do_POST(self) -> None:
        if self.path != "/v1/chat/completions":
            self._json(404, {"error": {"message": "not found"}})
            return
        length = int(self.headers.get("Content-Length", "0"))
        self.rfile.read(length)
        self._json(
            200,
            {
                "choices": [
                    {
                        "message": {"role": "assistant", "content": PROGRAM},
                        "finish_reason": "stop",
                    }
                ]
            },
        )

    def log_message(self, format: str, *args) -> None:
        return


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8768)
    args = parser.parse_args()
    HTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
