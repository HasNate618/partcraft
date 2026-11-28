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


def session_name(messages):
    latest = next(
        (
            message.get("content", "")
            for message in reversed(messages)
            if message.get("role") == "user"
        ),
        "",
    )
    lowered = latest.lower()
    if "bottle" in lowered:
        return "Water bottle with lid"
    if "cube" in lowered:
        return "20 mm cube"
    return "Test part"


def send_sse(handler, pieces):
    body = "".join(
        "data: " + json.dumps({"choices": [{"delta": {"content": piece}}]}) + "\n\n"
        for piece in pieces
    ) + "data: [DONE]\n\n"
    encoded = body.encode()
    handler.send_response(200)
    handler.send_header("Content-Type", "text/event-stream")
    handler.send_header("Cache-Control", "no-cache")
    handler.send_header("Content-Length", str(len(encoded)))
    handler.end_headers()
    handler.wfile.write(encoded)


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
        naming = any(
            isinstance(message, dict)
            and message.get("role") == "system"
            and isinstance(message.get("content"), str)
            and message["content"].startswith("Name the CAD part described by the user.")
            for message in messages
        )
        if naming:
            self._json(
                200,
                {
                    "choices": [
                        {
                            "message": {"role": "assistant", "content": session_name(messages)},
                            "finish_reason": "stop",
                        }
                    ]
                },
            )
            return
        if payload.get("stream") is True and not failed:
            pieces = [PROGRAM[index:index + 24] for index in range(0, len(PROGRAM), 24)]
            send_sse(self, pieces)
            return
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
