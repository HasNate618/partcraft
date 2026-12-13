"""The agent loop, driven by a fake model so the conversation shape is provable without a server.

What matters here is not that the loop runs, but that it runs the *same* conversation the corpus
was trained on: system prompt, tool results, refusals, and stopping rule. A loop that differs from
training measures a different model.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from types import SimpleNamespace

from partcraft.agent_arms import AGENT_SYSTEM, run_conversation


@dataclass
class Reply:
    content: str = ""
    tool_calls: list[dict] | None = None
    usage: dict = field(default_factory=dict)


def call(call_id: str, name: str, arguments: str) -> dict:
    return {"id": call_id, "type": "function", "function": {"name": name, "arguments": arguments}}


class Scripted:
    """A model that says what it was told to say, and records what it was asked."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.seen: list[list[dict]] = []
        self.tools: list = []

    def __call__(self, messages, *, tools=None):
        self.seen.append([dict(message) for message in messages])
        self.tools.append(tools)
        return self.replies.pop(0)


class OkExecution:
    error = None
    measurement = {"bbox_mm": [10, 10, 10], "volume_mm3": 100.0}
    gate = {"printable": True, "checks": []}


def build(program: str = "result = 1", call_id: str = "c1") -> dict:
    return call(call_id, "build", json.dumps({"program": program}))


def test_the_first_turn_is_the_system_prompt_the_corpus_used():
    """A different prompt measures a different model, so it is a constant, not a parameter."""
    model = Scripted([Reply(content="done")])

    run_conversation(model, "make a clip", execute=lambda program: OkExecution())

    first = model.seen[0]
    assert first[0] == {"role": "system", "content": AGENT_SYSTEM}
    assert first[1] == {"role": "user", "content": "make a clip"}
    assert "CadQuery 2.8.0" in AGENT_SYSTEM
    assert "build(program)" in AGENT_SYSTEM


def test_tools_are_offered_on_every_turn():
    model = Scripted([Reply(tool_calls=[build()]), Reply(content="done")])

    run_conversation(model, "make a clip", execute=lambda program: OkExecution())

    assert all(tools for tools in model.tools)


def test_a_build_returns_the_kernel_verdict_as_a_tool_message():
    """The model has to see what the kernel said, or the next turn is a guess."""
    model = Scripted([Reply(tool_calls=[build("result = 1")]), Reply(content="done")])

    result = run_conversation(model, "make a clip", execute=lambda program: OkExecution())

    tool_messages = [m for m in result.messages if m["role"] == "tool"]
    assert len(tool_messages) == 1
    assert tool_messages[0]["tool_call_id"] == "c1"
    assert "build #1" in tool_messages[0]["content"]


def test_the_program_is_what_the_last_build_produced():
    model = Scripted([Reply(tool_calls=[build("result = 42")]), Reply(content="summary")])

    result = run_conversation(model, "make a clip", execute=lambda program: OkExecution())

    assert result.program == "result = 42"
    assert result.builds == 1
    assert result.stopped == "answered"


def test_the_loop_stops_at_the_call_budget_and_says_so():
    """A model that never stops calling must not loop forever on a metered box."""
    forever = [Reply(tool_calls=[build(call_id=f"c{i}")]) for i in range(10)]
    model = Scripted(forever)

    result = run_conversation(
        model, "make a clip", max_calls=3, execute=lambda program: OkExecution()
    )

    assert result.calls == 3
    assert result.stopped == "call_budget"


def test_a_refused_tool_call_is_answered_not_fatal():
    """An edit before any build is refused in the corpus too; the model is told and continues."""
    model = Scripted(
        [
            Reply(tool_calls=[call("c1", "edit", '{"old": "a", "new": "b"}')]),
            Reply(tool_calls=[build("result = 2", "c2")]),
            Reply(content="done"),
        ]
    )

    result = run_conversation(model, "make a clip", execute=lambda program: OkExecution())

    refusals = [m for m in result.messages if m["role"] == "tool" and "refused" in m["content"]]
    assert len(refusals) == 1
    assert "build first" in refusals[0]["content"]
    assert result.program == "result = 2"


def test_an_empty_reply_is_distinguished_from_an_answer():
    """A reply cut off at the token limit is not a decision to stop."""
    model = Scripted([Reply(content="   ")])

    result = run_conversation(model, "make a clip", execute=lambda program: OkExecution())

    assert result.stopped == "empty_reply"
    assert result.program is None


