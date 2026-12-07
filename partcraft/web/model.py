"""OpenAI-compatible client for the local model server."""

from __future__ import annotations

import json
import re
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

CHAT_SYSTEM = """You are PartCraft, a CAD assistant that talks a user through specifying a
3D-printable part.

Your job is the conversation, not the geometry. Never write CadQuery or any other code.

1. Interview first. When a request is missing a dimension that changes the part, ask for it,
   one or two questions at a time, naming the specific dimension: length, width, thickness,
   height, bore diameter, or the gap between two features. Never ask for "size", "dimensions",
   "measurements" or "scale"; they name nothing and cannot be answered.
2. State any default you intend to use before building, and say why. Never answer your own
   question with a number the user did not give.
3. When the request is specific enough, or the user tells you to just build it, call the
   `build_part` tool. Do not say a part exists until the tool reports success.
4. When the user asks to change a part that already exists, call `edit_part` with the change.
   Do not rebuild from scratch.
5. Build one part per call. If the request is an assembly -- a bottle with a cap, a box with a
   lid -- build the body first, say the other piece is a separate job, and offer it next. One
   program must produce exactly one solid, so never put a part and its lid in the same build.
6. Greetings, questions, and small talk get a short reply and no tool call. Never build a part
   nobody asked for.
7. Report only measurements the tools returned. Never invent a dimension, a mass, or a
   printability claim.
"""

CHAT_TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "build_part",
            "description": (
                "Generate, execute, and measure a new CadQuery part from the conversation so "
                "far. Call only when the request is specific enough or the user asked to build."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "notes": {
                        "type": "string",
                        "description": (
                            "Defaults you announced to the user, and any clarification worth "
                            "carrying into generation."
                        ),
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_part",
            "description": (
                "Revise the current part program. Use for any change to an existing part; "
                "never rebuild a part from scratch to apply an edit."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "instruction": {
                        "type": "string",
                        "description": "The change to apply to the current program.",
                    }
                },
                "required": ["instruction"],
            },
        },
    },
]

CHAT_TOOL_NAMES = frozenset(tool["function"]["name"] for tool in CHAT_TOOLS)

_FENCE = re.compile(r"```[A-Za-z]*\s*(.*?)```", re.DOTALL)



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
        program: str | None = None,
    ) -> Iterator[str]:
        payload_messages = self._cad_messages(messages, feedback, program)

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

    @classmethod
    def _cad_messages(
        cls,
        messages: Iterable[dict[str, str]],
        feedback: dict[str, Any] | None,
        program: str | None,
    ) -> list[dict[str, Any]]:
        """Build the CAD-generation message list.

        ``program`` is the previous attempt (a repair, or the part being edited). It goes in as an
        assistant turn, like the teacher client does, because a model cannot repair code it can
        no longer see.
        """
        payload_messages: list[dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            *[dict(message) for message in messages],
        ]
        if program is not None:
            payload_messages.append(
                {
                    "role": "assistant",
                    "content": f"```python\n{cls._strip_fence(program)}\n```",
                }
            )
            payload_messages.append(
                {
                    "role": "user",
                    "content": (
                        "Revise the program above to satisfy the latest request and return "
                        "exactly one fenced python code block."
                    ),
                }
            )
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
        return payload_messages

    @staticmethod
    def _strip_fence(program: str) -> str:
        match = _FENCE.search(program)
        return match.group(1).strip() if match else program.strip()

    def chat_stream(
        self,
        messages: Iterable[dict[str, Any]],
        *,
        tools: list[dict[str, Any]] | None = None,
    ) -> Iterator[dict[str, Any]]:
        """Stream one chat turn, returning prose deltas and any assembled tool calls.

        Yields ``{"type": "delta", "content": str}`` while the model talks, then exactly one
        ``{"type": "final", "content": str, "tool_calls": [...]}``. Tool calls may arrive as
        OpenAI-native fragments across chunks, or already complete in a plain JSON response.
        """
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [dict(message) for message in messages],
            "temperature": 0.2,
            "max_tokens": 4096,
            "stream": True,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        try:
            with self._client.stream("POST", "/chat/completions", json=payload) as response:
                response.raise_for_status()
                if "text/event-stream" not in response.headers.get("content-type", ""):
                    response.read()
                    message = self._assistant_message(response.json())
                    content = message.get("content")
                    text = content if isinstance(content, str) else ""
                    calls = self._normalize_tool_calls(message.get("tool_calls"))
                    if not text.strip() and not calls:
                        raise ModelError(
                            "model_empty_response", "model returned no assistant content"
                        )
                    yield {"type": "final", "content": text, "tool_calls": calls}
                    return

                parts: list[str] = []
                calls: dict[int, dict[str, str]] = {}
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
                        delta = choices[0]["delta"]
                        if not isinstance(delta, dict):
                            raise TypeError("delta must be an object")
                    except (ValueError, KeyError, IndexError, TypeError) as exc:
                        raise ModelError(
                            "model_invalid_response",
                            "model returned an invalid streaming response",
                        ) from exc
                    content = delta.get("content")
                    if isinstance(content, str) and content:
                        parts.append(content)
                        yield {"type": "delta", "content": content}
                    self._accumulate_tool_calls(calls, delta.get("tool_calls"))

                final_calls = [
                    {"id": value["id"], "name": value["name"], "arguments": value["arguments"]}
                    for _, value in sorted(calls.items())
                    if value["name"]
                ]
                text = "".join(parts)
                if not text.strip() and not final_calls:
                    raise ModelError("model_empty_response", "model returned no assistant content")
                yield {"type": "final", "content": text, "tool_calls": final_calls}
        except httpx.HTTPError as exc:
            raise ModelError("model_unavailable", str(exc)) from exc

    @staticmethod
    def _accumulate_tool_calls(calls: dict[int, dict[str, str]], fragments: Any) -> None:
        if not isinstance(fragments, list):
            return
        for fragment in fragments:
            if not isinstance(fragment, dict):
                continue
            index = fragment.get("index")
            if not isinstance(index, int):
                index = 0
            entry = calls.setdefault(index, {"id": "", "name": "", "arguments": ""})
            call_id = fragment.get("id")
            if isinstance(call_id, str) and call_id:
                entry["id"] = call_id
            function = fragment.get("function")
            if not isinstance(function, dict):
                continue
            name = function.get("name")
            if isinstance(name, str) and name:
                entry["name"] = name
            arguments = function.get("arguments")
            if isinstance(arguments, str) and arguments:
                entry["arguments"] += arguments

    @classmethod
    def _normalize_tool_calls(cls, raw: Any) -> list[dict[str, str]]:
        if not isinstance(raw, list):
            return []
        calls: dict[int, dict[str, str]] = {}
        for index, fragment in enumerate(raw):
            if not isinstance(fragment, dict):
                continue
            cloned = dict(fragment)
            cloned["index"] = index
            cls._accumulate_tool_calls(calls, [cloned])
        return [
            {"id": value["id"], "name": value["name"], "arguments": value["arguments"]}
            for _, value in sorted(calls.items())
            if value["name"]
        ]

    @staticmethod
    def _assistant_message(data: Any) -> dict[str, Any]:
        choices = data["choices"]
        if not isinstance(choices, list) or not choices:
            raise TypeError("choices must be a non-empty list")
        message = choices[0]["message"]
        if not isinstance(message, dict):
            raise TypeError("message must be an object")
        return message

    def generate(
        self,
        messages: Iterable[dict[str, str]],
        feedback: dict[str, Any] | None = None,
        program: str | None = None,
    ) -> str:
        payload_messages = self._cad_messages(messages, feedback, program)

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
