import json

import httpx
import pytest

from partcraft.agent_loop import TOOL_SPECS
from partcraft.prompts import CAD_SYSTEM_PROMPT, CAD_SYSTEM_PROMPT_SHA256
from partcraft.web.model import (
    NAME_SYSTEM_PROMPT,
    SYSTEM_PROMPT,
    SYSTEM_PROMPT_SHA256,
    ModelError,
    OpenAIModelClient,
)


def _client(handler):
    return OpenAIModelClient(
        base_url="http://model.test/v1",
        model="test-model",
        timeout_s=5,
        transport=httpx.MockTransport(handler),
    )


def test_api_key_is_sent_as_bearer_token():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json={"data": [{"id": "test-model"}]})

    client = OpenAIModelClient(
        base_url="http://model.test/v1",
        model="test-model",
        api_key="secret-key",
        timeout_s=5,
        transport=httpx.MockTransport(handler),
    )
    assert client.health() is True
    assert requests[0].headers["authorization"] == "Bearer secret-key"
    assert not hasattr(client, "api_key")


def test_list_models_returns_unique_sorted_ids():
    client = _client(
        lambda request: httpx.Response(
            200,
            json={
                "data": [
                    {"id": "z-model"},
                    {"id": "a-model"},
                    {"id": "z-model"},
                    None,
                ]
            },
        )
    )
    assert client.list_models() == ["a-model", "z-model"]


def test_list_models_rejects_malformed_payload():
    client = _client(lambda request: httpx.Response(200, json={"data": None}))
    with pytest.raises(ModelError) as caught:
        client.list_models()
    assert caught.value.code == "model_list_unavailable"


def test_health_and_agent_stream():
    requests = []

    def handler(request):
        requests.append(request)
        if request.method == "GET" and request.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": "test-model"}]})
        if request.method == "POST" and request.url.path == "/v1/chat/completions":
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": "```python\nresult = 1\n```"}}]},
            )
        raise AssertionError(f"unexpected request: {request.method} {request.url.path}")

    client = _client(handler)
    assert client.health() is True
    events = list(
        client.agent_stream(
            [
                {"role": "system", "content": CAD_SYSTEM_PROMPT},
                {"role": "user", "content": "make a part"},
            ]
        )
    )
    assert events[-1]["content"] == "```python\nresult = 1\n```"
    assert [(request.method, request.url.path) for request in requests] == [
        ("GET", "/v1/models"),
        ("POST", "/v1/chat/completions"),
    ]
    payload = json.loads(requests[-1].content)
    # The trained contract (spec I4/I5/A5): canonical prompt, build/edit tools, thinking on.
    assert payload["messages"][0] == {"role": "system", "content": CAD_SYSTEM_PROMPT}
    assert payload["tools"] == TOOL_SPECS
    assert payload["tool_choice"] == "auto"
    assert payload["temperature"] == 0.6
    assert payload["top_p"] == 0.95
    assert payload["top_k"] == 20
    assert payload["max_tokens"] == 16384
    # Thinking is the server/model default: the app must not force it either way.
    assert "chat_template_kwargs" not in payload
    assert payload["stream"] is True
    assert payload["stream_options"] == {"include_usage": True}


def test_web_system_prompt_is_the_training_prompt_verbatim():
    # Spec I4: the app must not quietly substitute its own stub for CAD_SYSTEM_PROMPT.
    assert SYSTEM_PROMPT == CAD_SYSTEM_PROMPT
    assert SYSTEM_PROMPT_SHA256 == CAD_SYSTEM_PROMPT_SHA256
    assert "build_part" not in SYSTEM_PROMPT


@pytest.mark.parametrize("payload", [{"data": [None]}, None, []])
def test_malformed_health_payload_returns_false(payload):
    client = _client(lambda request: httpx.Response(200, json=payload))
    assert client.health() is False


def test_malformed_message_is_a_model_error():
    client = _client(
        lambda request: httpx.Response(200, json={"choices": [{"message": None}]})
    )
    with pytest.raises(ModelError) as caught:
        list(client.chat_stream([{"role": "user", "content": "make a part"}]))
    assert caught.value.code == "model_invalid_response"


