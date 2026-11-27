import json

import httpx
import pytest

from harness.web.model import SYSTEM_PROMPT, ModelError, OpenAIModelClient


def _client(handler):
    return OpenAIModelClient(
        base_url="http://model.test/v1",
        model="test-model",
        timeout_s=5,
        transport=httpx.MockTransport(handler),
    )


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
        "max_tokens": 4096,
        "stream": False,
    }
    assert payload["messages"][0]["content"] == (
        "You generate CadQuery Python programs for Stark.\n"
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
            200, json={"choices": [{"message": {"content": ""}}]}
        )
    )
    with pytest.raises(ModelError) as caught:
        client.generate([{"role": "user", "content": "make a part"}])
    assert caught.value.code == "model_empty_response"


def test_transport_failure_is_model_unavailable():
    def handler(request):
        raise httpx.ConnectError("offline", request=request)

    client = _client(handler)
    assert client.health() is False
    with pytest.raises(ModelError) as caught:
        client.generate([{"role": "user", "content": "make a part"}])
    assert caught.value.code == "model_unavailable"