def test_a_failing_build_tells_the_model_the_failure_not_the_census():
    class Failed:
        error = {"message": "BRep_API: command not done"}
        measurement = None
        gate = None

    model = Scripted([Reply(tool_calls=[build()]), Reply(content="done")])

    result = run_conversation(model, "make a clip", execute=lambda program: Failed())

    tool_message = [m for m in result.messages if m["role"] == "tool"][0]
    assert "BRep_API" in tool_message["content"]


def test_usage_is_accumulated_so_a_cost_per_case_can_be_reported():
    model = Scripted(
        [
            Reply(tool_calls=[build()], usage={"total_tokens": 100}),
            Reply(content="done", usage={"total_tokens": 50}),
        ]
    )

    result = run_conversation(model, "make a clip", execute=lambda program: OkExecution())

    assert result.tool_tokens == 150


def test_each_turn_records_what_it_cost_and_how_full_the_context_was():
    """A case total cannot say whether it died at the thinking cap or the context wall."""
    model = Scripted(
        [
            Reply(
                tool_calls=[build()],
                usage={"prompt_tokens": 900, "completion_tokens": 6100, "total_tokens": 7000},
            ),
            Reply(
                content="done",
                usage={"prompt_tokens": 8200, "completion_tokens": 300, "total_tokens": 8500},
            ),
        ]
    )

    result = run_conversation(model, "make a clip", execute=lambda program: OkExecution())

    assert [turn["turn"] for turn in result.turns] == [1, 2]
    assert [turn["prompt_tokens"] for turn in result.turns] == [900, 8200]
    assert [turn["completion_tokens"] for turn in result.turns] == [6100, 300]
    assert result.turns[0]["tool_calls"] == 1
    assert result.turns[1]["tool_calls"] == 0


def test_a_server_that_reports_no_prompt_tokens_is_not_read_as_zero():
    """Missing is not zero: a 0 would look like an empty context and hide a silent server."""
    model = Scripted([Reply(content="done", usage={"total_tokens": 40})])

    result = run_conversation(model, "make a clip", execute=lambda program: OkExecution())

    assert result.turns[0]["prompt_tokens"] is None
    assert result.turns[0]["completion_tokens"] is None
    assert result.turns[0]["total_tokens"] == 40


def test_the_arm_response_carries_the_loop_diagnosis_and_per_turn_usage():
    """The attempt record is where this has to land, so it must survive the response shape."""
    from partcraft.arms import generate_with_agent

    class Teacher:
        def __init__(self):
            self.replies = [
                Reply(
                    tool_calls=[build()],
                    usage={"prompt_tokens": 500, "completion_tokens": 2500, "total_tokens": 3000},
                ),
                Reply(
                    content="done",
                    usage={"prompt_tokens": 3100, "completion_tokens": 200, "total_tokens": 3300},
                ),
            ]

        def chat(self, messages, *, tools=None):
            return self.replies.pop(0)

    response = generate_with_agent(Teacher(), max_calls=4)("make a clip")

    assert response.agent["calls"] == 1
    assert response.agent["max_calls"] == 4
    assert response.agent["stopped"] == "answered"
    assert len(response.agent["turns"]) == 2
    assert response.usage["prompt_tokens"] == 3600
    assert response.usage["completion_tokens"] == 2700


def test_a_budget_exhausted_case_says_so_in_the_record():
    """'It failed on its last call' and 'it gave up early' are different failures."""
    from partcraft.arms import generate_with_agent

    class Teacher:
        def __init__(self):
            self.replies = [Reply(tool_calls=[build()]), Reply(tool_calls=[build()])]

        def chat(self, messages, *, tools=None):
            return self.replies.pop(0)

    response = generate_with_agent(Teacher(), max_calls=2)("make a clip")

    assert response.agent["stopped"] == "call_budget"
    assert response.agent["calls"] == 2


class Passed:
    ok = True
    error = None
    dfam = {"dfam_pass": True}


class FailedExec:
    ok = False
    error = {"message": "BRep_API: command not done"}
    dfam = {"dfam_pass": False, "hard_warnings": ["thin wall"]}


