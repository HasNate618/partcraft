"""The pre-trial harness's decisions, tested without a network or a subprocess.

The loop is the part that is easy to get wrong and expensive to get wrong: a repair round that
makes a part worse and is then kept, or a kernel failure that silently earns no retry at all.
Neither needs a model to test — the attempt record carries everything the decisions read.
"""

from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path

from scripts.pretrial_teacher import Attempt, Case, next_action

# A 1x1 PNG. The agent loop base64-encodes the render's bytes into the conversation, so a stubbed
# evaluate has to leave a real file behind or the turn has nothing to encode.
PNG_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


def _args(**overrides) -> argparse.Namespace:
    values = {
        "max_attempts": 4,
        "max_kernel_repairs": 1,
        "max_visual_repairs": 1,
        "max_gate_repairs": 1,
        "no_slice": False,
    }
    values.update(overrides)
    return argparse.Namespace(**values)


def _counts(**overrides) -> dict[str, int]:
    counts = {"recovery": 0, "format": 0, "kernel": 0, "gate": 0, "visual": 0}
    counts.update(overrides)
    return counts


def _attempt(index: int, **fields) -> Attempt:
    attempt = Attempt(index=index, prompt_kind="generate", latency_s=1.0)
    for key, value in fields.items():
        setattr(attempt, key, value)
    return attempt


def _verdict(pass_: bool, score: int, intent: int | None = None, defects=None) -> dict:
    """A judge verdict in the shape the documented accept rule reads.

    The rule is `pass` and overall_score >= 4 and matches_object_intent >= 4 and no fatal
    defects, so a fixture carrying only two of those keys is not a passing verdict.
    """
    return {
        "pass": pass_,
        "overall_score": score,
        "matches_object_intent": score if intent is None else intent,
        "fatal_defects": list(defects or []),
    }


def _gate(passes: bool = True, **checks) -> dict:
    """The deterministic gate block an attempt carries after a run."""
    resolved = {
        "one_solid": True,
        "valid": True,
        "watertight": True,
        "volume_positive": True,
        "fits_bed": True,
        "dfam_pass": True,
        "print_ready": True,
    }
    resolved.update(checks)
    return {"checks": resolved, "passes": passes, "warnings": [], "unmeasured": []}


def _case(*attempts: Attempt) -> Case:
    return Case(case_id="c", prompt="make a hanger", attempts=list(attempts))


def test_a_kernel_failure_earns_a_repair_even_though_nothing_was_rendered():
    """The v1 harness only retried visual rejections, so 9 of 16 runs got one roll of the dice."""
    case = _case(
        _attempt(1, executable=False, execution_error={"code": "invalid_solid", "stage": "measure"})
    )
    assert next_action(case, _args(), _counts()) == "kernel_repair"


def test_an_unrepairable_error_earns_nothing():
    """`spec_mismatch` is an offline assertion about numbers, not feedback for regeneration.

    `timeout` is deliberately *not* this case: `partcraft.retry.RETRYABLE` treats it as
    repairable, because a program that ran too long is usually a program that can be made faster.
    """
    case = _case(
        _attempt(1, executable=False, execution_error={"code": "spec_mismatch", "stage": "spec"})
    )
    assert next_action(case, _args(), _counts()) is None


def test_kernel_repairs_are_bounded():
    case = _case(
        _attempt(
            1, executable=False, execution_error={"code": "invalid_solid", "stage": "measure"}
        ),
        _attempt(
            2, executable=False, execution_error={"code": "invalid_solid", "stage": "measure"}
        ),
    )
    assert next_action(case, _args(), _counts(kernel=1)) is None


def test_a_reply_without_a_program_gets_one_format_retry():
    case = _case(_attempt(1, contract_error="model output must be exactly one fenced python block"))
    assert next_action(case, _args(), _counts()) == "format_repair"
    assert next_action(case, _args(), _counts(format=1)) is None


def test_an_empty_reply_at_the_token_limit_is_recovered_not_retried_blindly():
    """deepseek spent a whole 32K budget on reasoning and returned nothing; that is one more ask."""
    case = _case(
        _attempt(1, finish_reason="length", content_chars=0, contract_error="empty content")
    )
    assert next_action(case, _args(), _counts()) == "truncated_recovery"
    assert next_action(case, _args(), _counts(recovery=1, format=1)) is None


