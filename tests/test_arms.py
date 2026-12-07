"""Tests for one model arm answering a case bank once."""

from __future__ import annotations

import json

from partcraft.arms import run_arm, run_case
from partcraft.evaluation import Case, load_pilot_records
from partcraft.teacher import TeacherResponse

PROMPT = "Make a 40 mm by 25 mm plate that is 4 mm thick."
PROGRAM = (
    "import cadquery as cq\n"
    "result = cq.Workplane('XY').box(40, 25, 4, centered=(True, True, False))\n"
)
SETTINGS = {"arm": "base", "model": "stub", "endpoint": "http://stub", "max_tokens": 4096}


def case(case_id: str = "req-0001") -> Case:
    return Case(
        case_id=case_id,
        split="eval",
        tier=1,
        family="open_ended",
        assertable=False,
        spec=None,
        prompt=PROMPT,
    )


def reply(content: str) -> TeacherResponse:
    return TeacherResponse(
        content=content, usage={"completion_tokens": 10}, latency_s=0.1, finish_reason="stop",
        seed_sent=1,
    )


def test_one_case_is_answered_once_and_scored_by_the_pilot_report(tmp_path):
    """The arm writes the records the report reads; a mismatch would silently empty a table."""
    def generate(prompt):
        return reply(f"```python\n{PROGRAM}```\n")

    payload = run_case(case(), generate, tmp_path, settings=SETTINGS)

    assert payload["complete"] is True
    assert payload["attempt_count"] == 1
    written = tmp_path / "runs/req-0001/attempts.jsonl"
    attempts = [json.loads(line) for line in written.read_text().splitlines()]
    assert attempts[0]["program"] == PROGRAM
    records = load_pilot_records(tmp_path, [case()])
    assert records[0]["case_id"] == "req-0001"
    assert records[0]["receipt_complete"] is True


def test_a_reply_that_breaks_the_contract_is_recorded_rather_than_retried(tmp_path):
    """An arm has no repair: the failure is the measurement, so it must not vanish."""
    def generate(prompt):
        return reply("I would rather not.")

    payload = run_case(case(), generate, tmp_path, settings=SETTINGS)

    assert payload["status"] == "failed"
    attempt = json.loads((tmp_path / "runs/req-0001/attempts.jsonl").read_text().splitlines()[0])
    # No program reached the kernel, and the reason is recorded where the report looks for it.
    assert attempt["program"] is None
    assert attempt["execution"]["ok"] is False
    assert attempt["execution"]["error"]["code"] == "contract_violation"


def test_a_transport_failure_is_an_arm_result_and_not_an_exception(tmp_path):
    from partcraft.teacher import TeacherTransportError

    def generate(prompt):
        raise TeacherTransportError("gateway down")

    arm = run_arm([case("req-a"), case("req-b")], generate, tmp_path, settings=SETTINGS, workers=2)

    assert arm == {"transport_error": 2}
    assert (tmp_path / "runs/req-a/curation.json").is_file()


def test_resume_does_not_re_answer_a_case_it_already_has(tmp_path):
    calls = []

    def generate(prompt):
        calls.append(prompt)
        return reply(f"```python\n{PROGRAM}```\n")

    run_case(case(), generate, tmp_path, settings=SETTINGS)
    run_case(case(), generate, tmp_path, settings=SETTINGS, resume=True)

    assert len(calls) == 1


def test_a_repair_arm_sees_its_own_program_and_the_complaint(tmp_path):
    """repair@3 is only honest if the model is told what broke, in the same prompt shape."""
    prompts: list[str] = []

    def generate(prompt):
        prompts.append(prompt)
        if len(prompts) == 1:
            # The kernel rejects this: a work plane is not a vector pair.
            bad = "import cadquery as cq\nresult = cq.Workplane([0, 0, 0]).box(1, 1, 1)\n"
            return reply(f"```python\n{bad}```\n")
        return reply(f"```python\n{PROGRAM}```\n")

    from partcraft.repair import repair_prompt

    payload = run_case(
        case(), generate, tmp_path, settings=SETTINGS, max_attempts=3, repair=repair_prompt
    )

    assert payload["status"] == "success"
    assert payload["attempt_count"] == 2
    assert payload["stop_reason"] == "repaired"
    assert len(prompts) == 2
    assert "Your previous answer was" in prompts[1]
    assert "Workplane([0, 0, 0])" in prompts[1]
    assert "The program failed" in prompts[1]


