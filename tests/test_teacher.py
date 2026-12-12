"""Tests for the offline teacher client and repair feedback formatter."""

from __future__ import annotations

import hashlib
import http.client
import io
import json
import subprocess
import sys
import urllib.error
from pathlib import Path

import pytest

from partcraft import teacher
from partcraft.teacher import (
    TeacherClient,
    TeacherConfig,
    TeacherHTTPError,
    TeacherTransportError,
    build_system_prompt,
    format_feedback,
)

# SHA-256 of the SYSTEM text. It was pinned to the eight-design comparison run at
# /tmp/teacher-pilot/eight_model_compare.py; on 2026-12-04 it gained the refusal clause, because the
# contract that forbade prose forbade the behaviour the pilot was trying to measure. Runs made
# before that date are identified by LEGACY_SYSTEM_SHA256 and are not compared against the current
# prompt.
COMPARISON_SYSTEM_SHA256 = "bc16512d4866acaff8436f9f1ee5e9e105b5b8295e41f2232e65ea06c12e61e1"
LEGACY_SYSTEM_SHA256 = "898832fe58cf9db10ad96b404dd672671fc381a867b2edbb9d25ecb22478241d"
# SHA-256 of SYSTEM + PRINT_CONSTRAINTS from /tmp/teacher-pilot/pilot.py. That appendix named
# only bed size, wall and hole minimums and clearance, so runs made before 2026-11-29 are
# identified by this hash and are not compared against the current appendix.
LEGACY_PRINT_SHA256 = "c060ae6171044a64f067529da959a4d585bc7591f343b440a05ccc9897d3bf8e"
# SHA-256 of the revised appendix: one rule per check the slicer actually reports, over the SYSTEM
# text that carries the refusal clause.
COMPARISON_PRINT_SHA256 = "86da85a8ef61a5c51eb03b94a1e89519c7d7f6db4d118af43e278374a4266b68"
LEGACY_PRINT_APPENDIX_SHA256 = "fd956ec3f3b78c4cedfe749b5f8c5724c268c4731abb2bdc5c7d2cbe47fa4026"

CONTRACT_REMINDER = "exactly one ```python"