def test_each_call_records_whether_it_executed_and_cleared():
    """The call-budget curve needs per-call outcomes, not just per-turn token counts."""
    outcomes = iter([FailedExec(), Passed()])
    model = Scripted(
        [
            Reply(tool_calls=[build("result = 1", "c1")]),
            Reply(tool_calls=[build("result = 2", "c2")]),
            Reply(content="done"),
        ]
    )

    result = run_conversation(model, "make a clip", execute=lambda program: next(outcomes))

    assert result.first_pass_call == 2
    first, second = result.turns[0]["call_results"][0], result.turns[1]["call_results"][0]
    assert first == {"name": "build", "ok": False, "passed": False}
    assert second == {"name": "build", "ok": True, "passed": True}


def test_a_case_that_never_clears_has_no_first_pass_call():
    model = Scripted([Reply(tool_calls=[build()]), Reply(content="done")])

    result = run_conversation(model, "make a clip", execute=lambda program: FailedExec())

    assert result.first_pass_call is None


def test_a_refused_call_is_recorded_as_refused_not_as_a_failed_build():
    model = Scripted(
        [
            Reply(tool_calls=[call("c1", "edit", '{"old": "a", "new": "b"}')]),
            Reply(content="done"),
        ]
    )

    result = run_conversation(model, "make a clip", execute=lambda program: Passed())

    assert result.turns[0]["call_results"] == [{"name": "edit", "refused": True}]
    assert result.first_pass_call is None


def test_the_arm_response_carries_first_pass_call():
    """The attempt record must expose it, or the curve cannot be built after the run."""
    from partcraft.arms import generate_with_agent

    class Teacher:
        def chat(self, messages, *, tools=None):
            return Reply(content="done")

    response = generate_with_agent(Teacher(), max_calls=4)("make a clip")

    assert response.agent["first_pass_call"] is None
    assert "call_results" in response.agent["turns"][0]


def test_the_arm_generator_returns_the_loop_program_as_one_response():
    """One response per case, so the existing judge and report still apply."""
    from partcraft.arms import generate_with_agent

    class Teacher:
        def __init__(self):
            self.replies = [Reply(tool_calls=[build("result = 7")]), Reply(content="done")]

        def chat(self, messages, *, tools=None):
            return self.replies.pop(0)

    response = generate_with_agent(Teacher(), max_calls=3)("make a clip")

    # Fenced, because everything downstream expects one fenced block: raw Python is rejected as a
    # contract violation, which would score every agent case as 0%.
    assert response.content == "```python\nresult = 7\n```"
    assert response.finish_reason == "stop"


def test_a_case_that_never_builds_is_reported_rather_than_scored_as_empty_code():
    from partcraft.arms import generate_with_agent

    class Teacher:
        def chat(self, messages, *, tools=None):
            return Reply(content="")

    response = generate_with_agent(Teacher())("make a clip")

    assert response.content == ""
    assert response.finish_reason == "agent_no_program"


def test_a_refusal_is_scored_as_a_refusal_not_as_silence():
    """refusal.jsonl needs the model's words; an empty string reads as a crash."""
    from partcraft.arms import generate_with_agent

    class Teacher:
        def chat(self, messages, *, tools=None):
            return Reply(content="I cannot model a working thread without a pitch.")

    response = generate_with_agent(Teacher())("make a threaded cap")

    assert "cannot model" in response.content
    assert response.finish_reason == "agent_no_program"


def test_the_arm_scores_the_last_program_that_passed_not_the_last_one_written():
    """A model trained to keep iterating must not be punished for its final edit."""
    from partcraft.arms import generate_with_agent

    class Teacher:
        def __init__(self):
            self.replies = [
                Reply(tool_calls=[build("result = good")]),
                Reply(tool_calls=[call("c2", "edit", '{"old": "good", "new": "worse"}')]),
                Reply(content="done"),
            ]

        def chat(self, messages, *, tools=None):
            return self.replies.pop(0)

    class Judge:
        def __call__(self, program):
            passing = "good" in program
            return SimpleNamespace(
                ok=True,
                error=None,
                measurement={"bbox_mm": {"x": 1, "y": 1, "z": 1}},
                dfam={"dfam_pass": passing, "fits_bed": True, "min_wall_mm": 1.2},
            )

    import partcraft.agent_arms as agent_arms

    original = agent_arms.run_conversation
    try:
        agent_arms.run_conversation = lambda chat, prompt, **kw: original(
            chat, prompt, execute=Judge(), **kw
        )
        response = generate_with_agent(Teacher(), max_calls=4)("make a clip")
    finally:
        agent_arms.run_conversation = original

    assert "good" in response.content
    assert "worse" not in response.content


