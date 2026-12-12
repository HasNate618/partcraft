"""Chat turns: direct by default (brief -> trained CAD agent loop), interview only if a
separate general chat model is configured (spec I6)."""

import copy
import json

import pytest
from fastapi.testclient import TestClient

from partcraft.prompts import CAD_SYSTEM_PROMPT
from partcraft.web.app import create_app
from partcraft.web.chat import looks_like_code, looks_like_part_request, parse_tool_calls
from partcraft.web.model import CHAT_SYSTEM, ModelError

GOOD = "import cadquery as cq\nresult = cq.Workplane('XY').box(20, 20, 20)"
BAD_API = "import cadquery as cq\nresult = cq.Workplane('XY').notARealMethod()"
TALLER = "import cadquery as cq\nresult = cq.Workplane('XY').box(20, 20, 40)"


def _call(name, arguments):
    return {"id": f"call-{name}", "name": name, "arguments": json.dumps(arguments)}


class CADModel:
    """A scripted CAD agent: build/edit tool calls from queues, summary after a PASS."""

    def __init__(self, programs=(), edits=(), always_build=False, summary="Built.", usage=None):
        self.programs = list(programs)
        self.edits = list(edits)
        self.always_build = always_build
        self.summary = summary
        self.usage = usage
        self.calls = []

    def health(self):
        return True

    def model_context_tokens(self):
        return 32768

    def chat_stream(self, messages, tools=None, enable_thinking=None):
        self.calls.append(
            {"messages": copy.deepcopy(messages), "tools": copy.deepcopy(tools)}
        )
        if tools is None:
            # Plain conversational reply (the greeting path): no tools, thinking off.
            reply = "Hi! What would you like me to build?"
            yield {"type": "delta", "content": reply}
            yield {"type": "final", "content": reply, "tool_calls": [], "usage": self.usage}
            return
        last = messages[-1] if messages else {}
        if (
            last.get("role") == "tool"
            and not self.always_build
            and "PASS" in str(last.get("content") or "")
        ):
            yield {"type": "final", "content": self.summary, "tool_calls": [], "usage": self.usage}
            return
        seeded = len(messages) > 1 and "The current program is:" in str(
            messages[1].get("content") or ""
        )
        if seeded and self.edits:
            old, new = self.edits.pop(0)
            yield {
                "type": "final",
                "content": "",
                "tool_calls": [_call("edit", {"old": old, "new": new})],
                "usage": self.usage,
            }
            return
        if self.programs:
            self._last_program = self.programs.pop(0)
        program = getattr(self, "_last_program", GOOD)
        yield {
            "type": "final",
            "content": "",
            "tool_calls": [_call("build", {"program": program})],
            "usage": self.usage,
        }



class SummarisingCADModel(CADModel):
    """Tool-free turns answer with a closing summary instead of the greeting."""

    def chat_stream(self, messages, tools=None, enable_thinking=None):
        if tools is None:
            reply = "I could not build that part; every attempt failed in the kernel."
            yield {"type": "delta", "content": reply}
            yield {"type": "final", "content": reply, "tool_calls": [], "usage": self.usage}
            return
        yield from super().chat_stream(messages, tools=tools)