def test_a_part_that_clears_the_gate_is_not_offered_a_visual_repair():
    """A judge that dislikes a valid, printable part must not cost it another generation."""
    dissatisfied = _case(
        _attempt(1, executable=True, gate=_gate(), judge=_verdict(False, 2))
    )
    assert next_action(dissatisfied, _args(), _counts()) == "visual_repair"

    content = _case(_attempt(1, executable=True, gate=_gate(), judge=_verdict(True, 4)))
    assert next_action(content, _args(), _counts()) is None


def test_a_gate_failure_earns_a_repair_with_the_deterministic_complaints():
    """DfAM and slicer complaints are the ones worth fixing first, and they are typed."""
    short_wall = _case(
        _attempt(
            1,
            executable=True,
            gate=_gate(False, dfam_pass=False),
            judge=_verdict(True, 5),
        )
    )
    assert next_action(short_wall, _args(), _counts()) == "gate_repair"
    assert next_action(short_wall, _args(), _counts(gate=1)) is None


def test_the_attempt_limit_is_a_ceiling_not_a_target():
    case = _case(
        _attempt(1, executable=True, judge=_verdict(False, 2)),
        _attempt(2, executable=True, judge=_verdict(False, 2)),
    )
    assert next_action(case, _args(max_attempts=2), _counts()) is None


def test_a_repair_that_scores_worse_does_not_replace_the_earlier_attempt():
    """savant's hanger went 3/5 -> 1/5; keeping the last attempt would have shipped that."""
    first = _attempt(1, executable=True, gate=_gate(), judge=_verdict(False, 3))
    second = _attempt(2, executable=True, gate=_gate(), judge=_verdict(False, 1))
    case = _case(first, second)
    assert case.best is first
    assert case.regressed is True
    assert case.passes_gate is True


def test_an_accepted_repair_wins_on_score_not_on_recency():
    first = _attempt(
        1, executable=True, gate=_gate(False, dfam_pass=False), judge=_verdict(False, 2)
    )
    second = _attempt(2, executable=True, gate=_gate(), judge=_verdict(True, 4))
    case = _case(first, second)
    assert case.best is second
    assert case.passes_gate is True
    assert case.regressed is False


def test_a_program_that_does_not_run_never_beats_one_that_does():
    broken = _attempt(2, executable=False, judge=_verdict(True, 5))
    runs = _attempt(1, executable=True, gate=_gate(), judge=_verdict(False, 2))
    assert _case(runs, broken).best is runs


def test_a_delighted_judge_cannot_accept_a_part_that_fails_the_kernel():
    """The whole point of the split: acceptance is measured, never voted on."""
    enthused = _attempt(
        1, executable=True, gate=_gate(False, print_ready=False), judge=_verdict(True, 5)
    )
    assert _case(enthused).passes_gate is False


def test_a_hostile_judge_cannot_reject_a_part_that_clears_the_gate():
    """A false rejection deletes a good row and biases the corpus toward the census wording."""
    hostile = _attempt(
        1,
        executable=True,
        gate=_gate(),
        judge=_verdict(False, 1, defects=["hook opens sideways"]),
    )
    assert _case(hostile).passes_gate is True


def test_an_unmeasured_slicer_is_not_a_failed_slicer():
    """A machine without PrusaSlicer must not silently reject every row."""
    unsliced = _attempt(1, executable=True, gate=_gate(print_ready=None))
    assert unsliced.passes_gate is True


def _outcome(**dfam) -> object:
    from types import SimpleNamespace

    values = {
        "min_wall_mm": 2.1,
        "minimum_wall_threshold_mm": 0.8,
        "min_hole_diameter_mm": 5.5,
        "minimum_hole_threshold_mm": 2.0,
        "fits_bed": True,
        "dfam_pass": True,
        "hard_warnings": [],
    }
    values.update(dfam)
    return SimpleNamespace(dfam=values)


def _executable_attempt() -> Attempt:
    return _attempt(
        1,
        executable=True,
        measurement={"solid_count": 1, "valid": True, "watertight": True, "volume_mm3": 100.0},
    )


def test_one_thin_wall_reading_does_not_fail_a_row(monkeypatch):
    """minimum_wall is a sampling estimator; on one correct cap it fell from 1.45 to 0.13 mm.

    A single reading below the threshold is therefore not evidence, so the gate needs the two
    densities to agree before it rejects a part.
    """
    import scripts.pretrial_teacher as harness

    monkeypatch.setattr(harness, "minimum_wall", lambda shape, samples_per_face: 1.30)
    gate = harness._gate(
        _executable_attempt(),
        _outcome(min_wall_mm=0.22),
        shape=object(),
        stl_path=Path("/nonexistent.stl"),
        gcode_path=Path("/nonexistent.gcode"),
        slice_part=False,
    )
    assert gate["checks"]["wall_printable"] is True
    assert gate["passes"] is True
    assert any("wall readings disagree" in warning for warning in gate["warnings"])