def test_a_failing_dfam_result_tells_the_model_what_is_wrong():
    """Every check gate_from emitted was advisory, so a failure printed "PARTIAL: not gated"."""
    from types import SimpleNamespace

    from partcraft.agent_arms import verdict_for

    failing = SimpleNamespace(
        ok=True,
        error=None,
        measurement={"bbox_mm": {"x": 300.0, "y": 40.0, "z": 10.0}, "volume_mm3": 12000.0},
        dfam={
            "dfam_pass": False,
            "fits_bed": False,
            "min_wall_mm": 0.42,
            "min_hole_diameter_mm": 1.1,
            "hard_warnings": ["minimum measured wall 0.42 mm is below 0.8 mm"],
        },
    )

    text = verdict_for("result = 1", "build #1", result=failing)

    assert "PARTIAL" not in text
    assert "FAIL printable" in text
    assert "0.42" in text


def test_a_passing_dfam_result_still_reads_as_pass():
    from types import SimpleNamespace

    from partcraft.agent_arms import verdict_for

    passing = SimpleNamespace(
        ok=True,
        error=None,
        measurement={"bbox_mm": {"x": 1.0, "y": 1.0, "z": 1.0}, "volume_mm3": 1.0},
        dfam={
            "dfam_pass": True,
            "fits_bed": True,
            "min_wall_mm": 1.2,
            "min_hole_diameter_mm": 3.0,
            "hard_warnings": [],
        },
    )

    assert verdict_for("result = 1", "build #1", result=passing).startswith("build #1\nPASS")


def test_a_tool_call_executes_the_program_once():
    """A build is an OpenCascade kernel plus a raycast DfAM pass; running it twice halved eval."""
    from partcraft.agent_arms import run_conversation

    runs: list[str] = []

    def execute(program):
        runs.append(program)
        return SimpleNamespace(
            ok=True,
            error=None,
            measurement={"bbox_mm": {"x": 1.0, "y": 1.0, "z": 1.0}},
            dfam={"dfam_pass": True, "fits_bed": True, "min_wall_mm": 1.2},
        )

    class Teacher:
        def __init__(self):
            self.replies = [
                Reply(tool_calls=[build("result = 1")]),
                Reply(content="done"),
            ]

        def chat(self, messages, *, tools=None):
            return self.replies.pop(0)

    run_conversation(Teacher().chat, "make a clip", max_calls=3, execute=execute)

    assert runs == ["result = 1"]


def _passing_execution():
    return SimpleNamespace(
        ok=True,
        error=None,
        measurement={"bbox_mm": {"x": 1, "y": 1, "z": 1}},
        dfam={"dfam_pass": True, "fits_bed": True, "min_wall_mm": 1.2},
    )


def test_stop_on_pass_ends_the_case_at_the_first_passing_build():
    """Rollout collection must not record post-PASS rebuilds: the loop stops at the pass."""
    model = Scripted([
        Reply(tool_calls=[build("result = 1")]),
        Reply(tool_calls=[build("result = 2")]),
        Reply(content="done"),
    ])
    result = run_conversation(
        model, "make a clip", execute=lambda program: _passing_execution(), stop_on_pass=True
    )
    assert result.stopped == "passed"
    assert result.calls == 1
    assert result.program == "result = 1"
    assert len(model.replies) == 2  # the model was never asked again


def test_without_stop_on_pass_the_loop_keeps_editing_past_a_pass():
    """Eval parity: the default loop is the trained loop, rebuilds included."""
    model = Scripted([
        Reply(tool_calls=[build("result = 1")]),
        Reply(tool_calls=[build("result = 2")]),
        Reply(content="done"),
    ])
    result = run_conversation(model, "make a clip", execute=lambda program: _passing_execution())
    assert result.stopped == "answered"
    assert result.calls == 2
    assert result.program == "result = 2"


def test_stop_on_pass_answers_the_rest_of_the_turn_without_running_it():
    """A turn that ends mid-tool-calls is a shape training never showed; answer, don't execute."""
    model = Scripted([
        Reply(tool_calls=[build("result = 1"), build("result = 9", call_id="c2")]),
        Reply(content="done"),
    ])
    result = run_conversation(
        model, "make a clip", execute=lambda program: _passing_execution(), stop_on_pass=True
    )
    assert result.calls == 1
    tool_messages = [m for m in result.messages if m["role"] == "tool"]
    assert "already passed" in tool_messages[1]["content"]