def test_empty_content_is_a_model_error():
    client = _client(
        lambda request: httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "length",
                        "message": {"content": ""},
                    }
                ]
            },
        )
    )
    with pytest.raises(ModelError) as caught:
        list(client.chat_stream([{"role": "user", "content": "make a part"}]))
    assert caught.value.code == "model_empty_response"


def test_stream_yields_content_and_captures_reasoning():
    chunks = [
        {"choices": [{"delta": {"reasoning": "hidden"}}]},
        {"choices": [{"delta": {"content": "```python\n"}}]},
        {"choices": [{"delta": {"content": "result = 1\n"}}]},
        {"choices": [{"delta": {"content": "```"}, "finish_reason": "stop"}]},
    ]
    body = "".join(
        f"data: {json.dumps(chunk)}\n\n" for chunk in chunks
    ) + "data: [DONE]\n\n"
    client = _client(
        lambda request: httpx.Response(
            200,
            text=body,
            headers={"Content-Type": "text/event-stream"},
        )
    )

    events = list(client.chat_stream([{"role": "user", "content": "make a part"}]))
    assert "".join(e["content"] for e in events if e["type"] == "delta") == (
        "```python\nresult = 1\n```"
    )
    # Native thinking is training signal, not noise: it streams as reasoning events and is
    # carried on the final event as reasoning_content for the transcript.
    assert [e for e in events if e["type"] == "reasoning"][0]["content"] == "hidden"
    assert events[-1]["reasoning_content"] == "hidden"


def test_stream_falls_back_to_normal_json_response():
    client = _client(
        lambda request: httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "result = 1"}}],
                "usage": {"prompt_tokens": 11, "completion_tokens": 3, "total_tokens": 14},
            },
        )
    )

    events = list(client.chat_stream([{"role": "user", "content": "make a part"}]))
    assert events == [
        {
            "type": "final",
            "content": "result = 1",
            "reasoning_content": "",
            "tool_calls": [],
            "usage": {"prompt_tokens": 11, "completion_tokens": 3, "total_tokens": 14},
            "finish_reason": None,
        }
    ]


def test_stream_rejects_empty_content():
    client = _client(
        lambda request: httpx.Response(
            200,
            text='data: {\"choices\":[{\"delta\":{}}]}\n\n'
            'data: [DONE]\n\n',
            headers={"Content-Type": "text/event-stream"},
        )
    )

    with pytest.raises(ModelError) as caught:
        list(client.chat_stream([{"role": "user", "content": "make a part"}]))
    assert caught.value.code == "model_empty_response"


def test_name_session_uses_short_naming_request():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "Water bottle with lid"}}]},
        )

    client = _client(handler)
    messages = [{"role": "user", "content": "make a water bottle"}]
    assert client.name_session(messages) == "Water bottle with lid"
    payload = json.loads(requests[0].content)
    assert payload["model"] == "test-model"
    assert payload["max_tokens"] == 64
    assert payload["stream"] is False
    assert payload["messages"][0] == {
        "role": "system",
        "content": NAME_SYSTEM_PROMPT,
    }
    assert payload["messages"][-1] == messages[-1]


def test_transport_failure_is_model_unavailable():
    def handler(request):
        raise httpx.ConnectError("offline", request=request)

    client = _client(handler)
    assert client.health() is False
    with pytest.raises(ModelError) as caught:
        list(client.agent_stream([{"role": "user", "content": "make a part"}]))
    assert caught.value.code == "model_unavailable"