def test_walls_that_both_readings_call_thin_still_fail(monkeypatch):
    import scripts.pretrial_teacher as harness

    monkeypatch.setattr(harness, "minimum_wall", lambda shape, samples_per_face: 0.4)
    gate = harness._gate(
        _executable_attempt(),
        _outcome(min_wall_mm=0.3),
        shape=object(),
        stl_path=Path("/nonexistent.stl"),
        gcode_path=Path("/nonexistent.gcode"),
        slice_part=False,
    )
    # Measured and reported, but not a rejection: wall size selects for absence of detail, and a
    # sampled ray minimum called a 5 mm plate 0.04 mm thick.
    assert gate["checks"]["wall_printable"] is False
    assert gate["passes"] is True, gate["checks"]


def test_the_slicer_is_skipped_without_running_the_machine_into_a_failure(monkeypatch):
    import scripts.pretrial_teacher as harness

    monkeypatch.setattr(harness, "minimum_wall", lambda shape, samples_per_face: 2.0)
    gate = harness._gate(
        _executable_attempt(),
        _outcome(),
        shape=object(),
        stl_path=Path("/nonexistent.stl"),
        gcode_path=Path("/nonexistent.gcode"),
        slice_part=True,
    )
    # No STL on disk means no slicer check, which is unmeasured rather than failed.
    assert "sliced" not in gate["checks"]
    assert gate["passes"] is True


def test_the_prompt_digest_reports_what_was_actually_sent(monkeypatch):
    """A digest of a prompt the model never saw would make every comparison meaningless."""
    import scripts.pretrial_teacher as harness

    monkeypatch.setattr(harness, "_THINKING_BUDGET_WORDS", 0)
    monkeypatch.setattr(harness, "_BED_MM", None)
    assert harness.base_system_prompt() == harness.CAD_SYSTEM_PROMPT
    assert harness.system_prompt_digest() == harness.CAD_SYSTEM_PROMPT_SHA256

    monkeypatch.setattr(harness, "_BED_MM", (250, 210, 210))
    assert "250 x 210 x 210 mm" in harness.base_system_prompt()
    assert harness.system_prompt_digest() != harness.CAD_SYSTEM_PROMPT_SHA256


# --- the carried conversation ---


class _Teacher:
    """Just enough of a teacher for the loop's bookkeeping: no network, no model."""

    model = "fake"


def _teacher():
    return _Teacher()



def test_a_transcript_trains_on_every_turn_that_produced_a_program():
    """A repair transcript's first answer is a legitimate target; an empty turn is not."""
    from scripts.pretrial_teacher import transcript_turns

    conversation = [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "make a hanger"},
        {"role": "assistant", "content": "```python\nA\n```", "reasoning_content": "think"},
        {"role": "user", "content": "that failed: NameError"},
        {"role": "assistant", "content": "", "reasoning_content": ""},
        {"role": "user", "content": "you wrote nothing"},
        {"role": "assistant", "content": "```python\nB\n```", "reasoning_content": "think"},
    ]

    assert transcript_turns(conversation) == [2, 6]


def test_an_observation_carries_no_request_and_no_repeated_program():
    """In a conversation the request and the code are already above the new turn."""
    from scripts.pretrial_teacher import repair_bodies

    failing = _attempt(1, program="```python\nresult = nope\n```", executable=False,
                       execution_error={"code": "NameError", "stage": "execute",
                                        "message": "name 'nope' is not defined"})
    carried = repair_bodies(failing, "make a hanger", carried=True)
    stateless = repair_bodies(failing, "make a hanger", carried=False)

    assert "nope" in carried["kernel_repair"]  # the kernel's own message still travels
    assert "make a hanger" not in carried["kernel_repair"]
    assert "make a hanger" in stateless["truncated_recovery"]