def test_a_repair_loop_stops_when_the_second_answer_also_fails(tmp_path):
    def generate(prompt):
        bad = "import cadquery as cq\nresult = cq.Workplane([0, 0, 0]).box(1, 1, 1)\n"
        return reply(f"```python\n{bad}```\n")

    from partcraft.repair import repair_prompt

    payload = run_case(
        case(), generate, tmp_path, settings=SETTINGS, max_attempts=3, repair=repair_prompt
    )

    assert payload["status"] == "failed"
    assert payload["attempt_count"] == 3


def test_a_refusal_is_an_answer_and_is_not_argued_with(tmp_path):
    """Feeding a refusal back would teach the model that declining a bad request is wrong."""
    prompts: list[str] = []

    def generate(prompt):
        prompts.append(prompt)
        return reply("I cannot build that as one printable part; the arms come apart.")

    from partcraft.repair import repair_prompt

    payload = run_case(
        case(), generate, tmp_path, settings=SETTINGS, max_attempts=3, repair=repair_prompt
    )

    assert len(prompts) == 1
    assert payload["attempt_count"] == 1


def test_the_arm_cli_accepts_every_flag_the_repair_stage_passes():
    """A flag recorded in settings but missing from the parser is a stage that never runs."""
    import subprocess
    import sys

    output = subprocess.run(
        [sys.executable, "scripts/run_arm.py", "--help"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    for flag in ("--split", "--max-attempts", "--repetition-penalty", "--temperature", "--top-p"):
        assert flag in output, flag


def test_decoding_settings_reach_the_server_and_not_only_the_record(tmp_path):
    """An arm whose settings are written down but never sent is a different arm.

    ``teacher_for`` used to build a ``TeacherConfig`` without ``temperature``, so every arm decoded
    at the client default of 0.2 while its ``arm.json`` said 0.0. The record then described a
    controlled experiment that never happened.
    """
    from partcraft.arms import Arm, teacher_for

    arm = Arm(
        name="tuned",
        endpoint="http://stub",
        model="stub",
        temperature=0.0,
        top_p=0.9,
        repetition_penalty=1.05,
        enable_thinking=False,
    )
    client = teacher_for(arm, None)

    assert client.config.temperature == 0.0
    body = client.config.extra_body or {}
    assert body["top_p"] == 0.9
    assert body["repetition_penalty"] == 1.05
    assert body["chat_template_kwargs"]["enable_thinking"] is False


def test_a_program_that_runs_but_misses_the_stated_size_is_repaired(tmp_path):
    """Executing is not being right, and the loop used to treat it as if it were.

    The first program is valid CadQuery and runs cleanly; it is simply 20 mm wide where the request
    says 40 mm. Nothing about the kernel result distinguishes it from a correct answer, so a loop
    that stops on ``execution.ok`` can never repair it.
    """
    prompts: list[str] = []

    def generate(prompt):
        prompts.append(prompt)
        if len(prompts) == 1:
            wrong = (
                "import cadquery as cq\n"
                "result = cq.Workplane('XY').box(20, 25, 4, centered=(True, True, False))\n"
            )
            return reply(f"```python\n{wrong}```\n")
        return reply(f"```python\n{PROGRAM}```\n")

    from partcraft.repair import repair_prompt

    sized = Case(
        case_id="req-0002",
        split="eval",
        tier=1,
        family="open_ended",
        assertable=False,
        spec=None,
        prompt="Make a plate that is 40 x 25 x 4 mm overall.",
    )
    payload = run_case(
        sized, generate, tmp_path, settings=SETTINGS, max_attempts=3, repair=repair_prompt
    )

    assert payload["attempt_count"] == 2, payload
    assert "the request says" in prompts[1]
    assert "sizes" in prompts[1]
