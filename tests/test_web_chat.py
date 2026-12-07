"""The conversation turn: interview first, build only through a tool call."""

import json
import time

import pytest
from fastapi.testclient import TestClient

from partcraft.web.app import create_app
from partcraft.web.chat import (
    looks_like_code,
    looks_like_part_request,
    parse_tool_calls,
)
from partcraft.web.model import CHAT_SYSTEM, ModelError

GOOD = "```python\nimport cadquery as cq\nresult = cq.Workplane('XY').box(20, 20, 20)\n```"
BAD_API = "```python\nimport cadquery as cq\nresult = cq.Workplane('XY').notARealMethod()\n```"
TALLER = "```python\nimport cadquery as cq\nresult = cq.Workplane('XY').box(20, 20, 40)\n```"
SMALL_BOX = "```python\nimport cadquery as cq\nresult = cq.Workplane('XY').box(1, 1, 1)\n```"
# No fence at all: a contract violation, which the executor does not retry on its own.
NO_CONTRACT = "import cadquery as cq\nresult = cq.Workplane('XY').box(1, 1, 1)"


class ChatModel:
    """A scripted model: chat replies first, then CadQuery programs."""

    def __init__(self, replies, programs=()):
        self.replies = list(replies)
        self.programs = list(programs)
        self.chat_calls = []
        self.generate_calls = []

    def health(self):
        return True

    def chat_stream(self, messages, tools=None):
        self.chat_calls.append({"messages": [dict(m) for m in messages], "tools": tools})
        reply = self.replies.pop(0) if self.replies else {"content": ""}
        content = reply.get("content", "")
        for index in range(0, len(content), 12):
            yield {"type": "delta", "content": content[index : index + 12]}
        yield {
            "type": "final",
            "content": content,
            "tool_calls": reply.get("tool_calls", []),
        }

    def generate(self, messages, feedback=None, program=None):
        self.generate_calls.append(
            {"messages": [dict(m) for m in messages], "feedback": feedback, "program": program}
        )
        return self.programs.pop(0) if self.programs else GOOD


def tool_call(name, arguments=None):
    return {
        "id": f"call-{name}",
        "name": name,
        "arguments": json.dumps(arguments or {}),
    }


def build_client(tmp_path, model):
    return TestClient(create_app(results_dir=tmp_path, model_client=model))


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
        time.sleep(0.05)
    raise AssertionError("run did not finish")


def test_greeting_gets_a_reply_and_builds_nothing(tmp_path):
    model = ChatModel([{"content": "Hi. What are you making?"}])
    with build_client(tmp_path, model) as client:
        events = chat(client, [{"role": "user", "content": "hi"}])
        assert "run" not in stages(events)
        assert done(events)["message"] == "Hi. What are you making?"
        assert done(events)["run_id"] is None
        assert client.get("/api/runs").json()["runs"] == []
    assert model.generate_calls == []
    conversation = model.chat_calls[0]["messages"]
    assert conversation[0]["role"] == "system"
    assert "Never write CadQuery" in conversation[0]["content"]
    assert model.chat_calls[0]["tools"]


def test_code_dump_is_withdrawn_and_never_executed(tmp_path):
    model = ChatModel(
        [
            {"content": SMALL_BOX},
            {"content": "Sorry. What are you making?"},
        ]
    )
    with build_client(tmp_path, model) as client:
        events = chat(client, [{"role": "user", "content": "hi"}])
        assert "run" not in stages(events)
        assert done(events)["message"] == "Sorry. What are you making?"
        assert len(model.chat_calls) == 2
        correction = model.chat_calls[1]["messages"]
        assert any("was not run" in message["content"] for message in correction)
        assert client.get("/api/runs").json()["runs"] == []
    assert model.generate_calls == []


def test_code_is_never_streamed_to_the_user(tmp_path):
    model = ChatModel(
        [
            {"content": f"Here: {SMALL_BOX}"},
            {"content": "What size?"},
        ]
    )
    with build_client(tmp_path, model) as client:
        events = chat(client, [{"role": "user", "content": "make a bracket"}])
    streamed = "".join(event["message"] for event in events if event["stage"] == "delta")
    assert "cadquery" not in streamed
    assert streamed.startswith("Here: ")