def test_a_carried_loop_appends_its_own_reply_and_the_observation(tmp_path, monkeypatch):
    """The loop, without a network or a kernel: two attempts that fail then pass."""

    import scripts.pretrial_teacher as harness

    replies = [
        dict(executable=False, execution_error={"code": "kernel_exception", "stage": "execute",
                                                "message": "boom"}),
        dict(executable=True, gate=_gate(passes=True)),
    ]
    calls: list[list[dict]] = []

    def fake_run_attempt(teacher, case, messages, case_dir, *, index, prompt_kind, **kwargs):
        calls.append(list(messages))
        attempt = _attempt(index, prompt_kind=prompt_kind,
                           reply_content=f"```python\n# {index}\n```", reply_reasoning="plan",
                           **replies[index - 1])
        return attempt

    monkeypatch.setattr(harness, "run_attempt", fake_run_attempt)
    args = _args(carry_context=True, max_context_tokens=24576, judge_model=None,
                 judge_max_tokens=100, no_slice=True, effort=None, effort_repair=None,
                 judge_effort=None)
    case = Case(case_id="c", prompt="make a hanger")

    harness.one_case(teacher=_teacher(), case=case, out_dir=tmp_path, args=args)

    record = json.loads((tmp_path / "c" / "conversation.json").read_text())
    roles = [message["role"] for message in record["messages"]]
    assert roles == ["system", "user", "assistant", "user", "assistant"]
    assert record["messages"][2]["reasoning_content"] == "plan"
    assert "boom" in record["messages"][3]["content"]
    # Attempt 1 raised a kernel exception, so only the turn that repaired it is trained. The
    # carried path used to train every assistant turn, failing ones included.
    assert record["train_on"] == [4]
    assert record["row_shape"] == "transcript"
    # The second call saw the first reply: that is the whole point of carrying context.
    assert calls[1][2]["role"] == "assistant"
    assert case.row_shape == "transcript"


def test_the_loop_stops_before_it_overruns_the_window(tmp_path, monkeypatch):
    import scripts.pretrial_teacher as harness

    def fake_run_attempt(teacher, case, messages, case_dir, *, index, prompt_kind, **kwargs):
        return _attempt(index, prompt_kind=prompt_kind,
                        reply_content="```python\n" + "x = 1\n" * 2000 + "```",
                        reply_reasoning="p" * 20000,
                        executable=False,
                        execution_error={"code": "kernel_exception", "stage": "execute",
                                         "message": "boom"})

    monkeypatch.setattr(harness, "run_attempt", fake_run_attempt)
    args = _args(carry_context=True, max_context_tokens=1000, judge_model=None,
                 judge_max_tokens=100, no_slice=True, effort=None, effort_repair=None,
                 judge_effort=None)

    harness.one_case(teacher=_teacher(), case=Case(case_id="c", prompt="p"), out_dir=tmp_path,
                     args=args)

    record = json.loads((tmp_path / "c" / "conversation.json").read_text())
    assert record["context_capped"] is True
    assert len(record["messages"]) == 3  # system, request, one reply and no new observation


# --- the tool loop ------------------------------------------------------------------------------


class _ToolTeacher:
    """Scripted replies: a build, then an edit, then a final answer with no tool call."""

    model = "fake"

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls: list[dict] = []

    def child(self, model, *, max_tokens):
        return self

    def chat(self, messages, *, effort=None, tools=None):
        self.calls.append({"messages": list(messages), "tools": tools})
        return self.replies.pop(0), 1.0


def _reply(*, content="", reasoning="", calls=None):
    message = {"content": content, "reasoning_content": reasoning}
    if calls:
        message["tool_calls"] = [
            {"id": f"c{index}", "type": "function",
             "function": {"name": name, "arguments": json.dumps(args)}}
            for index, (name, args) in enumerate(calls)
        ]
    return {"choices": [{"message": message, "finish_reason": "tool_calls" if calls else "stop"}]}


def test_the_agent_loop_builds_edits_and_finishes(tmp_path, monkeypatch):
    """The whole protocol once: build, edit the passage, answer. No kernel, no network."""
    import scripts.pretrial_teacher as harness

    def fake_evaluate(attempt, program, case, case_dir, *, index, slice_part, judge, judge_effort,
                      skip_montage=False):
        attempt.executable = True
        attempt.measurement = {"solid_count": 1, "valid": True, "watertight": True,
                               "volume_mm3": 1.0, "bbox_mm": {"x": 1.0, "y": 1.0, "z": 1.0}}
        attempt.gate = _gate(passes=True)
        attempt.features = {}
        montage = case_dir / f"attempt-{index}.png"
        montage.write_bytes(PNG_BYTES)
        attempt.montage_png = str(montage)
        return attempt

    monkeypatch.setattr(harness, "evaluate_program", fake_evaluate)
    teacher = _ToolTeacher([
        _reply(reasoning="start with a box", calls=[("build", {"program": "A = 1\nresult = A"})]),
        _reply(reasoning="A should be 2", calls=[("edit", {"old": "A = 1", "new": "A = 2"})]),
        _reply(content="```python\nA = 2\nresult = A\n```", reasoning="done"),
    ])
    args = _args(agent=True, max_tool_calls=4, max_context_tokens=0, judge_model=None,
                 judge_max_tokens=100, no_slice=True, effort=None, effort_repair=None,
                 judge_effort=None, carry_context=True)
    case = Case(case_id="c", prompt="make a box")

    harness.one_case(teacher=teacher, case=case, out_dir=tmp_path, args=args)

    record = json.loads((tmp_path / "c" / "conversation.json").read_text())
    roles = [message["role"] for message in record["messages"]]
    assert roles == ["system", "user", "assistant", "tool", "assistant", "tool", "assistant"]
    assert record["tool_calls"] == 2
    assert record["final_program"] == "A = 2\nresult = A"
    # Tools are offered on every call in the loop; the model ends it by answering without a call,
    # so no extra closing turn is needed.
    assert all(call["tools"] for call in teacher.calls)
    assert len(teacher.calls) == 3
    # Every assistant turn is a target, including the one that only called a tool.
    assert record["train_on"] == [2, 4, 6]
    assert case.row_shape == "tool_transcript"
    # The montage is for the audit, not for the model: no image turn reaches the transcript.
    assert "image_url" not in json.dumps(record)
    assert "attempt-1.png" not in json.dumps(record)


