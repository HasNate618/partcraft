"""OpenAI-compatible fake model with a deterministic empty-response failure mode."""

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
FAILURE_MARKER = "[fake-model-failure]"


class Handler(BaseHTTPRequestHandler):
    failure_marker = FAILURE_MARKER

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
        try:
            payload = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._json(400, {"error": {"message": "invalid JSON request"}})
            return
        messages = payload.get("messages", []) if isinstance(payload, dict) else []
        if not isinstance(messages, list):
            messages = []
        failed = bool(self.failure_marker) and any(
            isinstance(message, dict)
            and isinstance(message.get("content"), str)
            and self.failure_marker in message["content"]
            for message in messages
        )
        self._json(
            200,
            {
                "choices": [
                    {
                        "message": {"role": "assistant", "content": "" if failed else PROGRAM},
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
    parser.add_argument(
        "--failure-marker",
        default=FAILURE_MARKER,
        help="return an empty assistant message when a request contains this marker",
    )
    args = parser.parse_args()
    Handler.failure_marker = args.failure_marker
    HTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
