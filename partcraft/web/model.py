"""OpenAI-compatible client for the local model server."""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from typing import Any

import httpx

SYSTEM_PROMPT = """You generate CadQuery Python programs for PartCraft.
Return exactly one fenced python code block and no surrounding prose.
The program must import cadquery as cq and assign its final Workplane or Shape to `result`.
Use millimetres. Do not invent printability or measurement claims.
"""

NAME_SYSTEM_PROMPT = """Name the CAD part described by the user.
Return only a short plain-text part name, two to eight words, with no punctuation or code.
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
        api_key: str | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.model = model
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else None
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=timeout_s,
            headers=headers,
            transport=transport,
        )

    def close(self) -> None:
        self._client.close()

    def list_models(self) -> list[str]:
        try:
            response = self._client.get("/models")
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict) or not isinstance(data.get("data"), list):
                raise ValueError("invalid models response")
            models = {
                item["id"]
                for item in data["data"]
                if isinstance(item, dict)
                and isinstance(item.get("id"), str)
                and item["id"].strip()
            }
            if not models:
                raise ValueError("empty models response")
            return sorted(models)
        except (httpx.HTTPError, ValueError, TypeError) as exc:
            raise ModelError(
                "model_list_unavailable", "could not load models from the endpoint"
            ) from exc

    def health(self) -> bool:
        try:
            return self.model in self.list_models()
        except ModelError:
            return False

    def generate_stream(
        self,
        messages: Iterable[dict[str, str]],
        feedback: dict[str, Any] | None = None,
    ) -> Iterator[str]:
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
            with self._client.stream(
                "POST",
                "/chat/completions",
                json={
                    "model": self.model,
                    "messages": payload_messages,
                    "temperature": 0.2,
                    "max_tokens": 16384,
                    "stream": True,
                },
            ) as response:
                response.raise_for_status()
                if "text/event-stream" not in response.headers.get("content-type", ""):
                    response.read()
                    data = response.json()
                    content = self._assistant_content(data)
                    if not isinstance(content, str) or not content.strip():
                        raise ModelError(
                            "model_empty_response", "model returned no assistant content"
                        )
                    yield content
                    return

                yielded = False
                finish_reason = None
                for line in response.iter_lines():
                    if not line.startswith("data:"):
                        continue
                    raw = line[5:].strip()
                    if raw == "[DONE]":
                        break
                    try:
                        chunk = json.loads(raw)
                        choices = chunk["choices"]
                        if not isinstance(choices, list) or not choices:
                            raise TypeError("choices must be a non-empty list")
                        choice = choices[0]
                        delta = choice["delta"]
                        if not isinstance(delta, dict):
                            raise TypeError("delta must be an object")
                    except (ValueError, KeyError, IndexError, TypeError) as exc:
                        raise ModelError(
                            "model_invalid_response",
                            "model returned an invalid streaming response",
                        ) from exc
                    finish_reason = choice.get("finish_reason") or finish_reason
                    content = delta.get("content")
                    if isinstance(content, str) and content:
                        yielded = True
                        yield content
                if not yielded:
                    message = (
                        "model exhausted its completion token budget before returning "
                        "assistant content"
                        if finish_reason == "length"
                        else "model returned no assistant content"
                    )
                    raise ModelError("model_empty_response", message)
        except httpx.HTTPError as exc:
            raise ModelError("model_unavailable", str(exc)) from exc

    def name_session(self, messages: list[dict[str, str]]) -> str | None:
        try:
            response = self._client.post(
                "/chat/completions",
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": NAME_SYSTEM_PROMPT},
                        *[dict(message) for message in messages],
                    ],
                    "temperature": 0.1,
                    "max_tokens": 64,
                    "stream": False,
                },
            )
            response.raise_for_status()
            content = self._assistant_content(response.json())
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
            return None
        if not isinstance(content, str):
            return None
        title = " ".join(content.strip().split())
        if not title or len(title) > 60 or "```" in title:
            return None
        return title

    @staticmethod
    def _assistant_content(data: Any) -> Any:
        choices = data["choices"]
        if not isinstance(choices, list) or not choices:
            raise TypeError("choices must be a non-empty list")
        message = choices[0]["message"]
        if not isinstance(message, dict):
            raise TypeError("message must be an object")
        return message.get("content")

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
                    "max_tokens": 16384,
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
            finish_reason = choices[0].get("finish_reason")
            if not isinstance(message, dict):
                raise TypeError("message must be an object")
            content = message.get("content")
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ModelError(
                "model_invalid_response", "model returned an invalid response"
            ) from exc
        if not isinstance(content, str) or not content.strip():
            if finish_reason == "length":
                raise ModelError(
                    "model_empty_response",
                    "model exhausted its completion token budget before returning "
                    "assistant content",
                )
            raise ModelError("model_empty_response", "model returned no assistant content")
        return content