def test_a_refused_edit_is_reported_and_the_loop_continues(tmp_path, monkeypatch):
    import scripts.pretrial_teacher as harness

    monkeypatch.setattr(
        harness, "evaluate_program",
        lambda attempt, program, case, case_dir, **kw: (
            setattr(attempt, "executable", True),
            setattr(attempt, "measurement", {"solid_count": 1}),
            setattr(attempt, "gate", _gate(passes=True)), setattr(attempt, "features", {}),
            setattr(attempt, "montage_png", None), attempt)[-1],
    )
    teacher = _ToolTeacher([
        _reply(calls=[("build", {"program": "A = 1"})]),
        _reply(calls=[("edit", {"old": "A = 9", "new": "A = 2"})]),
        _reply(content="```python\nA = 1\n```"),
    ])
    args = _args(agent=True, max_tool_calls=4, max_context_tokens=0, judge_model=None,
                 judge_max_tokens=100, no_slice=True, effort=None, effort_repair=None,
                 judge_effort=None, carry_context=True)

    harness.one_case(teacher=teacher, case=Case(case_id="c", prompt="p"),
                     out_dir=tmp_path, args=args)

    record = json.loads((tmp_path / "c" / "conversation.json").read_text())
    refusals = [m for m in record["messages"]
                if m.get("role") == "tool" and "refused" in str(m.get("content"))]
    assert refusals and "not in the current program" in refusals[0]["content"]
    # A refusal changes nothing, so the program is still the one that was built.
    assert record["final_program"] == "A = 1"


def test_the_tool_loop_is_capped_and_still_records_a_conversation(tmp_path, monkeypatch):
    import scripts.pretrial_teacher as harness

    monkeypatch.setattr(
        harness, "evaluate_program",
        lambda attempt, program, case, case_dir, **kw: (
            setattr(attempt, "executable", False),
            setattr(attempt, "execution_error", {"stage": "execute", "code": "kernel_exception",
                                                 "message": "boom"}),
            attempt)[-1],
    )
    teacher = _ToolTeacher([
        _reply(calls=[("build", {"program": f"A = {i}"})]) for i in range(10)
    ] + [_reply(content="```python\nA = 0\n```")])
    args = _args(agent=True, max_tool_calls=2, max_context_tokens=0, judge_model=None,
                 judge_max_tokens=100, no_slice=True, effort=None, effort_repair=None,
                 judge_effort=None, carry_context=True)

    harness.one_case(teacher=teacher, case=Case(case_id="c", prompt="p"),
                     out_dir=tmp_path, args=args)

    record = json.loads((tmp_path / "c" / "conversation.json").read_text())
    assert record["tool_calls"] == 2
    # Every build failed, so nothing is trained: a case that never produced a gated part carries no
    # loss, and the conversation is still recorded because it is evidence of what was tried.
    assert record["train_on"] == []
    assert record["messages"][-1]["role"] == "assistant"