def fake_response(content: str = "```python\nresult = None\n```") -> dict:
    return {
        "choices": [{"message": {"content": content}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 12, "completion_tokens": 24},
    }


def http_status(status: int, body: str = "provider rejected request") -> TeacherHTTPError:
    return TeacherHTTPError(status, body)


def make_client(**overrides) -> TeacherClient:
    settings = {"endpoint": "http://test.invalid/v1", "model": "test-model"}
    settings.update(overrides)
    return TeacherClient(TeacherConfig(**settings))


def test_default_system_prompt_has_no_printer_constraints():
    prompt = build_system_prompt()
    for text in ("250 x 210 x 210", "0.4 mm nozzle", "minimum wall", "minimum hole"):
        assert text not in prompt
    assert "shrink" not in prompt.lower()


def test_default_system_prompt_matches_comparison_run_text():
    prompt = build_system_prompt()
    assert hashlib.sha256(prompt.encode()).hexdigest() == COMPARISON_SYSTEM_SHA256


def test_print_prompt_is_explicit_opt_in():
    prompt = build_system_prompt(print_constraints=True)
    assert "250 x 210 x 210" in prompt
    # The source wraps this sentence across two lines; normalize the wrap
    # without changing the verbatim prompt text.
    assert "explicit dimensions, they win" in " ".join(prompt.split())
    assert hashlib.sha256(prompt.encode()).hexdigest() == COMPARISON_PRINT_SHA256


def test_print_prompt_names_the_checks_the_slicer_reports():
    """A rule the harness cannot name back at the model is advice, not a constraint."""
    prompt = " ".join(build_system_prompt(print_constraints=True).lower().split())
    for reported in ("floating object part", "collapsing overhang", "floating bridge anchor"):
        assert reported in prompt


def test_print_prompt_extends_default_prompt():
    assert build_system_prompt(print_constraints=True).startswith(build_system_prompt())


def test_execution_feedback_reports_class_stage_line_and_message():
    text = format_feedback(
        {
            "kind": "execution_error",
            "code": "api_hallucination",
            "stage": "execute",
            "line": 12,
            "message": "Workplane has no attribute 'translate'",
        }
    )
    for fragment in (
        "api_hallucination",
        "execute",
        "12",
        "Workplane has no attribute 'translate'",
        CONTRACT_REMINDER,
    ):
        assert fragment in text


def test_execution_feedback_omits_absent_stage_and_line():
    text = format_feedback({"kind": "execution_error", "code": "timeout", "message": "too slow"})
    assert "Stage:" not in text
    assert "Failing source line:" not in text


def test_spec_feedback_names_expected_and_actual():
    text = format_feedback(
        {
            "kind": "spec_mismatch",
            "failures": [{"name": "cross_bore_height", "expected": 30.0, "actual": 14.17}],
        }
    )
    assert "cross_bore_height" in text
    assert "expected 30" in text
    assert "actual 14.17" in text
    assert CONTRACT_REMINDER in text


def test_spec_feedback_lists_every_failed_check():
    text = format_feedback(
        {
            "kind": "spec_mismatch",
            "failures": [
                {"name": "bbox z = 60", "expected": 60.0, "actual": 54.0},
                {"name": "hole count", "expected": 3, "actual": 2},
            ],
        }
    )
    check_lines = [line for line in text.splitlines() if line.startswith("- ")]
    assert len(check_lines) == 2
    assert any("bbox z = 60" in line and "54" in line for line in check_lines)
    assert any("hole count" in line and "3" in line and "2" in line for line in check_lines)


def test_print_feedback_reports_hard_and_stability_warnings():
    text = format_feedback(
        {
            "kind": "print_warning",
            "hard_warnings": ["minimum measured wall 0.80 mm is below 1.2 mm"],
            "stability_warnings": ["object is not manifold"],
        }
    )
    assert "0.80" in text
    assert "object is not manifold" in text
    assert "must not be shrunk to fit" in text
    assert CONTRACT_REMINDER in text


def test_visual_feedback_is_advisory():
    text = format_feedback(
        {"kind": "visual_critique", "text": "the upright looks too thin near the base"}
    )
    assert "advisory" in text
    assert "must not override" in text
    assert "the upright looks too thin near the base" in text
    assert CONTRACT_REMINDER in text


def test_unknown_feedback_kind_is_rejected():
    with pytest.raises(ValueError):
        format_feedback({"kind": "mystery"})


def test_complete_sends_previous_program(monkeypatch):
    client = make_client()
    captured = {}
    monkeypatch.setattr(
        client, "_post", lambda payload: captured.update(payload) or fake_response()
    )
    program = "```python\nresult = None\n```"
    feedback = {
        "kind": "spec_mismatch",
        "failures": [{"name": "hole count", "expected": 2, "actual": 1}],
    }

    response = client.complete("prompt", feedback, program)

    messages = captured["messages"]
    assert [message["role"] for message in messages] == ["system", "user", "assistant", "user"]
    assert messages[0]["content"] == build_system_prompt()
    assert messages[1] == {"role": "user", "content": "prompt"}
    assert messages[2] == {"role": "assistant", "content": program}
    assert messages[3]["content"] == format_feedback(feedback)
    assert response.content == "```python\nresult = None\n```"
    assert response.usage == {"prompt_tokens": 12, "completion_tokens": 24}
    assert response.finish_reason == "stop"
    assert response.seed_sent is True
    assert response.latency_s >= 0


def test_complete_without_program_has_no_assistant_turn(monkeypatch):
    client = make_client()
    captured = {}
    monkeypatch.setattr(
        client, "_post", lambda payload: captured.update(payload) or fake_response()
    )
    client.complete("prompt", None)
    assert [message["role"] for message in captured["messages"]] == ["system", "user"]


def test_complete_uses_print_prompt_when_configured(monkeypatch):
    client = make_client(print_constraints=True)
    captured = {}
    monkeypatch.setattr(
        client, "_post", lambda payload: captured.update(payload) or fake_response()
    )
    client.complete("prompt", None)
    assert "250 x 210 x 210" in captured["messages"][0]["content"]


def test_complete_defaults_missing_usage_and_finish_reason(monkeypatch):
    client = make_client()
    monkeypatch.setattr(client, "_post", lambda payload: {"choices": [{"message": {}}]})
    response = client.complete("prompt", None)
    assert response.content == ""
    assert response.usage == {}
    assert response.finish_reason is None


def test_complete_sends_configured_sampling_fields(monkeypatch):
    client = make_client(temperature=0.5, seed=7, max_tokens=99, reasoning_effort="low")
    captured = {}
    monkeypatch.setattr(
        client, "_post", lambda payload: captured.update(payload) or fake_response()
    )
    client.complete("prompt", None)
    assert captured["model"] == "test-model"
    assert captured["temperature"] == 0.5
    assert captured["seed"] == 7
    assert captured["max_tokens"] == 99
    assert captured["reasoning_effort"] == "low"


def test_400_drops_reasoning_effort_then_seed(monkeypatch):
    client = make_client(reasoning_effort="low")
    monkeypatch.setattr(teacher, "_RETRY_BACKOFF_S", 0.0)
    seen = []

    def post(payload):
        seen.append(dict(payload))
        if len(seen) == 1:
            raise http_status(400, "reasoning_effort is not supported")
        if len(seen) == 2:
            raise http_status(400, "seed is not supported")
        return fake_response()

    monkeypatch.setattr(client, "_post", post)
    response = client.complete("prompt", None)

    assert len(seen) == 3
    assert "reasoning_effort" in seen[0]
    assert "reasoning_effort" not in seen[1] and "seed" in seen[1]
    assert "reasoning_effort" not in seen[2] and "seed" not in seen[2]
    assert response.seed_sent is False


def test_400_without_reasoning_drops_seed(monkeypatch):
    client = make_client()
    seen = []

    def post(payload):
        seen.append(dict(payload))
        if len(seen) == 1:
            raise http_status(400, "seed is not supported")
        return fake_response()

    monkeypatch.setattr(client, "_post", post)
    response = client.complete("prompt", None)

    assert len(seen) == 2
    assert "seed" in seen[0] and "seed" not in seen[1]
    assert response.seed_sent is False


def test_400_downgrades_max_tokens_then_stops(monkeypatch):
    client = make_client(seed=None)
    calls = []

    def post(payload):
        calls.append(payload)
        raise http_status(400, "bad request")

    monkeypatch.setattr(client, "_post", post)
    with pytest.raises(TeacherHTTPError) as caught:
        client.complete("prompt", None)
    assert caught.value.status == 400
    assert [call["max_tokens"] for call in calls] == [65536, 8192, 2048]


def test_transport_retry_calls_post_three_times(monkeypatch):
    client = make_client()
    monkeypatch.setattr(teacher, "_RETRY_BACKOFF_S", 0.0)
    calls = []

    def flaky(payload):
        calls.append(payload)
        if len(calls) < 3:
            raise urllib.error.URLError("temporary transport failure")
        return fake_response()

    monkeypatch.setattr(client, "_post", flaky)
    assert client.complete("prompt", None).content
    assert len(calls) == 3


def test_exhausted_transport_failure_raises_without_credentials(monkeypatch):
    client = make_client()
    monkeypatch.setattr(teacher, "_RETRY_BACKOFF_S", 0.0)
    calls = []

    def failing(payload):
        calls.append(payload)
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr(client, "_post", failing)
    with pytest.raises(TeacherTransportError) as caught:
        client.complete("prompt", None)

    text = str(caught.value).lower()
    assert "connection refused" in text
    assert len(calls) == 3
    for secret in ("authorization", "x-bf-vk", "api-key", "bearer"):
        assert secret not in text


def test_exhausted_server_error_carries_status_and_body(monkeypatch):
    client = make_client()
    monkeypatch.setattr(teacher, "_RETRY_BACKOFF_S", 0.0)
    calls = []

    def failing(payload):
        calls.append(payload)
        raise http_status(503, "upstream model unavailable")

    monkeypatch.setattr(client, "_post", failing)
    with pytest.raises(TeacherHTTPError) as caught:
        client.complete("prompt", None)

    assert caught.value.status == 503
    assert "upstream model unavailable" in caught.value.body
    assert len(calls) == 3


def test_429_exhausts_the_retry_budget(monkeypatch):
    client = make_client()
    monkeypatch.setattr(teacher, "_RETRY_BACKOFF_S", 0.0)
    calls = []

    def limited(payload):
        calls.append(payload)
        raise http_status(429, "quota exhausted")

    monkeypatch.setattr(client, "_post", limited)
    with pytest.raises(TeacherHTTPError) as caught:
        client.complete("prompt", None)
    assert caught.value.status == 429
    assert len(calls) == teacher._POST_ATTEMPTS


def test_post_truncates_error_body_and_never_returns_headers(monkeypatch):
    client = make_client()
    body = "x" * 1000
    request_headers = {
        "Authorization": "Bearer sk-secret-value",
        "x-bf-vk": "vk-secret-value",
    }

    def failing_urlopen(request, timeout):
        raise urllib.error.HTTPError(
            request.full_url, 500, "boom", request_headers, io.BytesIO(body.encode())
        )

    monkeypatch.setattr(teacher.urllib.request, "urlopen", failing_urlopen)
    with pytest.raises(TeacherHTTPError) as caught:
        client._post({"model": "test-model"})

    assert caught.value.status == 500
    assert len(caught.value.body) == 400
    assert "sk-secret-value" not in str(caught.value)
    assert "vk-secret-value" not in str(caught.value)


def test_post_sends_only_json_content_type(monkeypatch):
    client = make_client()
    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps(fake_response()).encode()

    def fake_urlopen(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr(teacher.urllib.request, "urlopen", fake_urlopen)
    assert client._post({"model": "test-model"})["choices"]

    headers = {key.lower(): value for key, value in captured["request"].header_items()}
    assert headers == {"content-type": "application/json", "user-agent": "partcraft-curation"}
    assert captured["timeout"] == 1200


def test_incomplete_read_is_a_retried_transport_error(monkeypatch):
    client = make_client()
    monkeypatch.setattr(teacher, "_RETRY_BACKOFF_S", 0.0)
    calls = []

    class TruncatedResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            raise http.client.IncompleteRead(b"partial-body", 4096)

    def fake_urlopen(request, timeout):
        calls.append(request.full_url)
        return TruncatedResponse()

    monkeypatch.setattr(teacher.urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(TeacherTransportError) as caught:
        client.complete("prompt", None)

    assert len(calls) == 3
    text = str(caught.value).lower()
    assert "more expected" in text
    for secret in ("authorization", "x-bf-vk", "bearer", "sk-"):
        assert secret not in text


def test_invalid_json_body_is_a_retried_transport_error(monkeypatch):
    client = make_client()
    monkeypatch.setattr(teacher, "_RETRY_BACKOFF_S", 0.0)
    calls = []

    class BadJsonResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b"{not json"

    def fake_urlopen(request, timeout):
        calls.append(request.full_url)
        return BadJsonResponse()

    monkeypatch.setattr(teacher.urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(TeacherTransportError) as caught:
        client.complete("prompt", None)

    assert len(calls) == 3
    text = str(caught.value).lower()
    assert "invalid json response" in text
    for secret in ("authorization", "x-bf-vk", "bearer", "sk-"):
        assert secret not in text


def test_client_uses_chat_completions_path():
    client = make_client(endpoint="http://test.invalid/v1")
    assert client._url == "http://test.invalid/v1/chat/completions"
    full = make_client(endpoint="http://test.invalid/v1/chat/completions")
    assert full._url == "http://test.invalid/v1/chat/completions"


def test_import_opens_no_network_connection():
    repository = Path(__file__).resolve().parents[1]
    # Patch connection methods, not the socket class: importing urllib.request
    # imports ssl, which subclasses socket.socket.
    script = (
        "import socket\n"
        "def deny(*args, **kwargs):\n"
        "    raise AssertionError('network access during import')\n"
        "socket.socket.connect = deny\n"
        "socket.socket.connect_ex = deny\n"
        "socket.create_connection = deny\n"
        "import partcraft.teacher\n"
    )
    completed = subprocess.run(
        [sys.executable, "-c", script],
        cwd=repository,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr


def test_auth_failure_is_not_retried(monkeypatch):
    client = make_client()
    monkeypatch.setattr(teacher, "_RETRY_BACKOFF_S", 0.0)
    calls = []

    def unauthorized(payload):
        calls.append(payload)
        raise http_status(401, "invalid api key")

    monkeypatch.setattr(client, "_post", unauthorized)
    with pytest.raises(TeacherHTTPError) as caught:
        client.complete("prompt", None)
    assert caught.value.status == 401
    assert len(calls) == 1


def test_billing_limit_is_not_retried(monkeypatch):
    client = make_client()
    monkeypatch.setattr(teacher, "_RETRY_BACKOFF_S", 0.0)
    calls = []

    def over_budget(payload):
        calls.append(payload)
        raise http_status(402, "billing limit reached")

    monkeypatch.setattr(client, "_post", over_budget)
    with pytest.raises(TeacherHTTPError):
        client.complete("prompt", None)
    assert len(calls) == 1


def test_rate_limit_is_retried_with_jitter(monkeypatch):
    client = make_client()
    monkeypatch.setattr(teacher, "_RETRY_BACKOFF_S", 0.5)
    sleeps = []
    monkeypatch.setattr(teacher.time, "sleep", sleeps.append)
    calls = []

    def limited(payload):
        calls.append(payload)
        if len(calls) < 2:
            raise http_status(429, "slow down")
        return fake_response()

    monkeypatch.setattr(client, "_post", limited)
    assert client.complete("prompt", None).content
    assert len(calls) == 2
    assert len(sleeps) == 1
    assert 0.0 <= sleeps[0] <= 0.5


def test_retry_after_header_overrides_backoff():
    assert teacher._retry_delay(0, retry_after=7.5) == 7.5
    assert teacher._retry_delay(0, retry_after=999.0) == teacher._RETRY_CAP_S


def test_retry_delay_is_jittered_within_the_cap(monkeypatch):
    monkeypatch.setattr(teacher.random, "uniform", lambda low, high: high)
    assert teacher._retry_delay(0, None) == 0.5
    assert teacher._retry_delay(3, None) == 4.0
    assert teacher._retry_delay(20, None) == teacher._RETRY_CAP_S


def test_parse_retry_after_accepts_seconds_and_dates():
    assert teacher._parse_retry_after("12") == 12.0
    assert teacher._parse_retry_after(None) is None
    assert teacher._parse_retry_after("not-a-date") is None


def test_payload_variants_clamp_max_tokens_after_dropping_optional_fields():
    variants = teacher._payload_variants(
        {"model": "m", "messages": [], "max_tokens": 65536, "seed": 1, "reasoning_effort": "low"}
    )
    assert variants[0]["max_tokens"] == 65536
    assert variants[-1]["max_tokens"] == 2048
    for variant in variants:
        assert "reasoning_effort" not in variant or variant is variants[0]


def test_no_authorization_header_without_a_key(monkeypatch):
    import urllib.request

    seen = {}
    client = make_client()

    def fake_urlopen(request, timeout):
        seen["headers"] = dict(request.headers)
        raise urllib.error.URLError("stop")

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(TeacherTransportError):
        client._post({"model": "m", "messages": []})
    assert "Authorization" not in seen["headers"]


def test_authorization_header_is_present_with_a_key(monkeypatch):
    import urllib.request

    seen = {}
    client = make_client(api_key="secret-key")

    def fake_urlopen(request, timeout):
        seen["headers"] = dict(request.headers)
        raise urllib.error.URLError("stop")

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(TeacherTransportError):
        client._post({"model": "m", "messages": []})
    assert seen["headers"].get("Authorization") == "Bearer secret-key"


def test_an_explicit_system_prompt_replaces_the_cad_one(monkeypatch):
    """The interviewer is not writing CadQuery; the CAD prompt contradicts its instructions."""
    client = make_client()
    captured = {}
    monkeypatch.setattr(
        client, "_post", lambda payload: captured.update(payload) or fake_response()
    )

    client.complete("Checkpoint", None, None, system="You are an interviewer.")

    assert captured["messages"][0] == {"role": "system", "content": "You are an interviewer."}
    assert captured["messages"][1] == {"role": "user", "content": "Checkpoint"}


def test_a_continued_conversation_carries_its_session_and_cache_partition(monkeypatch):
    """Bifrost pins a session to the provider key that served it, and only caches under a key."""
    captured: dict = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b'{"choices": [{"message": {"content": "ok"}}]}'

    def fake_urlopen(request, timeout):
        captured["request"] = request
        return FakeResponse()

    monkeypatch.setattr(teacher.urllib.request, "urlopen", fake_urlopen)
    client = teacher.TeacherClient(
        teacher.TeacherConfig(
            endpoint="http://x/v1", model="m", session_id="case-0001", cache_key="pilot"
        )
    )
    client._post({"model": "m"})

    headers = {key.lower(): value for key, value in captured["request"].header_items()}
    assert headers["x-bf-session-id"] == "case-0001"
    assert headers["x-bf-cache-key"] == "pilot"
    assert headers["user-agent"] == "partcraft-curation"


def test_with_session_pins_one_conversation_without_changing_anything_else():
    client = teacher.TeacherClient(teacher.TeacherConfig(endpoint="http://x/v1", model="m"))
    pinned = client.with_session("case-0007")

    assert pinned.config.session_id == "case-0007"
    assert client.config.session_id is None
    assert pinned.config.model == client.config.model
    assert pinned.config.temperature == client.config.temperature


def test_an_over_long_session_id_is_refused_rather_than_silently_ungrouped():
    with pytest.raises(ValueError, match="session_id"):
        teacher.TeacherConfig(endpoint="http://x/v1", model="m", session_id="s" * 256)


def test_a_print_repair_carries_the_defects_from_earlier_attempts():
    """A defect traded for another defect is a defect still there."""
    packet = {
        "kind": "print_warning",
        "hard_warnings": ["minimum measured wall 0.62 mm is below 0.8 mm"],
        "stability_warnings": ["Collapsing overhang"],
        "earlier_attempts": [
            {"attempt": 1, "defects": ["minimum measured wall 0.30 mm is below 0.8 mm"]},
            {"attempt": 2, "defects": ["PrusaSlicer stability: Thin fragile part"]},
        ],
    }

    rendered = format_feedback(packet)

    assert "attempt 1: minimum measured wall 0.30 mm" in rendered
    assert "attempt 2: PrusaSlicer stability: Thin fragile part" in rendered
    assert "one program, not one per attempt" in rendered


def test_a_repair_without_history_says_nothing_about_history():
    packet = {
        "kind": "print_warning",
        "hard_warnings": ["minimum measured wall 0.62 mm is below 0.8 mm"],
        "stability_warnings": [],
    }

    rendered = format_feedback(packet)

    assert "earlier attempts" not in rendered


def test_the_contract_lets_the_teacher_decline_a_request_it_cannot_build():
    """The pilot scored 0 of 2 refusals with a contract that forbade prose. That was the prompt."""
    system = teacher.SYSTEM

    assert "emit no code block at all" in system
    assert "cannot be satisfied" in system or "cannot be met" in system


def test_a_repair_tells_the_teacher_it_may_decline():
    packet = {
        "kind": "print_warning",
        "hard_warnings": ["minimum measured wall 0.4 mm is below 0.8 mm"],
        "stability_warnings": [],
    }

    rendered = format_feedback(packet)

    assert "cannot be satisfied as stated" in rendered


def _sse_response(lines: list[str]) -> io.BytesIO:
    """A urlopen stand-in whose body iterates line by line, as a chunked SSE stream does."""
    body = "".join(f"{line}\n\n" for line in lines).encode("utf-8")
    stream = io.BytesIO(body)
    stream.headers = http.client.HTTPMessage()  # type: ignore[attr-defined]
    stream.headers["Content-Type"] = "text/event-stream"
    stream.__enter__ = lambda: stream  # type: ignore[attr-defined]
    stream.__exit__ = lambda *args: False  # type: ignore[attr-defined]
    return stream


def _chunk(delta: dict, finish_reason: str | None = None) -> str:
    return "data: " + json.dumps(
        {"choices": [{"delta": delta, "finish_reason": finish_reason}]}
    )


@pytest.mark.parametrize("thinking_field", ["reasoning_content", "reasoning"])
def test_streaming_keeps_thinking_out_of_the_content(monkeypatch, thinking_field):
    """Vultr streams thinking as ``delta.reasoning``; vLLM-style gateways use ``reasoning_content``.

    Either way a thinking model emits its chain of thought before any code, and only ``content``
    is the program.
    """
    lines = [
        _chunk({"role": "assistant"}),
        _chunk({thinking_field: "The user wants a bracket. "}),
        _chunk({thinking_field: "Pick 40 mm."}),
        _chunk({"content": "```python\n"}),
        _chunk({"content": "result = None\n```"}),
        _chunk({}, finish_reason="stop"),
        'data: {"usage": {"prompt_tokens": 9, "completion_tokens": 5}, "choices": []}',
        "data: [DONE]",
    ]
    captured: dict = {}

    def fake_urlopen(request, timeout=None):
        captured["payload"] = json.loads(request.data.decode("utf-8"))
        return _sse_response(lines)

    monkeypatch.setattr(teacher.urllib.request, "urlopen", fake_urlopen)

    response = make_client(stream=True).complete("make a bracket", feedback=None)

    assert captured["payload"]["stream"] is True
    assert response.content == "```python\nresult = None\n```"
    assert "bracket" not in response.content
    assert response.finish_reason == "stop"
    assert response.usage == {"prompt_tokens": 9, "completion_tokens": 5}


def test_streaming_falls_back_to_one_json_document_when_the_gateway_ignores_stream(monkeypatch):
    """Some gateways answer a streamed request with a plain JSON body; do not lose that reply."""
    body = io.BytesIO(json.dumps(fake_response("```python\nresult = 1\n```")).encode("utf-8"))
    body.headers = http.client.HTTPMessage()  # type: ignore[attr-defined]
    body.headers["Content-Type"] = "application/json"
    body.__enter__ = lambda: body  # type: ignore[attr-defined]
    body.__exit__ = lambda *args: False  # type: ignore[attr-defined]
    monkeypatch.setattr(teacher.urllib.request, "urlopen", lambda request, timeout=None: body)

    response = make_client(stream=True).complete("make a part", feedback=None)

    assert response.content == "```python\nresult = 1\n```"


def test_streaming_is_off_by_default_so_existing_arms_keep_their_transport():
    assert make_client().config.stream is False
    assert "stream" not in make_client()._payload([{"role": "user", "content": "x"}])


def test_response_carries_the_reasoning_separately_from_content():
    """Training rows persist thinking; the response must not bury it in content or drop it."""
    from partcraft.teacher import _response

    reply = {
        "choices": [{
            "message": {"content": "answer", "reasoning_content": "thinking aloud"},
            "finish_reason": "stop",
        }],
        "usage": {"total_tokens": 3},
    }
    response = _response(reply, 0.1, seed_sent=False)
    assert response.content == "answer"
    assert response.reasoning_content == "thinking aloud"
