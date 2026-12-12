"""OpenAI-compatible client for the local model server."""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from typing import Any

import httpx

from partcraft.agent_loop import TOOL_SPECS
from partcraft.prompts import CAD_SYSTEM_PROMPT, CAD_SYSTEM_PROMPT_SHA256

# The CAD model's system prompt is the training prompt, verbatim (spec I4). The old four-line
# stub here meant the shipped app asked the fine-tuned model a different question from the one
# it was trained and evaluated on; the alias keeps the old import name from hiding that.
SYSTEM_PROMPT = CAD_SYSTEM_PROMPT
SYSTEM_PROMPT_SHA256 = CAD_SYSTEM_PROMPT_SHA256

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
        self._context_tokens: int | None = None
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

    def model_context_tokens(self) -> int | None:
        """The served context-window size for this model, if the server reports one.

        llama.cpp exposes it as ``meta.n_ctx`` on the ``/models`` entry; other
        OpenAI-compatible servers may use ``context_length``/``n_ctx`` at the top level.
        Cached after the first successful lookup; failures simply retry next call.
        """
        if self._context_tokens is not None:
            return self._context_tokens
        try:
            response = self._client.get("/models")
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict) or not isinstance(data.get("data"), list):
                return None
            for item in data["data"]:
                if not isinstance(item, dict) or item.get("id") != self.model:
                    continue
                candidates: list[Any] = [item.get("context_length"), item.get("n_ctx")]
                meta = item.get("meta")
                if isinstance(meta, dict):
                    candidates.append(meta.get("n_ctx"))
                for value in candidates:
                    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
                        self._context_tokens = value
                        return value
                return None
        except (httpx.HTTPError, ValueError, TypeError):
            return None
        return None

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

    def agent_stream(
        self,
        messages: Iterable[dict[str, Any]],
        *,
        reasoning_effort: str | None = None,
        max_tokens: int = 16384,
    ) -> Iterator[dict[str, Any]]:
        """One CAD-agent turn exactly as trained: build/edit tools and I5 sampling.

        The v2 fine-tune was trained on carried ``build``/``edit`` tool conversations under
        ``CAD_SYSTEM_PROMPT`` with native thinking traces, so the app's CAD turn offers those
        tools (``agent_loop.TOOL_SPECS``) and no fenced-block contract. ``reasoning_effort``
        is the caller-selected level (off/low/medium/high) passed through to the server;
        ``None`` keeps the server/model default. Sampling stays I5-shaped because greedy
        decoding is explicitly wrong for this model family.
        """
        yield from self.chat_stream(
            messages,
            tools=TOOL_SPECS,
            temperature=0.6,
            top_p=0.95,
            top_k=20,
            max_tokens=max_tokens,
            reasoning_effort=reasoning_effort,
        )

    def chat_stream(
        self,
        messages: Iterable[dict[str, Any]],
        *,
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.2,
        max_tokens: int = 4096,
        top_p: float | None = None,
        top_k: int | None = None,
        reasoning_effort: str | None = None,
    ) -> Iterator[dict[str, Any]]:
        """Stream one chat turn, returning prose deltas and any assembled tool calls.

        Yields ``{"type": "delta", "content": str}`` while the model talks (and
        ``{"type": "reasoning", ...}`` for native thinking deltas, which the training rows
        carry as ``reasoning_content``), then exactly one final event carrying any assembled
        tool calls. Tool calls may arrive as OpenAI-native fragments across chunks, or already
        complete in a plain JSON response.
        """
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [dict(message) for message in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
            # Ask for the usage block (llama.cpp sends it as a final empty-choices chunk)
            # so the dashboard can show real token/context counts instead of estimates.
            "stream_options": {"include_usage": True},
        }
        if top_p is not None:
            payload["top_p"] = top_p
        if top_k is not None:
            payload["top_k"] = top_k
        if reasoning_effort:
            # Caller-selected level (off/low/medium/high) passed through as-is; servers
            # whose template honors reasoning_effort apply it, others ignore it.
            payload["reasoning_effort"] = reasoning_effort
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        try:
            with self._client.stream("POST", "/chat/completions", json=payload) as response:
                response.raise_for_status()
                if "text/event-stream" not in response.headers.get("content-type", ""):
                    response.read()
                    data = response.json()
                    message = self._assistant_message(data)
                    usage = data.get("usage") if isinstance(data, dict) else None
                    raw_choices = data.get("choices") if isinstance(data, dict) else None
                    finish_reason = (
                        raw_choices[0].get("finish_reason")
                        if isinstance(raw_choices, list)
                        and raw_choices
                        and isinstance(raw_choices[0], dict)
                        else None
                    )
                    content = message.get("content")
                    text = content if isinstance(content, str) else ""
                    reasoning = message.get("reasoning_content") or message.get("reasoning") or ""
                    calls = self._normalize_tool_calls(message.get("tool_calls"))
                    if not text.strip() and not calls and not str(reasoning).strip():
                        raise ModelError(
                            "model_empty_response", "model returned no assistant content"
                        )
                    yield {
                        "type": "final",
                        "content": text,
                        "reasoning_content": str(reasoning),
                        "tool_calls": calls,
                        "usage": usage if isinstance(usage, dict) else None,
                        "finish_reason": finish_reason,
                    }
                    return

                parts: list[str] = []
                reasoning_parts: list[str] = []
                calls: dict[int, dict[str, str]] = {}
                usage: dict | None = None
                finish_reason: str | None = None
                for line in response.iter_lines():
                    if not line.startswith("data:"):
                        continue
                    raw = line[5:].strip()
                    if raw == "[DONE]":
                        break
                    try:
                        chunk = json.loads(raw)
                        if isinstance(chunk.get("usage"), dict):
                            usage = chunk["usage"]
                        choices = chunk["choices"]
                        if not isinstance(choices, list):
                            raise TypeError("choices must be a list")
                        if not choices:
                            # The include_usage terminator chunk: usage recorded above.
                            continue
                        delta = choices[0]["delta"]
                        if not isinstance(delta, dict):
                            raise TypeError("delta must be an object")
                        if isinstance(choices[0].get("finish_reason"), str):
                            finish_reason = choices[0]["finish_reason"]
                    except (ValueError, KeyError, IndexError, TypeError) as exc:
                        raise ModelError(
                            "model_invalid_response",
                            "model returned an invalid streaming response",
                        ) from exc
                    reasoning_delta = delta.get("reasoning_content") or delta.get("reasoning")
                    if isinstance(reasoning_delta, str) and reasoning_delta:
                        reasoning_parts.append(reasoning_delta)
                        yield {"type": "reasoning", "content": reasoning_delta}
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
                reasoning_text = "".join(reasoning_parts)
                if not text.strip() and not final_calls and not reasoning_text.strip():
                    raise ModelError("model_empty_response", "model returned no assistant content")
                yield {
                    "type": "final",
                    "content": text,
                    "reasoning_content": reasoning_text,
                    "tool_calls": final_calls,
                    "usage": usage,
                    "finish_reason": finish_reason,
                }
        except ModelError:
            raise
        except httpx.HTTPError as exc:
            raise ModelError("model_unavailable", str(exc)) from exc
        except (TypeError, ValueError, KeyError, IndexError) as exc:
            raise ModelError(
                "model_invalid_response", "model returned an invalid response"
            ) from exc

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