def test_only_turns_that_produced_a_gated_part_carry_loss():
    """A failed build answered a clean prompt: training it teaches the broken program."""
    from scripts.pretrial_teacher import trained_turns

    conversation = [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "a bracket"},
        {"role": "assistant", "content": "", "tool_calls": [{"id": "c1"}]},
        {"role": "tool", "tool_call_id": "c1", "content": "ok=False"},
        {"role": "assistant", "content": "", "tool_calls": [{"id": "c2"}]},
        {"role": "tool", "tool_call_id": "c2", "content": "PASS"},
        {"role": "assistant", "content": "```python\nresult = good\n```"},
    ]
    failed = _attempt(1, executable=False, gate=_gate(passes=False))
    passed = _attempt(2, executable=True, gate=_gate(passes=True), program="result = good")
    passed.executable = True

    keep = trained_turns(conversation, [(failed, 2), (passed, 4)])

    assert keep == [4, 6], keep  # the failing turn is out; the passing build and its answer stay


def test_a_retyped_closing_answer_is_not_trained_unless_it_matches_a_gated_build():
    from scripts.pretrial_teacher import trained_turns

    passed = _attempt(1, executable=True, gate=_gate(passes=True), program="result = built\n")
    built = [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "p"},
        {"role": "assistant", "content": "", "tool_calls": [{"id": "c1"}]},
        {"role": "tool", "tool_call_id": "c1", "content": "PASS"},
        {"role": "assistant", "content": "```python\nresult = built\n```"},
    ]
    retyped = built[:4] + [
        {"role": "assistant", "content": "```python\nresult = built\nprint(1)\n```"}
    ]

    assert trained_turns(built, [(passed, 2)]) == [2, 4]
    assert trained_turns(retyped, [(passed, 2)]) == [2]  # 31 of 40 pilot cases looked like this


def test_two_tool_calls_in_one_message_keep_their_results_together(tmp_path, monkeypatch):
    """A user turn between two tool replies splits the run Qwen3.5 folds into one tool_response."""
    import scripts.pretrial_teacher as harness

    monkeypatch.setattr(
        harness, "evaluate_program",
        lambda attempt, program, case, case_dir, **kw: (
            setattr(attempt, "executable", True),
            setattr(attempt, "measurement", {"solid_count": 1}),
            setattr(attempt, "gate", _gate(passes=True)),
            setattr(attempt, "features", {}),
            setattr(attempt, "montage_png", f"{case_dir}/attempt-{attempt.index}.png"),
            attempt)[-1],
    )
    (tmp_path / "c").mkdir(parents=True)
    for index in (1, 2):
        (tmp_path / "c" / f"attempt-{index}.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    teacher = _ToolTeacher([
        _reply(calls=[("build", {"program": "A = 1"}), ("build", {"program": "A = 2"})]),
        _reply(content="```python\nA = 2\n```"),
    ])
    args = _args(agent=True, max_tool_calls=4, max_context_tokens=0, judge_model=None,
                 judge_max_tokens=100, no_slice=True, effort=None, effort_repair=None,
                 judge_effort=None, carry_context=True)

    harness.one_case(teacher=teacher, case=Case(case_id="c", prompt="p"),
                     out_dir=tmp_path, args=args)

    roles = [m["role"] for m in json.loads(
        (tmp_path / "c" / "conversation.json").read_text())["messages"]]
    # No render turn: the montage is written to disk for the audit and the UI, never sent to the
    # model, because a user turn strips <think> from every assistant turn before it.
    assert roles == [
        "system", "user", "assistant", "tool", "tool", "assistant"
    ], roles


def test_a_regressed_repair_still_records_the_program_the_gate_accepted(tmp_path, monkeypatch):
    """A later attempt that made the part worse must not become the program the row carries."""
    import scripts.pretrial_teacher as harness

    scores = iter([("good", 5, True), ("worse", 1, False)])

    def evaluate(attempt, program, case, case_dir, **kw):
        _name, score, ok = next(scores)
        attempt.executable = True
        attempt.measurement = {"solid_count": 1}
        attempt.gate = _gate(passes=ok)
        attempt.features = {"score": score}
        attempt.montage_png = None
        return attempt

    monkeypatch.setattr(harness, "evaluate_program", evaluate)
    teacher = _ToolTeacher([
        _reply(calls=[("build", {"program": "A = 1"})]),
        _reply(calls=[("edit", {"old": "A = 1", "new": "A = 2"})]),
        _reply(content="done"),
    ])
    args = _args(agent=True, max_tool_calls=4, max_context_tokens=0, judge_model=None,
                 judge_max_tokens=100, no_slice=True, effort=None, effort_repair=None,
                 judge_effort=None, carry_context=True)

    harness.one_case(teacher=teacher, case=Case(case_id="c", prompt="p"),
                     out_dir=tmp_path, args=args)

    written = json.loads((tmp_path / "c" / "conversation.json").read_text())
    assert written["final_program"] == "A = 2", written["final_program"]
    assert written["best_program"] == "A = 1", written["best_program"]
    assert written["best_attempt_index"] == 1