def test_build_part_tool_call_builds_and_measures(tmp_path):
    model = ChatModel(
        [{"content": "", "tool_calls": [tool_call("build_part")]}, {"content": "Built it."}],
        programs=[GOOD],
    )
    with build_client(tmp_path, model) as client:
        events = chat(client, [{"role": "user", "content": "make a 20 mm cube"}])
        run_events = [event for event in events if event["stage"] == "run"]
        assert len(run_events) == 1
        run_id = run_events[0]["run_id"]
        payload = wait_for_completion(client, run_id)
        assert payload["status"] == "completed"
        assert payload["receipt"]["execution"]["ok"] is True
        assert done(events)["run_id"] == run_id
        assert done(events)["message"] == "Built it."
    assert len(model.generate_calls) == 1


def test_failed_generation_is_repaired_with_its_own_program(tmp_path):
    model = ChatModel(
        [{"content": "", "tool_calls": [tool_call("build_part")]}, {"content": "Fixed."}],
        programs=[BAD_API, GOOD],
    )
    with build_client(tmp_path, model) as client:
        events = chat(client, [{"role": "user", "content": "make a 20 mm cube"}])
        run_id = next(event["run_id"] for event in events if event["stage"] == "run")
        payload = wait_for_completion(client, run_id)
        assert payload["receipt"]["execution"]["ok"] is True
        assert len(payload["receipt"]["attempts"]) == 2

    first, second = model.generate_calls
    assert first["feedback"] is None
    assert second["feedback"]["code"] == "api_hallucination"
    assert second["feedback"]["message"]
    assert second["program"] == BAD_API


def test_failure_returns_program_and_error_to_the_chat_model(tmp_path):
    model = ChatModel(
        [
            {"content": "", "tool_calls": [tool_call("build_part")]},
            {"content": "It failed, I will try another shape."},
        ],
        programs=[BAD_API, BAD_API, BAD_API],
    )
    with build_client(tmp_path, model) as client:
        chat(client, [{"role": "user", "content": "make a 20 mm cube"}])
    result_message = model.chat_calls[1]["messages"][-1]["content"]
    assert result_message.startswith("Tool build_part result:")
    packet = json.loads(result_message.split("\n", 1)[1])
    assert packet["ok"] is False
    assert packet["error"]["code"] == "api_hallucination"
    assert "notARealMethod" in packet["program"]


def test_edit_part_revises_the_previous_program(tmp_path):
    model = ChatModel(
        [
            {"content": "", "tool_calls": [tool_call("build_part")]},
            {"content": "Built."},
            {
                "content": "",
                "tool_calls": [tool_call("edit_part", {"instruction": "make it taller"})],
            },
            {"content": "Made it taller."},
        ],
        programs=[GOOD, TALLER],
    )
    with build_client(tmp_path, model) as client:
        first = chat(client, [{"role": "user", "content": "make a 20 mm cube"}])
        first_run = next(event["run_id"] for event in first if event["stage"] == "run")
        wait_for_completion(client, first_run)

        second = chat(
            client,
            [
                {"role": "user", "content": "make a 20 mm cube"},
                {"role": "assistant", "content": "Built."},
                {"role": "user", "content": "make it taller"},
            ],
            parent_run_id=first_run,
        )
        second_run = next(event["run_id"] for event in second if event["stage"] == "run")
        payload = wait_for_completion(client, second_run)
        assert payload["status"] == "completed"
        assert payload["receipt"]["metadata"]["parent_run_id"] == first_run

    edit_call = model.generate_calls[1]
    assert edit_call["program"] == GOOD
    assert edit_call["feedback"] is None
    assert any(
        "make it taller" in message["content"] for message in edit_call["messages"]
    )


def test_edit_part_without_a_part_is_refused(tmp_path):
    model = ChatModel(
        [
            {"content": "", "tool_calls": [tool_call("edit_part", {"instruction": "taller"})]},
            {"content": "There is nothing to edit yet."},
        ]
    )
    with build_client(tmp_path, model) as client:
        events = chat(client, [{"role": "user", "content": "make it taller"}])
        assert "run" not in stages(events)
        assert done(events)["message"] == "There is nothing to edit yet."
        assert client.get("/api/runs").json()["runs"] == []
    refusal = model.chat_calls[1]["messages"][-1]["content"]
    assert "refused" in refusal
    assert "no_part" in refusal


def test_text_json_tool_call_is_honoured(tmp_path):
    reply = 'Building now.\n```json\n{"tool": "build_part", "arguments": {}}\n```'
    model = ChatModel([{"content": reply}, {"content": "Done."}], programs=[GOOD])
    with build_client(tmp_path, model) as client:
        events = chat(client, [{"role": "user", "content": "make a 20 mm cube"}])
        assert "run" in stages(events)
        run_id = next(event["run_id"] for event in events if event["stage"] == "run")
        assert wait_for_completion(client, run_id)["status"] == "completed"