def test_chat_stream_assembles_native_tool_calls():
    chunks = [
        {"choices": [{"delta": {"content": "Hang on. "}}]},
        {
            "choices": [
                {
                    "delta": {
                        "tool_calls": [
                            {
                                "index": 0,
                                "id": "call_1",
                                "function": {"name": "build_part", "arguments": '{"no'},
                            }
                        ]
                    }
                }
            ]
        },
        {
            "choices": [
                {
                    "delta": {
                        "tool_calls": [{"index": 0, "function": {"arguments": 'tes": "40 mm"}'}}]
                    }
                }
            ]
        },
    ]
    body = "".join(f"data: {json.dumps(chunk)}\n\n" for chunk in chunks) + "data: [DONE]\n\n"
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(
            200, text=body, headers={"Content-Type": "text/event-stream"}
        )

    client = _client(handler)
    events = list(client.chat_stream([{"role": "user", "content": "hi"}], tools=[{"x": 1}]))

    assert events[0] == {"type": "delta", "content": "Hang on. "}
    assert events[-1] == {
        "type": "final",
        "content": "Hang on. ",
        "reasoning_content": "",
        "tool_calls": [
            {"id": "call_1", "name": "build_part", "arguments": '{"notes": "40 mm"}'}
        ],
        "usage": None,
        "finish_reason": None,
    }
    payload = json.loads(requests[0].content)
    assert payload["tools"] == [{"x": 1}]
    assert payload["tool_choice"] == "auto"
    assert payload["messages"] == [{"role": "user", "content": "hi"}]


def test_chat_stream_reads_tool_calls_from_plain_json():
    client = _client(
        lambda request: httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": "",
                            "tool_calls": [
                                {
                                    "id": "call_9",
                                    "type": "function",
                                    "function": {
                                        "name": "edit_part",
                                        "arguments": '{"instruction": "taller"}',
                                    },
                                }
                            ],
                        }
                    }
                ]
            },
        )
    )

    events = list(client.chat_stream([{"role": "user", "content": "taller"}]))
    assert events == [
        {
            "type": "final",
            "content": "",
            "reasoning_content": "",
            "usage": None,
            "finish_reason": None,
            "tool_calls": [
                {
                    "id": "call_9",
                    "name": "edit_part",
                    "arguments": '{"instruction": "taller"}',
                }
            ],
        }
    ]


def test_chat_stream_rejects_an_empty_turn():
    body = 'data: {"choices":[{"delta":{}}]}\n\ndata: [DONE]\n\n'
    client = _client(
        lambda request: httpx.Response(
            200, text=body, headers={"Content-Type": "text/event-stream"}
        )
    )
    with pytest.raises(ModelError) as caught:
        list(client.chat_stream([{"role": "user", "content": "hi"}]))
    assert caught.value.code == "model_empty_response"


def test_stream_captures_usage_from_the_empty_choices_chunk():
    chunks = [
        {"choices": [{"delta": {"content": "hi"}}]},
        {"choices": [], "usage": {"prompt_tokens": 42, "completion_tokens": 7, "total_tokens": 49}},
    ]
    body = "".join(f"data: {json.dumps(chunk)}\n\n" for chunk in chunks) + "data: [DONE]\n\n"
    client = _client(
        lambda request: httpx.Response(
            200, text=body, headers={"Content-Type": "text/event-stream"}
        )
    )
    events = list(client.chat_stream([{"role": "user", "content": "hi"}]))
    assert events[-1]["usage"] == {
        "prompt_tokens": 42,
        "completion_tokens": 7,
        "total_tokens": 49,
    }


def test_model_context_tokens_reads_meta_n_ctx_and_caches():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(
            200,
            json={
                "data": [
                    {"id": "other", "meta": {"n_ctx": 8192}},
                    {"id": "test-model", "meta": {"n_ctx": 32768}},
                ]
            },
        )

    client = _client(handler)
    assert client.model_context_tokens() == 32768
    assert client.model_context_tokens() == 32768
    assert len(calls) == 1


def test_chat_stream_leaves_thinking_to_the_server_default():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(
            200, json={"choices": [{"message": {"content": "hi"}}]}
        )

    client = _client(handler)
    list(client.chat_stream([{"role": "user", "content": "hi"}]))
    payload = json.loads(requests[0].content)
    assert "chat_template_kwargs" not in payload
    assert "tools" not in payload
