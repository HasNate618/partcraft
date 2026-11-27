import json

import httpx
import pytest

from harness.web.model import ModelError, OpenAIModelClient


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
        if request.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": "test-model"}]})
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "```python\nresult = 1\n```"}}]},
        )

    client = _client(handler)
    assert client.health() is True
    output = client.generate([{"role": "user", "content": "make a part"}])
    assert output.startswith("```python")
    payload = json.loads(requests[-1].content)
    assert payload["model"] == "test-model"
    assert payload["messages"][0]["role"] == "system"
    assert payload["messages"][1]["content"] == "make a part"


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