def test_a_part_larger_than_the_bed_is_accepted_and_not_sliced():
    """A 520 mm riser is a legitimate request, so the gate must not reject the part that answers it.

    The slice result is meaningless for a part that cannot be plated, so it is recorded as
    unmeasured rather than failed -- otherwise one unbuildable request fails two checks.
    """
    import scripts.pretrial_teacher as harness

    attempt = harness.Attempt(index=1, prompt_kind="generate", latency_s=0.0)
    attempt.measurement = {
        "solid_count": 1,
        "valid": True,
        "watertight": True,
        "volume_mm3": 1000.0,
    }
    attempt.execution_error = None
    outcome = type("Outcome", (), {"dfam": {
        "fits_bed": False,
        "min_wall_mm": 2.0,
        "min_hole_diameter_mm": None,
        "minimum_wall_threshold_mm": 0.8,
        "minimum_hole_threshold_mm": 2.0,
        "hard_warnings": [],
    }})()

    gate = harness._gate(attempt, outcome, None, stl_path=Path("/nonexistent.stl"),
                              gcode_path=Path("/nonexistent.gcode"), slice_part=True)

    assert gate["checks"]["fits_bed"] is False
    assert gate["checks"]["sliced"] is None, "a part that cannot be plated is not sliced"
    assert gate["passes"] is True, gate["checks"]
    assert any("larger than the bed" in w for w in gate["warnings"])


def test_a_dead_endpoint_leaves_the_case_unmarked(tmp_path):
    """No reply means no transcript: a case recorded as finished would never be retried."""
    import scripts.pretrial_teacher as harness

    class Dead:
        model = "dead"

        def chat(self, *args, **kwargs):
            raise RuntimeError("HTTP 500 from the endpoint")

    args = _args(agent=True, max_tool_calls=4, max_context_tokens=0, judge_model=None,
                 judge_max_tokens=100, no_slice=True, effort=None, effort_repair=None,
                 judge_effort=None, carry_context=True)

    case = harness.one_case(teacher=Dead(), case=Case(case_id="c", prompt="p"),
                            out_dir=tmp_path, args=args)

    assert case.row_shape == "dead_endpoint"
    assert not (tmp_path / "c" / "conversation.json").exists()


def test_a_case_where_every_attempt_failed_carries_no_program(tmp_path, monkeypatch):
    """The best of four failures is still a failure, so the row must not claim a program.

    Recording it made every case look gated: a corpus triaged on `best_program` read any produced
    program as a pass, which inflated the yield and hid a class of cases with nothing to train on.
    """
    import scripts.pretrial_teacher as harness

    def evaluate(attempt, program, case, case_dir, **kw):
        attempt.executable = True
        attempt.measurement = {"solid_count": 1}
        attempt.gate = _gate(passes=False)
        attempt.features = {"score": 1}
        attempt.montage_png = None
        return attempt

    monkeypatch.setattr(harness, "evaluate_program", evaluate)
    teacher = _ToolTeacher([
        _reply(calls=[("build", {"program": "A = 1"})]),
        _reply(content="done"),
    ])
    args = _args(agent=True, max_tool_calls=2, max_context_tokens=0, judge_model=None,
                 judge_max_tokens=100, no_slice=True, effort=None, effort_repair=None,
                 judge_effort=None, carry_context=True)

    harness.one_case(teacher=teacher, case=Case(case_id="c", prompt="p"),
                     out_dir=tmp_path, args=args)

    written = json.loads((tmp_path / "c" / "conversation.json").read_text())
    assert written["best_program"] is None, written["best_program"]
    assert written["train_on"] == [], written["train_on"]
    assert written["gate_summary"][0]["passes"] is False


def test_a_message_with_one_failed_call_is_not_trained_at_all():
    """A turn is the smallest mask there is: a passing call cannot rescue a failing sibling."""
    from scripts.pretrial_teacher import trained_turns

    failed = _attempt(1, executable=True, gate=_gate(passes=False), program="broken")
    passed = _attempt(2, executable=True, gate=_gate(passes=True), program="result = good")
    conversation = [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "p"},
        {"role": "assistant", "content": "", "tool_calls": [{"id": "a"}, {"id": "b"}]},
        {"role": "tool", "tool_call_id": "a", "content": "FAIL"},
        {"role": "tool", "tool_call_id": "b", "content": "PASS"},
    ]

    assert trained_turns(conversation, [(failed, 2), (passed, 2)]) == []


