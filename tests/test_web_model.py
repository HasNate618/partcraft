import json

import httpx
import pytest

from partcraft.web.model import (
    NAME_SYSTEM_PROMPT,
    SYSTEM_PROMPT,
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


def test_health_and_generate():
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
    output = client.generate([{"role": "user", "content": "make a part"}])
    assert output == "```python\nresult = 1\n```"
    assert [(request.method, request.url.path) for request in requests] == [
        ("GET", "/v1/models"),
        ("POST", "/v1/chat/completions"),
    ]
    payload = json.loads(requests[-1].content)
    assert payload == {
        "model": "test-model",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "make a part"},
        ],
        "temperature": 0.2,
        "max_tokens": 16384,
        "stream": False,
    }
    assert payload["messages"][0]["content"] == (
        "You generate CadQuery Python programs for PartCraft.\n"
        "Return exactly one fenced python code block and no surrounding prose.\n"
        "The program must import cadquery as cq and assign its final Workplane or Shape "
        "to `result`.\n"
        "Use millimetres. Do not invent printability or measurement claims.\n"
    )


def test_feedback_is_sorted_json_and_appended_last():
    requests = []

    def handler(request):
        requests.append(request)
        if request.method == "POST" and request.url.path == "/v1/chat/completions":
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": "```python\nresult = 1\n```"}}]},
            )
        raise AssertionError(f"unexpected request: {request.method} {request.url.path}")

    client = _client(handler)
    feedback = {"z_axis": {"z_value": 10, "a_value": 2}, "a_reason": "failed"}
    messages = [{"role": "user", "content": "make a part"}]
    client.generate(messages, feedback=feedback)

    assert len(requests) == 1
    payload = json.loads(requests[0].content)
    assert payload["messages"] == [
        {"role": "system", "content": SYSTEM_PROMPT},
        *messages,
        {
            "role": "user",
            "content": (
                "The previous CadQuery attempt failed. Fix the program using "
                "this typed harness feedback:\n"
                '{"a_reason": "failed", "z_axis": {"a_value": 2, "z_value": 10}}'
            ),
        },
    ]


@pytest.mark.parametrize("payload", [{"data": [None]}, None, []])
def test_malformed_health_payload_returns_false(payload):
    client = _client(lambda request: httpx.Response(200, json=payload))
    assert client.health() is False


def test_malformed_message_is_a_model_error():
    client = _client(
        lambda request: httpx.Response(200, json={"choices": [{"message": None}]})
    )
    with pytest.raises(ModelError) as caught:
        client.generate([{"role": "user", "content": "make a part"}])
    assert caught.value.code == "model_invalid_response"


def test_empty_content_is_a_model_error():
    client = _client(
        lambda request: httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "length",
                        "message": {"content": "", "reasoning": "still thinking"},
                    }
                ]
            },
        )
    )
    with pytest.raises(ModelError) as caught:
        client.generate([{"role": "user", "content": "make a part"}])
    assert caught.value.code == "model_empty_response"
    assert "completion token budget" in str(caught.value)


def test_stream_yields_content_and_ignores_reasoning():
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

    assert "".join(
        client.generate_stream([{"role": "user", "content": "make a part"}])
    ) == "```python\nresult = 1\n```"


def test_stream_falls_back_to_normal_json_response():
    client = _client(
        lambda request: httpx.Response(
            200,
            json={"choices": [{"message": {"content": "result = 1"}}]},
        )
    )

    assert list(
        client.generate_stream([{"role": "user", "content": "make a part"}])
    ) == ["result = 1"]


def test_stream_rejects_empty_content():
    client = _client(
        lambda request: httpx.Response(
            200,
            text='data: {\"choices\":[{\"delta\":{\"reasoning\":\"hidden\"}}]}\n\n'
            'data: [DONE]\n\n',
            headers={"Content-Type": "text/event-stream"},
        )
    )

    with pytest.raises(ModelError) as caught:
        list(client.generate_stream([{"role": "user", "content": "make a part"}]))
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
        client.generate([{"role": "user", "content": "make a part"}])
    assert caught.value.code == "model_unavailable"