class InterviewModel:
    """A scripted separate chat model: prose replies and build_part/edit_part calls."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def health(self):
        return True

    def chat_stream(self, messages, tools=None):
        self.calls.append(
            {"messages": copy.deepcopy(messages), "tools": copy.deepcopy(tools)}
        )
        reply = self.replies.pop(0) if self.replies else {"content": ""}
        content = reply.get("content", "")
        for index in range(0, len(content), 12):
            yield {"type": "delta", "content": content[index : index + 12]}
        yield {
            "type": "final",
            "content": content,
            "tool_calls": reply.get("tool_calls", []),
        }


def build_client(tmp_path, cad_model, chat_model=None):
    return TestClient(
        create_app(results_dir=tmp_path, model_client=cad_model, chat_model_client=chat_model)
    )


def chat(client, messages, parent_run_id=None):
    payload = {"messages": messages}
    if parent_run_id is not None:
        payload["parent_run_id"] = parent_run_id
    response = client.post("/api/chat", json=payload)
    assert response.status_code == 200, response.text
    return [
        json.loads(line.removeprefix("data: "))
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]


def stages(events):
    return [event["stage"] for event in events]


def done(events):
    finals = [event for event in events if event["stage"] == "done"]
    assert finals, f"no done event in {stages(events)}"
    return finals[-1]


def wait_for_completion(client, run_id):
    for _ in range(200):
        payload = client.get(f"/api/runs/{run_id}").json()
        if payload["status"] in {"completed", "failed"}:
            return payload
        import time

        time.sleep(0.05)
    raise AssertionError("run did not finish")


def test_greeting_is_answered_by_the_model_without_building(tmp_path):
    model = CADModel(programs=[GOOD])
    with build_client(tmp_path, model) as client:
        events = chat(client, [{"role": "user", "content": "hi"}])
        assert "run" not in stages(events)
        assert done(events)["message"] == "Hi! What would you like me to build?"
        assert client.get("/api/runs").json()["runs"] == []
    # Answered by the model as a tool-free chat reply, not a canned string and not a CAD run.
    assert len(model.calls) == 1
    assert model.calls[0]["tools"] is None
    assert "friendly assistant" in model.calls[0]["messages"][0]["content"]
    assert model.calls[0]["messages"][0]["content"] != CAD_SYSTEM_PROMPT


def test_greeting_model_error_fails_instead_of_canned_reply(tmp_path):
    class BrokenChat:
        def health(self):
            return True

        def chat_stream(self, messages, tools=None, enable_thinking=None):
            raise ModelError("model_unavailable", "offline")
            yield  # pragma: no cover

    with build_client(tmp_path, BrokenChat()) as client:
        events = chat(client, [{"role": "user", "content": "hi"}])
    assert events[-1]["stage"] == "failed"
    assert events[-1]["code"] == "model_unavailable"


def test_direct_chat_builds_through_the_trained_agent_loop(tmp_path):
    model = CADModel(programs=[GOOD], summary="Built a 20 mm cube.")
    with build_client(tmp_path, model) as client:
        events = chat(client, [{"role": "user", "content": "make a 20 mm cube"}])
        run_id = next(event["run_id"] for event in events if event["stage"] == "run")
        payload = wait_for_completion(client, run_id)
        assert payload["status"] == "completed"
        assert payload["receipt"]["execution"]["ok"] is True
        assert payload["receipt"]["metadata"]["harness"] == "agent_loop"
        assert payload["receipt"]["attempt_transcripts"][0]["program"] == GOOD
        assert done(events)["run_id"] == run_id
        assert done(events)["message"] == "Built a 20 mm cube."

    # The model-facing conversation is the trained one: canonical prompt, build/edit tools,
    # and the kernel census returned as a tool message (spec A5/I4).
    first = model.calls[0]
    assert first["messages"][0] == {"role": "system", "content": CAD_SYSTEM_PROMPT}
    assert [t["function"]["name"] for t in first["tools"]] == ["build", "edit"]
    second = model.calls[1]["messages"]
    assert second[2]["tool_calls"][0]["function"]["name"] == "build"
    assert second[3]["role"] == "tool"
    assert second[3]["content"].startswith("build #1\nPASS")


def test_failed_build_is_repaired_from_the_kernel_verdict(tmp_path):
    model = CADModel(programs=[BAD_API, GOOD], summary="Fixed it.")
    with build_client(tmp_path, model) as client:
        events = chat(client, [{"role": "user", "content": "make a 20 mm cube"}])
        run_id = next(event["run_id"] for event in events if event["stage"] == "run")
        payload = wait_for_completion(client, run_id)
        assert payload["status"] == "completed"
        assert len(payload["receipt"]["attempts"]) == 2
        assert done(events)["message"] == "Fixed it."

    verdict = model.calls[1]["messages"][-1]["content"]
    assert "api_hallucination" in verdict
    assert "notARealMethod" in verdict


def test_follow_up_edit_seeds_the_current_program(tmp_path):
    model = CADModel(
        programs=[GOOD],
        edits=[("box(20, 20, 20)", "box(20, 20, 40)")],
        summary="Made it taller.",
    )
    with build_client(tmp_path, model) as client:
        first = chat(client, [{"role": "user", "content": "make a 20 mm cube"}])
        first_run = next(event["run_id"] for event in first if event["stage"] == "run")
        wait_for_completion(client, first_run)

        second = chat(
            client,
            [{"role": "user", "content": "make it taller"}],
            parent_run_id=first_run,
        )
        second_run = next(event["run_id"] for event in second if event["stage"] == "run")
        payload = wait_for_completion(client, second_run)
        assert payload["status"] == "completed"
        assert payload["receipt"]["metadata"]["parent_run_id"] == first_run
        assert "box(20, 20, 40)" in payload["receipt"]["attempt_transcripts"][0]["program"]

    seeded = model.calls[-2]["messages"][1]["content"]
    assert "make it taller" in seeded
    assert GOOD in seeded


def test_tool_budget_bounds_repair_rounds(tmp_path, monkeypatch):
    monkeypatch.setenv("PARTCRAFT_MAX_ATTEMPTS", "6")
    model = SummarisingCADModel(programs=[BAD_API], always_build=True)
    with build_client(tmp_path, model) as client:
        events = chat(client, [{"role": "user", "content": "make a 20 mm cube"}])
        run_id = next(event["run_id"] for event in events if event["stage"] == "run")
        payload = wait_for_completion(client, run_id)
        assert payload["status"] == "failed"
        assert len(payload["receipt"]["attempts"]) == 6  # explicit PARTCRAFT_MAX_ATTEMPTS=6
    # Budget spent with nothing built: the user gets a plain-language explanation and a
    # way forward, not the raw kernel error as the final answer.
    # The silent ending closes with the model's own summary (tool-free closing turn).
    assert done(events)["message"].startswith("I could not build that part")


def test_chat_requires_at_least_one_message(tmp_path):
    with build_client(tmp_path, CADModel()) as client:
        assert client.post("/api/chat", json={"messages": []}).status_code == 422


def test_model_without_tool_support_fails_honestly(tmp_path):
    class NoChat:
        def health(self):
            return True

    with build_client(tmp_path, NoChat()) as client:
        events = chat(client, [{"role": "user", "content": "make a cube"}])
        run_id = next(event["run_id"] for event in events if event["stage"] == "run")
        payload = wait_for_completion(client, run_id)
    assert payload["status"] == "failed"
    assert payload["receipt"]["execution"]["error"]["code"] == "model_no_tools"
    assert done(events)["message"].startswith("I couldn't build that part.")


def test_cad_model_error_is_reported_in_the_done_message(tmp_path):
    class Broken:
        def health(self):
            return True

        def chat_stream(self, messages, tools=None):
            raise ModelError("model_unavailable", "offline")
            yield  # pragma: no cover

    with build_client(tmp_path, Broken()) as client:
        events = chat(client, [{"role": "user", "content": "make a cube"}])
        run_id = next(event["run_id"] for event in events if event["stage"] == "run")
        payload = wait_for_completion(client, run_id)
    assert payload["receipt"]["execution"]["error"]["code"] == "model_unavailable"
    assert "offline" in done(events)["message"]


def test_separate_chat_model_interviews_but_never_touches_cad(tmp_path):
    cad = CADModel(programs=[GOOD], summary="Built.")
    interview = InterviewModel(
        [
            {"content": "", "tool_calls": [_call("build_part", {})]},
            {"content": "Built it."},
        ]
    )
    with build_client(tmp_path, cad, chat_model=interview) as client:
        events = chat(client, [{"role": "user", "content": "make a 20 mm cube"}])
        run_id = next(event["run_id"] for event in events if event["stage"] == "run")
        payload = wait_for_completion(client, run_id)
        assert payload["status"] == "completed"
        assert done(events)["message"] == "Built it."

    # I6: the interviewer saw CHAT_SYSTEM; the CAD model saw only the trained prompt/tools.
    assert interview.calls[0]["messages"][0]["content"] == CHAT_SYSTEM
    assert cad.calls[0]["messages"][0]["content"] == CAD_SYSTEM_PROMPT
    assert [t["function"]["name"] for t in cad.calls[0]["tools"]] == ["build", "edit"]


def test_chat_prompt_asks_for_one_solid_per_build():
    lowered = CHAT_SYSTEM.lower()
    assert "one part per call" in lowered
    assert "exactly one solid" in lowered
    assert "never put a part and its lid in the same build" in lowered


def test_parse_tool_calls_ignores_unknown_tools_and_bad_json():
    assert parse_tool_calls("no tool here") == []
    assert parse_tool_calls("```json\n{not json}\n```") == []
    assert parse_tool_calls('```json\n{"name": "rm_rf"}\n```') == []
    calls = parse_tool_calls(
        '```json\n{"tool": "build_part", "arguments": {"notes": "40 mm"}}\n```'
    )
    assert calls == [
        {"id": "text-0", "name": "build_part", "arguments": json.dumps({"notes": "40 mm"})}
    ]


def test_looks_like_code_ignores_plain_prose_and_tables():
    assert not looks_like_code("The bore is 5 mm.")
    assert not looks_like_code("```\nwidth | 40 mm\n```")
    assert looks_like_code(f"```python\n{GOOD}\n```")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("hi", False),
        ("hello there!", False),
        ("hey again", False),
        ("thanks!", False),
        ("what can you do?", False),
        ("make me a box", True),
        ("a bracket", True),
        ("40 mm wide", True),
        ("can you make a few brackets?", True),
        # The part-noun allowlist this replaced refused these, which is why the model kept asking.
        ("make an coat hanger. dont ask just build with reasonable dimensions", True),
        ("just build it", True),
        ("yes", True),
    ],
)
def test_part_request_gate(text, expected):
    assert looks_like_part_request([{"role": "user", "content": text}]) is expected


def _turns(*texts):
    return [{"role": "user", "content": text} for text in texts]


@pytest.mark.parametrize(
    ("messages", "expected"),
    [
        # "just build it" answers a request made earlier, so one user turn is not enough.
        (_turns("a water bottle with screw on cap", "just make it"), True),
        (_turns("a water bottle with screw on cap", "yes"), True),
        (_turns("a water bottle with screw on cap", "yes just build it"), True),
        (_turns("a bracket", "choose yourself. build it"), True),
        (_turns("a coat hanger", "choose yourself. build it"), True),
        # A greeting after a finished part must not revive the old request.
        (_turns("a water bottle with screw on cap", "hi"), False),
        (_turns("a water bottle with screw on cap", "thanks!"), False),
        (_turns("hi", "hello"), False),
    ],
)
def test_part_request_gate_reads_the_whole_conversation(messages, expected):
    assert looks_like_part_request(messages) is expected


def test_direct_chat_reports_token_usage_to_frontend_and_receipt(tmp_path):
    usage = {"prompt_tokens": 1234, "completion_tokens": 56, "total_tokens": 1290}
    model = CADModel(programs=[GOOD], summary="Built a 20 mm cube.", usage=usage)
    with build_client(tmp_path, model) as client:
        events = chat(client, [{"role": "user", "content": "make a 20 mm cube"}])
        run_id = next(event["run_id"] for event in events if event["stage"] == "run")
        payload = wait_for_completion(client, run_id)
        assert payload["status"] == "completed"
        raw_events = client.get(f"/api/runs/{run_id}/events").text
        assert '"stage": "usage"' in raw_events

    done_usage = done(events)["usage"]
    assert done_usage["prompt_tokens"] == 1234
    assert done_usage["context_tokens"] == 32768
    # Two model turns (build + summary) each reported 56 completion tokens.
    assert done_usage["completion_tokens"] == 112
    receipt_usage = payload["receipt"]["metadata"]["usage"]
    assert receipt_usage == done_usage
    assert payload["receipt"]["attempt_transcripts"][0]["usage"]["prompt_tokens"] == 1234


class RecordingCADModel(CADModel):
    def __init__(self, programs=()):
        super().__init__(programs=programs)
        self.level_calls = []

    def chat_stream(self, messages, tools=None, reasoning_effort=None, max_tokens=None):
        self.level_calls.append((reasoning_effort, max_tokens))
        yield from super().chat_stream(messages, tools=tools)


def test_reasoning_level_threads_to_model_and_receipt(tmp_path):
    model = RecordingCADModel(programs=[GOOD])
    with build_client(tmp_path, model) as client:
        response = client.post(
            "/api/chat",
            json={
                "messages": [{"role": "user", "content": "make a 20 mm cube"}],
                "reasoning_effort": "low",
            },
        )
        assert response.status_code == 200, response.text
        events = [
            json.loads(line.removeprefix("data: "))
            for line in response.text.splitlines()
            if line.startswith("data: ")
        ]
        run_id = next(event["run_id"] for event in events if event["stage"] == "run")
        payload = wait_for_completion(client, run_id)
    assert model.level_calls == [("low", 4096), ("low", 4096)]
    assert payload["receipt"]["metadata"]["reasoning_effort"] == "low"


def test_no_tool_call_budget_by_default(tmp_path):
    # Seven failing builds then a good one: past the old budget of 6, still completes.
    model = CADModel(programs=[BAD_API] * 7 + [GOOD])
    with build_client(tmp_path, model) as client:
        events = chat(client, [{"role": "user", "content": "make a 20 mm cube"}])
        run_id = next(event["run_id"] for event in events if event["stage"] == "run")
        payload = wait_for_completion(client, run_id)
    assert payload["status"] == "completed"
    assert len(payload["receipt"]["attempts"]) == 8
    assert payload["receipt"]["retry"]["max_attempts"] is None


class PassThenFailSilentModel:
    """Passes, fails a later attempt, then finishes silently (no summary of its own)."""

    def __init__(self):
        self.closing_prompt = None
        self.stage = 0

    def health(self):
        return True

    def model_context_tokens(self):
        return 32768

    def chat_stream(self, messages, tools=None, enable_thinking=None):
        if tools is None:
            self.closing_prompt = [dict(message) for message in messages]
            reply = "Keeping build #1; the later attempt failed."
            yield {"type": "final", "content": reply, "tool_calls": []}
            return
        self.stage += 1
        if self.stage == 1:
            call = _call("build", {"program": GOOD})
            yield {"type": "final", "content": "", "tool_calls": [call]}
        elif self.stage == 2:
            call = _call("build", {"program": BAD_API})
            yield {"type": "final", "content": "", "tool_calls": [call]}
        else:
            yield {"type": "final", "content": "", "tool_calls": []}


def test_silent_ending_closes_with_natural_model_summary(tmp_path):
    model = PassThenFailSilentModel()
    with build_client(tmp_path, model) as client:
        events = chat(client, [{"role": "user", "content": "make a 20 mm cube"}])
        run_id = next(event["run_id"] for event in events if event["stage"] == "run")
        payload = wait_for_completion(client, run_id)
    assert payload["status"] == "completed"
    assert payload["receipt"]["execution"]["ok"] is True
    assert done(events)["message"] == "Keeping build #1; the later attempt failed."
    assert payload["receipt"]["metadata"]["summary"] == done(events)["message"]
    assert model.closing_prompt is not None
    joined = " ".join(str(m.get("content") or "") for m in model.closing_prompt)
    assert "Build #1 passed all checks" in joined
    assert "later attempt(s) did not pass" in joined