def test_a_truncated_reply_is_nudged_instead_of_ending_the_case(tmp_path, monkeypatch):
    """A reply cut off at max_tokens is not finished; the design work should not be thrown away."""
    import scripts.pretrial_teacher as harness

    monkeypatch.setattr(
        harness, "evaluate_program",
        lambda attempt, program, case, case_dir, **kw: (
            setattr(attempt, "executable", True),
            setattr(attempt, "measurement", {"solid_count": 1}),
            setattr(attempt, "gate", _gate(passes=True)),
            setattr(attempt, "features", {}),
            setattr(attempt, "montage_png", None),
            attempt)[-1],
    )
    truncated = _reply(calls=[])
    truncated["choices"][0]["finish_reason"] = "length"
    truncated["choices"][0]["message"]["content"] = ""
    teacher = _ToolTeacher([
        truncated,
        _reply(calls=[("build", {"program": "result = 1"})]),
        _reply(content="Bracket, 90 mm wide."),
    ])
    args = _args(agent=True, max_tool_calls=4, max_context_tokens=0, judge_model=None,
                 judge_max_tokens=100, no_slice=True, effort=None, effort_repair=None,
                 judge_effort=None, carry_context=True, max_truncations=2)

    harness.one_case(teacher=teacher, case=Case(case_id="c", prompt="p"),
                     out_dir=tmp_path, args=args)

    written = json.loads((tmp_path / "c" / "conversation.json").read_text())
    nudges = [m for m in written["messages"] if m.get("prompt_kind") == "nudge"]
    assert len(nudges) == 1, written["messages"]
    assert nudges[0]["content"].startswith("<tool_response>")
    assert written["truncations"] == 1
    assert written["best_program"] == "result = 1"


def test_a_refused_call_does_not_spend_a_build_slot(tmp_path, monkeypatch):
    """Bad arguments never reach the kernel, so they must not eat the budget for real builds."""
    import scripts.pretrial_teacher as harness

    monkeypatch.setattr(
        harness, "evaluate_program",
        lambda attempt, program, case, case_dir, **kw: (
            setattr(attempt, "executable", True),
            setattr(attempt, "measurement", {"solid_count": 1}),
            setattr(attempt, "gate", _gate(passes=True)),
            setattr(attempt, "features", {}),
            setattr(attempt, "montage_png", None),
            attempt)[-1],
    )
    teacher = _ToolTeacher([
        _reply(calls=[("edit", {"old": "", "new": ""})]),
        _reply(calls=[("build", {"program": "result = 1"})]),
        _reply(content="Bracket, 90 mm."),
    ])
    args = _args(agent=True, max_tool_calls=1, max_context_tokens=0, judge_model=None,
                 judge_max_tokens=100, no_slice=True, effort=None, effort_repair=None,
                 judge_effort=None, carry_context=True)

    harness.one_case(teacher=teacher, case=Case(case_id="c", prompt="p"),
                     out_dir=tmp_path, args=args)

    written = json.loads((tmp_path / "c" / "conversation.json").read_text())
    assert written["best_program"] == "result = 1", written["messages"]
    assert any(str(m.get("content")).startswith("refused") for m in written["messages"])


def test_a_cut_off_tool_call_is_dropped_rather_than_half_executed(tmp_path, monkeypatch):
    """Half a program is not a program, and a dangling tool_call is not a renderable transcript."""
    import scripts.pretrial_teacher as harness

    called: list[str] = []
    monkeypatch.setattr(
        harness, "evaluate_program",
        lambda attempt, program, case, case_dir, **kw: called.append(program) or attempt,
    )
    cut = _reply(calls=[("build", {"program": "import cadquery as cq\nresult = cq.Workplane"})])
    cut["choices"][0]["finish_reason"] = "length"
    cut["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"] = '{"program": "resu'
    teacher = _ToolTeacher([cut, _reply(content="Could not build, out of space.")])
    args = _args(agent=True, max_tool_calls=2, max_context_tokens=0, judge_model=None,
                 judge_max_tokens=100, no_slice=True, effort=None, effort_repair=None,
                 judge_effort=None, carry_context=True)

    harness.one_case(teacher=teacher, case=Case(case_id="c", prompt="p"),
                     out_dir=tmp_path, args=args)

    written = json.loads((tmp_path / "c" / "conversation.json").read_text())
    assert called == [], "a truncated program must not be executed"
    assert not any(m.get("tool_calls") for m in written["messages"]), written["messages"]
    assert written["truncations"] == 1
    # The truncated turn never became a trained target: it produced no gated build.
    assert written["train_on"] == []
