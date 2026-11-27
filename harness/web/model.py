"""OpenAI-compatible client for the local model server."""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any

import httpx

SYSTEM_PROMPT = """You generate CadQuery Python programs for Stark.
Return exactly one fenced python code block and no surrounding prose.
The program must import cadquery as cq and assign its final Workplane or Shape to `result`.
Use millimetres. Do not invent printability or measurement claims.
"""


class ModelError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class OpenAIModelClient:
    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        timeout_s: float = 180,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.model = model
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=timeout_s,
            transport=transport,
        )

    def close(self) -> None:
        self._client.close()

    def health(self) -> bool:
        try:
            response = self._client.get("/models")
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict) or not isinstance(data.get("data"), list):
                return False
            return any(
                isinstance(item, dict) and item.get("id") == self.model
                for item in data["data"]
            )
        except (httpx.HTTPError, ValueError, TypeError):
            return False

    def generate(
        self,
        messages: Iterable[dict[str, str]],
        feedback: dict[str, Any] | None = None,
    ) -> str:
        payload_messages: list[dict[str, str]] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            *[dict(message) for message in messages],
        ]
        if feedback is not None:
            payload_messages.append(
                {
                    "role": "user",
                    "content": (
                        "The previous CadQuery attempt failed. Fix the program using "
                        "this typed harness feedback:\n"
                        f"{json.dumps(feedback, sort_keys=True)}"
                    ),
                }
            )

        try:
            response = self._client.post(
                "/chat/completions",
                json={
                    "model": self.model,
                    "messages": payload_messages,
                    "temperature": 0.2,
                    "max_tokens": 4096,
                    "stream": False,
                },
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ModelError("model_unavailable", str(exc)) from exc

        try:
            choices = response.json()["choices"]
            if not isinstance(choices, list) or not choices:
                raise TypeError("choices must be a non-empty list")
            message = choices[0]["message"]
            if not isinstance(message, dict):
                raise TypeError("message must be an object")
            content = message.get("content")
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ModelError(
                "model_invalid_response", "model returned an invalid response"
            ) from exc
        if not isinstance(content, str) or not content.strip():
            raise ModelError("model_empty_response", "model returned no assistant content")
        return content