def test_tool_budget_bounds_repair_rounds(tmp_path):
    model = ChatModel(
        [
            {"content": "", "tool_calls": [tool_call("build_part")]},
            {"content": "", "tool_calls": [tool_call("build_part")]},
            {"content": "", "tool_calls": [tool_call("build_part")]},
        ],
        programs=[BAD_API, BAD_API, BAD_API, BAD_API, BAD_API, BAD_API],
    )
    with build_client(tmp_path, model) as client:
        events = chat(client, [{"role": "user", "content": "make a 20 mm cube"}])
    assert stages(events).count("run") == 2
    assert len(model.generate_calls) <= 6


def test_chat_prompt_asks_for_one_solid_per_build():
    lowered = CHAT_SYSTEM.lower()
    assert "one part per call" in lowered
    assert "exactly one solid" in lowered
    assert "never put a part and its lid in the same build" in lowered


def test_chat_requires_at_least_one_message(tmp_path):
    model = ChatModel([{"content": "hi"}])
    with build_client(tmp_path, model) as client:
        assert client.post("/api/chat", json={"messages": []}).status_code == 422


def test_model_without_tool_support_fails_honestly(tmp_path):
    class NoChat:
        def health(self):
            return True

        def generate(self, messages, feedback=None, program=None):
            return GOOD

    with build_client(tmp_path, NoChat()) as client:
        events = chat(client, [{"role": "user", "content": "hi"}])
    assert events[-1]["stage"] == "failed"
    assert events[-1]["code"] == "model_no_tools"


def test_chat_model_error_is_reported_not_raised(tmp_path):
    class Broken:
        def health(self):
            return True

        def chat_stream(self, messages, tools=None):
            raise ModelError("model_unavailable", "offline")
            yield  # pragma: no cover

    with build_client(tmp_path, Broken()) as client:
        events = chat(client, [{"role": "user", "content": "hi"}])
    assert events[-1]["stage"] == "failed"
    assert events[-1]["code"] == "model_unavailable"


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
    assert looks_like_code(GOOD)


@pytest.mark.parametrize("program", [BAD_API])
def test_repair_passes_the_failed_program_back(program, tmp_path):
    model = ChatModel(
        [{"content": "", "tool_calls": [tool_call("build_part")]}, {"content": "ok"}],
        programs=[program, GOOD],
    )
    with build_client(tmp_path, model) as client:
        chat(client, [{"role": "user", "content": "make a cube"}])
    assert model.generate_calls[1]["program"] == program


def test_greeting_with_a_tool_call_does_not_build(tmp_path):
    model = ChatModel(
        [
            {"content": "Hello! ", "tool_calls": [tool_call("build_part")]},
            {"content": "What would you like to build?"},
        ],
        programs=[GOOD],
    )
    with build_client(tmp_path, model) as client:
        events = chat(client, [{"role": "user", "content": "hi"}])
        assert "run" not in stages(events)
        assert done(events)["message"] == "What would you like to build?"
        assert client.get("/api/runs").json()["runs"] == []
    refusal = model.chat_calls[1]["messages"][-1]["content"]
    assert "not_a_request" in refusal
    assert model.generate_calls == []


def test_build_part_is_allowed_once_the_user_names_a_part(tmp_path):
    model = ChatModel(
        [{"content": "", "tool_calls": [tool_call("build_part")]}, {"content": "Built."}],
        programs=[GOOD],
    )
    with build_client(tmp_path, model) as client:
        events = chat(client, [{"role": "user", "content": "a bracket please"}])
        assert "run" in stages(events)


def test_repair_run_is_parented_to_the_failed_run(tmp_path):
    model = ChatModel(
        [
            {"content": "", "tool_calls": [tool_call("build_part")]},
            {"content": "", "tool_calls": [tool_call("edit_part", {"instruction": "fix it"})]},
            {"content": "Fixed."},
        ],
        programs=[NO_CONTRACT, GOOD],
    )
    with build_client(tmp_path, model) as client:
        events = chat(client, [{"role": "user", "content": "make a 20 mm cube"}])
        run_ids = [event["run_id"] for event in events if event["stage"] == "run"]
        assert len(run_ids) == 2
        failed, repaired = run_ids
        assert wait_for_completion(client, failed)["status"] == "failed"
        payload = wait_for_completion(client, repaired)
        assert payload["receipt"]["metadata"]["parent_run_id"] == failed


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
