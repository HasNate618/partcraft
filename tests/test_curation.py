"""Tests for the checkpointed offline curation loop."""

from __future__ import annotations

import dataclasses
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from partcraft.contract import extract_program
from partcraft.curation import (
    MAX_TRUNCATION_RETRIES,
    AttemptRecord,
    _attempt_defects,
    _feedback_for,
    curate_case,
    curate_cases,
    link_assembly,
)
from partcraft.evaluation import Case
from partcraft.executor import ExecutionResult
from partcraft.prompt_checks import Expectation, ExpectationResult
from partcraft.specs import PartSpec
from partcraft.teacher import TeacherResponse, TeacherTransportError, format_feedback

# Slow lane: this test pays a fixed external-process price for a worker or the slicer.
pytestmark = pytest.mark.slow


def print_spec(intent: bool = False) -> dict:
    return {
        "intent": intent,
        "printer": "prusa_mk4_checked-in-profile",
        "material": "PLA",
        "bed": [250.0, 210.0, 210.0],
        "mating": None,
    }


def plate_spec(**changes) -> PartSpec:
    data = {
        "kind": "plate",
        "use_case": "a plain plate",
        "units": "mm",
        "L": 40.0,
        "W": 25.0,
        "T": 4.0,
        "height": None,
        "arms": None,
        "holes": [],
        "cuts": [],
        "print": print_spec(),
        "notes": "",
        "missing": [],
    }
    data.update(changes)
    return PartSpec.from_dict(data)


def hole_spec(*, anchored: bool) -> PartSpec:
    return plate_spec(
        holes=[
            {
                "d": 5.0,
                "count": 1,
                "arrangement": "single",
                "anchor": None if not anchored else {"face": "Z+", "offset": [0.0, 0.0]},
                "spacing": None,
                "direction": None,
            }
        ]
    )


def make_case(
    spec: PartSpec | None = None, *, split: str = "dev", print_intent: bool = False
) -> Case:
    return Case(
        case_id="dev-plate-test",
        split=split,
        tier=1,
        family="plate" if spec is not None else "open_ended",
        assertable=spec is not None,
        spec=spec,
        prompt="Make a 40 mm by 25 mm plate that is 4 mm thick.",
        print_intent=print_intent,
    )


def fenced(code: str) -> str:
    return f"```python\n{code}```\n"


def plate_program(length: float = 40.0, width: float = 25.0, thickness: float = 4.0) -> str:
    return fenced(
        "import cadquery as cq\n"
        f"result = cq.Workplane('XY').box({length}, {width}, {thickness}, "
        "centered=(True, True, False))\n"
    )


def drilled_plate_program() -> str:
    return fenced(
        "import cadquery as cq\n"
        "result = cq.Workplane('XY').box(40, 25, 4, centered=(True, True, False))"
        ".faces('>Z').workplane().hole(5)\n"
    )


class TransportFailure(TeacherTransportError):
    """A scripted teacher failure before a usable response arrives."""


class ScriptedTeacher:
    """Return scripted responses in order and count calls across invocations."""

    def __init__(self, responses, config=None) -> None:
        self.responses = list(responses)
        self.config = config
        self.calls = 0
        self.requests: list[dict] = []

    finish_reasons: dict[int, str] = {}

    def complete(
        self,
        prompt: str,
        feedback: dict | None,
        program: str | None = None,
        *,
        history=(),
    ):
        self.requests.append(
            {
                "prompt": prompt,
                "feedback": feedback,
                "program": program,
                "history": tuple(history),
            }
        )
        index = self.calls
        self.calls += 1
        if index >= len(self.responses):
            raise AssertionError(f"unexpected teacher call {self.calls}")
        item = self.responses[index]
        if isinstance(item, BaseException):
            raise item
        return TeacherResponse(
            content=item,
            usage={"prompt_tokens": 10, "completion_tokens": 20},
            latency_s=0.01,
            finish_reason=self.finish_reasons.get(self.calls, "stop"),
            seed_sent=True,
        )


def casing(tmp_path: Path) -> Path:
    return tmp_path / "runs" / "dev-plate-test"


def read_index(tmp_path: Path) -> dict:
    return json.loads((casing(tmp_path) / "curation.json").read_text())


def attempt_lines(tmp_path: Path) -> list[str]:
    return (casing(tmp_path) / "attempts.jsonl").read_text().splitlines()


def test_spec_mismatch_triggers_offline_repair(tmp_path):
    teacher = ScriptedTeacher([plate_program(length=50.0), plate_program()])

    result = curate_case(make_case(plate_spec()), teacher, results_dir=tmp_path, max_attempts=2)

    assert result.status == "success"
    assert result.final_spec_check.passed
    assert result.attempts[0].spec_check.status == "fail"
    assert result.attempts[1].feedback["kind"] == "spec_mismatch"
    assert teacher.calls == 2
    assert teacher.requests[1]["program"] == plate_program(length=50.0)

    index = read_index(tmp_path)
    failed, passed = index["attempts"]
    assert failed["execution_ok"] is True
    assert failed["spec_status"] == "fail"
    assert failed["print_ready"] is None
    assert passed["execution_ok"] is True
    assert passed["spec_status"] == "pass"
    assert passed["print_ready"] is True


def test_transport_failure_preserves_prior_attempt_and_resumes(tmp_path):
    teacher = ScriptedTeacher(
        [plate_program(length=50.0), TransportFailure("connection lost"), plate_program()]
    )

    first = curate_case(make_case(plate_spec()), teacher, results_dir=tmp_path, max_attempts=3)
    assert first.transport_error
    assert len(first.attempts) == 1
    before = attempt_lines(tmp_path)
    assert len(before) == 1

    resumed = curate_case(
        make_case(plate_spec()), teacher, results_dir=tmp_path, max_attempts=3, resume=True
    )
    assert len(resumed.attempts) == 2
    assert resumed.status == "success"
    assert teacher.calls == 3
    assert attempt_lines(tmp_path)[0] == before[0]


def test_contract_violation_is_repaired(tmp_path):
    teacher = ScriptedTeacher(["prose without a fenced block", plate_program()])

    result = curate_case(make_case(plate_spec()), teacher, results_dir=tmp_path, max_attempts=2)

    assert result.attempts[0].execution.error["code"] == "contract_violation"
    assert result.attempts[1].feedback["kind"] == "execution_error"
    assert "line" not in result.attempts[1].feedback
    assert result.final_spec_check.passed


def test_print_warning_triggers_one_repair_when_print_intent_is_true(tmp_path):
    case = make_case(plate_spec(T=0.4, print=print_spec(intent=True)))
    teacher = ScriptedTeacher([plate_program(thickness=0.4), plate_program(thickness=0.4)])

    result = curate_case(case, teacher, results_dir=tmp_path, max_attempts=2)

    assert result.attempts[0].print_verdict["print_ready"] is False
    assert result.attempts[1].feedback["kind"] == "print_warning"
    assert teacher.calls == 2


def test_print_warning_repairs_an_open_ended_case_that_declares_print_intent(tmp_path):
    """Open-ended cases have no spec to speak for them, so the case itself declares the intent."""
    case = make_case(None, print_intent=True)
    teacher = ScriptedTeacher([plate_program(thickness=0.4), plate_program(thickness=0.4)])

    result = curate_case(case, teacher, results_dir=tmp_path, max_attempts=2)

    assert result.attempts[0].print_verdict["print_ready"] is False
    assert result.attempts[1].feedback["kind"] == "print_warning"
    assert result.attempts[1].feedback["hard_warnings"]
    assert teacher.calls == 2


def test_print_warning_does_not_repair_an_open_ended_case_without_print_intent(tmp_path):
    case = make_case(None)
    teacher = ScriptedTeacher([plate_program(thickness=0.4), plate_program(thickness=0.4)])

    result = curate_case(case, teacher, results_dir=tmp_path, max_attempts=2)

    assert result.attempts[0].print_verdict["print_ready"] is False
    assert teacher.calls == 1


def test_open_ended_attempt_records_the_dimensions_its_prompt_stated(tmp_path):
    """A part can execute and slice cleanly while being double the size the prompt asked for."""
    case = Case(
        case_id="dev-plate-test",
        split="dev",
        tier=3,
        family="open_ended",
        assertable=False,
        spec=None,
        prompt="Make a 40 x 25 x 4 mm plate.",
    )
    teacher = ScriptedTeacher([plate_program(length=120.0)])

    result = curate_case(case, teacher, results_dir=tmp_path, max_attempts=1)

    checks = result.attempts[0].prompt_checks
    assert [check.expectation.kind for check in checks] == ["bbox_triple"]
    assert checks[0].status == "fail"
    assert "120.0 mm against 40.0 mm" in checks[0].detail


def _slice_error_record() -> AttemptRecord:
    return AttemptRecord(
        attempt=1,
        run_id="harness-attempt-1",
        prompt="Make something.",
        feedback=None,
        response="```python\nresult = None\n```",
        program="result = None",
        execution=None,  # never reached: the guard returns on record.error
        spec_check=None,
        print_verdict=None,
        usage={},
        latency_s=1.0,
        finish_reason="stop",
        error={"code": "slice_error", "message": "ValueError: no G-code"},
        created_at="2026-11-29T00:00:00Z",
        metadata={},
    )


def test_slice_error_becomes_a_print_repair_packet_for_a_print_intent_case():
    """A slicer that chokes is print evidence, not a dead end: the model can fix manifoldness."""
    packet = _feedback_for(
        make_case(None, print_intent=True),
        _slice_error_record(),
        can_retry=True,
        visual_critic=None,
    )

    assert packet["kind"] == "print_warning"
    assert "slicer" in packet["hard_warnings"][0].lower()


def test_slice_error_stops_a_case_that_did_not_claim_print_intent():
    packet = _feedback_for(
        make_case(None),
        _slice_error_record(),
        can_retry=True,
        visual_critic=None,
    )

    assert packet is None


def test_print_warning_does_not_repair_when_print_intent_is_false(tmp_path):
    case = make_case(plate_spec(T=0.4))
    teacher = ScriptedTeacher([plate_program(thickness=0.4)])

    result = curate_case(case, teacher, results_dir=tmp_path, max_attempts=2)

    assert result.attempts[0].print_verdict["print_ready"] is False
    assert teacher.calls == 1
    assert result.status == "success"


def test_unasserted_spec_check_does_not_trigger_retry(tmp_path):
    teacher = ScriptedTeacher([drilled_plate_program()])

    result = curate_case(
        make_case(hole_spec(anchored=False)), teacher, results_dir=tmp_path, max_attempts=2
    )

    assert result.attempts[0].spec_check.status == "unasserted"
    assert result.final_spec_check.status == "unasserted"
    assert teacher.calls == 1


def test_execution_feedback_carries_the_failing_source_line(tmp_path):
    failing = fenced(
        "import cadquery as cq\n"
        "box = cq.Workplane('XY')\n"
        "result = box.notARealMethod()\n"
    )
    teacher = ScriptedTeacher([failing, plate_program()])

    result = curate_case(make_case(plate_spec()), teacher, results_dir=tmp_path, max_attempts=2)

    assert result.attempts[0].execution.error["code"] == "api_hallucination"
    assert result.attempts[1].feedback["line"] == 3


def test_a_train_split_case_is_curated(tmp_path):
    """The corpus is built from train cases; only eval is frozen."""
    teacher = ScriptedTeacher([plate_program()])

    result = curate_case(
        make_case(plate_spec(), split="train"), teacher, results_dir=tmp_path, max_attempts=1
    )

    assert result.attempts[0].execution.ok is True
    assert read_index(tmp_path)["split"] == "train"


def test_eval_split_case_is_refused(tmp_path):
    teacher = ScriptedTeacher([plate_program()])

    with pytest.raises(ValueError, match="eval"):
        curate_case(
            make_case(plate_spec(), split="eval"), teacher, results_dir=tmp_path, max_attempts=1
        )

    assert not casing(tmp_path).exists()
    assert teacher.calls == 0


def test_resume_false_over_existing_case_directory_raises(tmp_path):
    teacher = ScriptedTeacher([plate_program()])
    curate_case(make_case(plate_spec()), teacher, results_dir=tmp_path, max_attempts=1)
    before = attempt_lines(tmp_path)

    with pytest.raises(FileExistsError, match="resume"):
        curate_case(make_case(plate_spec()), teacher, results_dir=tmp_path, max_attempts=1)

    assert attempt_lines(tmp_path) == before


def test_curation_json_records_transport_error_and_attempts_survive(tmp_path):
    teacher = ScriptedTeacher(
        [plate_program(length=50.0), TransportFailure("quota exhausted"), plate_program()]
    )
    curate_case(make_case(plate_spec()), teacher, results_dir=tmp_path, max_attempts=3)

    index = read_index(tmp_path)
    assert index["status"] == "transport_error"
    assert index["complete"] is False
    assert index["stop_reason"] == "teacher_error"
    assert "quota exhausted" in index["transport_error"]
    assert index["attempt_count"] == 1
    assert len(attempt_lines(tmp_path)) == 1

    curate_case(
        make_case(plate_spec()), teacher, results_dir=tmp_path, max_attempts=3, resume=True
    )

    index = read_index(tmp_path)
    assert index["status"] == "success"
    assert index["complete"] is True
    assert index["stop_reason"] == "success"
    assert index["transport_error"] is None
    assert "quota exhausted" in index["transport_errors"][0]["error"]
    assert index["attempt_count"] == 2
    assert len(attempt_lines(tmp_path)) == 2


def test_completed_resume_returns_stored_result_without_teacher_call(tmp_path):
    teacher = ScriptedTeacher([plate_program()])
    first = curate_case(make_case(plate_spec()), teacher, results_dir=tmp_path, max_attempts=1)
    calls = teacher.calls

    second = curate_case(
        make_case(plate_spec()), teacher, results_dir=tmp_path, max_attempts=1, resume=True
    )

    assert teacher.calls == calls
    assert second.status == first.status == "success"
    assert len(second.attempts) == 1


def test_unexpected_exception_leaves_an_interrupted_resumable_index(tmp_path):
    teacher = ScriptedTeacher(
        [
            plate_program(length=50.0),
            RuntimeError("unexpected execution failure"),
            plate_program(),
        ]
    )

    with pytest.raises(RuntimeError, match="unexpected execution failure"):
        curate_case(make_case(plate_spec()), teacher, results_dir=tmp_path, max_attempts=3)

    index = read_index(tmp_path)
    assert index["status"] == "failed"
    assert index["complete"] is False
    assert index["stop_reason"] == "interrupted"
    assert index["attempt_count"] == 1
    assert len(attempt_lines(tmp_path)) == 1
    assert teacher.calls == 2

    resumed = curate_case(
        make_case(plate_spec()), teacher, results_dir=tmp_path, max_attempts=3, resume=True
    )

    assert teacher.calls == 3
    assert [record.attempt for record in resumed.attempts] == [1, 2]
    assert resumed.status == "success"
    final_index = read_index(tmp_path)
    assert final_index["complete"] is True
    assert final_index["stop_reason"] == "success"


def test_resume_refuses_mismatched_spec_provenance(tmp_path):
    teacher = ScriptedTeacher([plate_program()])
    curate_case(make_case(plate_spec()), teacher, results_dir=tmp_path, max_attempts=1)
    calls = teacher.calls

    with pytest.raises(ValueError, match="dev-plate-test.*spec_hash"):
        curate_case(
            make_case(plate_spec(L=41.0)),
            teacher,
            results_dir=tmp_path,
            max_attempts=1,
            resume=True,
        )

    assert teacher.calls == calls
    assert len(attempt_lines(tmp_path)) == 1


def test_visual_critic_runs_only_after_deterministic_pass(tmp_path):
    seen: list[tuple[dict, Path]] = []

    def critic(case, execution, stl_path):
        seen.append((execution, stl_path))
        return "the upright looks too thin near the base"

    teacher = ScriptedTeacher([plate_program(), plate_program()])
    result = curate_case(
        make_case(plate_spec()),
        teacher,
        results_dir=tmp_path,
        max_attempts=2,
        visual_critic=critic,
    )

    assert len(seen) == 1
    assert isinstance(seen[0][0], dict)
    assert seen[0][1].is_file()
    assert result.attempts[1].feedback["kind"] == "visual_critique"
    assert result.status == "success"


def test_visual_critic_cannot_make_a_failing_part_pass(tmp_path):
    called: list[str] = []

    def critic(case, execution, stl_path):
        called.append(case.case_id)
        return "try again"

    teacher = ScriptedTeacher([plate_program(length=50.0), plate_program(length=50.0)])
    result = curate_case(
        make_case(plate_spec()),
        teacher,
        results_dir=tmp_path,
        max_attempts=2,
        visual_critic=critic,
    )

    assert called == []
    assert result.final_spec_check.passed is False
    assert result.status == "failed"


def test_artifacts_record_provenance_hashes_and_attempt_history(tmp_path):
    config = SimpleNamespace(
        model="test-model",
        endpoint="http://test.invalid/v1",
        temperature=0.2,
        seed=7,
        max_tokens=99,
        reasoning_effort="low",
        print_constraints=False,
    )
    program = plate_program()
    teacher = ScriptedTeacher([program], config=config)

    result = curate_case(make_case(plate_spec()), teacher, results_dir=tmp_path, max_attempts=1)

    receipt_path = casing(tmp_path) / "runs" / "harness-attempt-1" / "receipt.json"
    receipt = json.loads(receipt_path.read_text())
    metadata = receipt["metadata"]
    assert metadata["arm"] == "curation"
    assert metadata["case_id"] == "dev-plate-test"
    assert metadata["split"] == "dev"
    assert metadata["tier"] == 1
    assert metadata["model"] == "test-model"
    assert metadata["endpoint"] == "http://test.invalid/v1"
    assert metadata["temperature"] == 0.2
    assert metadata["seed"] == 7
    assert metadata["max_tokens"] == 99
    assert metadata["reasoning_effort"] == "low"
    assert metadata["prompt_hash"] == hashlib.sha256(
        b"Make a 40 mm by 25 mm plate that is 4 mm thick."
    ).hexdigest()
    assert metadata["spec_hash"] == hashlib.sha256(
        json.dumps(make_case(plate_spec()).spec.to_dict(), sort_keys=True).encode()
    ).hexdigest()
    assert metadata["code_hash"] == hashlib.sha256(extract_program(program).encode()).hexdigest()
    assert metadata["started_at"]
    assert receipt["attempt_transcripts"][0]["program"] == program

    index = read_index(tmp_path)
    assert index["provenance"]["model"] == "test-model"
    assert index["provenance"]["prompt_hash"] == metadata["prompt_hash"]
    assert index["attempts"][0]["run_id"] == "harness-attempt-1"
    assert index["attempts"][0]["code_hash"] == metadata["code_hash"]
    assert index["attempts"][0]["execution_ok"] is True
    assert index["attempts"][0]["spec_status"] == "pass"
    assert index["attempts"][0]["print_ready"] is True
    assert result.attempts[0].run_id == "harness-attempt-1"
    assert result.curation_path == casing(tmp_path) / "curation.json"


def test_harness_run_ids_are_deterministic(tmp_path):
    first_dir = tmp_path / "first"
    second_dir = tmp_path / "second"
    for results_dir in (first_dir, second_dir):
        curate_case(
            make_case(plate_spec()),
            ScriptedTeacher([plate_program()]),
            results_dir=results_dir,
            max_attempts=1,
        )

    for results_dir in (first_dir, second_dir):
        receipt = (
            casing(results_dir) / "runs" / "harness-attempt-1" / "receipt.json"
        )
        assert receipt.is_file()


def test_curation_is_not_imported_by_runtime_modules():
    package = Path(__file__).resolve().parents[1] / "partcraft"
    offenders = []
    for path in package.rglob("*.py"):
        if path.name == "curation.py":
            continue
        text = path.read_text(encoding="utf-8")
        if "from partcraft.curation" in text or "import curation" in text:
            offenders.append(str(path.relative_to(package.parent)))
    assert offenders == []


def test_import_opens_no_network_connection():
    repository = Path(__file__).resolve().parents[1]
    script = (
        "import socket\n"
        "def deny(*args, **kwargs):\n"
        "    raise AssertionError('network access during import')\n"
        "socket.socket.connect = deny\n"
        "socket.socket.connect_ex = deny\n"
        "socket.create_connection = deny\n"
        "import partcraft.curation\n"
    )
    completed = subprocess.run(
        [sys.executable, "-c", script],
        cwd=repository,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr


def test_curate_cases_runs_a_bounded_pool(tmp_path):
    cases = [make_case() for _ in range(4)]
    for index, case in enumerate(cases):
        object.__setattr__(case, "case_id", f"dev-plate-{index:03d}")
    teacher = ScriptedTeacher([plate_program()] * 4)
    sweep = curate_cases(
        cases,
        teacher,
        results_dir=tmp_path,
        max_attempts=1,
        max_workers=4,
    )
    assert [result.status for result in sweep.results] == ["success"] * 4
    assert sweep.halted is False
    assert sweep.skipped == ()
    assert teacher.calls == 4
    for case in cases:
        assert (tmp_path / "runs" / case.case_id / "curation.json").is_file()


def test_curate_cases_halts_after_consecutive_transport_failures(tmp_path):
    cases = [make_case() for _ in range(6)]
    for index, case in enumerate(cases):
        object.__setattr__(case, "case_id", f"dev-plate-{index:03d}")
    teacher = ScriptedTeacher([TransportFailure("down")] * 6)
    sweep = curate_cases(
        cases,
        teacher,
        results_dir=tmp_path,
        max_attempts=1,
        max_workers=1,
        stop_after_transport_failures=2,
    )
    assert sweep.halted is True
    assert len(sweep.results) == 2
    assert len(sweep.skipped) == 4
    assert sweep.skipped[0] == "dev-plate-002"


def test_curate_cases_resumes_completed_cases(tmp_path):
    case = make_case()
    object.__setattr__(case, "case_id", "dev-plate-000")
    first = ScriptedTeacher([plate_program()])
    curate_cases([case], first, results_dir=tmp_path, max_attempts=1, max_workers=1)
    second = ScriptedTeacher([])
    sweep = curate_cases(
        [case], second, results_dir=tmp_path, max_attempts=1, max_workers=1, resume=True
    )
    assert sweep.results[0].status == "success"
    assert second.calls == 0


def _attempt_with_error(error: dict) -> AttemptRecord:
    from partcraft.executor import ExecutionResult

    return AttemptRecord(
        attempt=1,
        run_id="harness-attempt-1",
        prompt="Make a plate.",
        feedback=None,
        response="",
        program=None,
        execution=ExecutionResult(
            ok=False,
            error=error,
            measurement=None,
            elapsed_s=0.0,
            dfam=None,
            stderr="",
            stl_path=None,
        ),
        spec_check=None,
        print_verdict=None,
        usage={},
        latency_s=0.0,
        finish_reason="length",
        error=error,
        created_at="2026-11-29T00:00:00Z",
        metadata={},
        prompt_checks=(),
    )


def test_an_open_ended_case_that_misses_the_print_check_is_not_a_success(tmp_path):
    """hard-001: print_intent true, print_ready false, and curation.json said success."""
    case = make_case(None, print_intent=True)
    teacher = ScriptedTeacher([plate_program(thickness=0.4)])

    result = curate_case(case, teacher, results_dir=tmp_path, max_attempts=1)

    assert result.attempts[-1].print_verdict["print_ready"] is False
    assert result.status == "failed"
    assert read_index(tmp_path)["status"] == "failed"


def test_a_case_that_ran_out_of_attempts_while_owing_a_repair_is_not_a_success(tmp_path):
    case = make_case(None, print_intent=True)
    teacher = ScriptedTeacher([plate_program(thickness=0.4), plate_program(thickness=0.4)])

    result = curate_case(case, teacher, results_dir=tmp_path, max_attempts=2)

    assert result.status == "failed"
    assert result.stop_reason == "attempts_exhausted"


def test_a_reply_cut_off_at_the_token_limit_is_recorded_as_truncated(tmp_path):
    """A reply with no closing fence is a truncation, not a malformed-contract failure."""
    case = make_case()
    teacher = ScriptedTeacher([plate_program()])
    teacher.complete = lambda prompt, feedback, program=None, **_: TeacherResponse(
        content="import cadquery as cq\nresult = cq.Workplane('XY').box(40, 25,",
        usage={"prompt_tokens": 10, "completion_tokens": 49152},
        latency_s=0.01,
        finish_reason="length",
        seed_sent=True,
    )

    result = curate_case(case, teacher, results_dir=tmp_path, max_attempts=1)

    assert result.attempts[0].error["code"] == "truncated"
    assert result.status == "failed"


def test_a_truncated_reply_is_told_it_ran_out_of_room_not_that_the_format_was_wrong():
    record = _attempt_with_error({"code": "truncated", "message": "hit the limit"})

    packet = _feedback_for(make_case(), record, can_retry=True, visual_critic=None)

    assert packet["kind"] == "truncated"
    assert "token limit" in format_feedback(packet)


def test_an_unavailable_slicer_does_not_blame_the_geometry(tmp_path, monkeypatch):
    import partcraft.curation as curation

    def explode(*_args, **_kwargs):
        raise FileNotFoundError("PrusaSlicer")

    monkeypatch.setattr(curation, "slice_existing_run", explode)
    case = make_case(None, print_intent=True)
    teacher = ScriptedTeacher([plate_program()])

    result = curate_case(case, teacher, results_dir=tmp_path, max_attempts=1)

    assert result.attempts[0].error["code"] == "slicer_unavailable"


def test_a_case_that_raises_is_reported_instead_of_vanishing(tmp_path, monkeypatch):
    import partcraft.curation as curation

    def explode(*_args, **_kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(curation, "curate_case", explode)

    sweep = curate_cases(
        [make_case()], ScriptedTeacher([]), results_dir=tmp_path, max_workers=1
    )

    assert sweep.skipped == ("dev-plate-test",)
    assert sweep.errors and "disk full" in sweep.errors[0][1]


def boss_program() -> str:
    return fenced(
        "import cadquery as cq\n"
        "result = cq.Workplane('XY').box(60, 40, 4).faces('>Z').workplane()"
        ".circle(15.0).extrude(12.0)\n"
    )


def lid_program(clearance: float = 0.4) -> str:
    bore = 15.0 + clearance
    return fenced(
        "import cadquery as cq\n"
        "result = cq.Workplane('XY').circle(19.0).extrude(16.0)"
        ".faces('<Z').workplane()"
        f".circle({bore}).cutBlind(-14.0)\n"
    )


def _curate(name, program, tmp_path):
    return curate_case(
        make_case(None),
        ScriptedTeacher([program]),
        results_dir=Path(tmp_path) / name,
        max_attempts=1,
    )


def test_two_curated_parts_are_judged_as_an_assembly(tmp_path):
    first = _curate("boss", boss_program(), tmp_path)
    second = _curate("lid", lid_program(), tmp_path)

    verdict = link_assembly(first, second)

    assert verdict["status"] == "pass"
    assert verdict["interference_mm3"] == 0.0
    assert (second.curation_path.parent / "assembly.json").is_file()


def test_an_undrilled_bore_fails_the_assembly(tmp_path):
    first = _curate("boss", boss_program(), tmp_path)
    second = _curate("tight", lid_program(clearance=-0.15), tmp_path)

    verdict = link_assembly(first, second)

    assert verdict["status"] == "fail"
    assert verdict["interference_mm3"] > verdict["tolerance_mm3"]


def test_a_pair_with_a_missing_part_is_unverifiable_not_failed(tmp_path):
    """A part that never built says nothing about whether the two would fit."""
    broken = fenced("import cadquery as cq\nresult = cq.Workplane('XY').nope()\n")
    first = _curate("broken", broken, tmp_path)
    second = _curate("lid", lid_program(), tmp_path)

    verdict = link_assembly(first, second)

    assert verdict["status"] == "assembly_unverifiable"
    assert verdict["reason"] == "missing_part"


class _SessionTeacher(ScriptedTeacher):
    """A teacher that records the conversations it was pinned to."""

    def __init__(self, responses, config=None) -> None:
        super().__init__(responses, config)
        self.sessions: list[str] = []

    def with_session(self, session_id: str) -> _SessionTeacher:
        self.sessions.append(session_id)
        return self


def test_a_case_pins_the_teacher_to_one_conversation(tmp_path):
    """Every attempt in a case reads the same prefix, so it should be one session, not three."""
    teacher = _SessionTeacher([fenced(plate_program())])
    case = make_case()

    curate_case(case, teacher, results_dir=tmp_path, max_attempts=1)

    assert teacher.sessions == [case.case_id]


def test_a_teacher_without_session_affinity_is_used_as_it_comes(tmp_path):
    teacher = ScriptedTeacher([fenced(plate_program())])

    result = curate_case(make_case(), teacher, results_dir=tmp_path, max_attempts=1)

    assert result.status


DECLINE = (
    "I can't make this as one part and also have it come apart: those are two different "
    "designs. A single printed part has no seam to open. If you want it to open, I'd build two "
    "halves with a hinge; if it has to be one part, the opening has to go."
)


def impossible_case() -> Case:
    """A case whose request cannot be met, carrying the specification that says why."""
    from partcraft.requests import RequestSpec

    request = RequestSpec(
        object="cradle",
        action="holds",
        target="a 20 mm light bar",
        specificity="partial",
        mechanism="snap fit",
        constraints=("one part only", "must come apart again"),
        flavour=False,
        size_class="handheld",
        rough_size=90,
        feasible=False,
        impossible_kind="contradictory",
    )
    return Case(
        case_id="req-impossible-001",
        split="train",
        tier=3,
        family="open_ended",
        assertable=False,
        spec=None,
        prompt="I need a cradle that holds a 20 mm light bar that is one part only and has to "
        "come apart again.",
        request=request,
    )


def test_declining_an_impossible_request_is_the_success(tmp_path):
    """Asking for a program after a correct refusal would be asking the teacher to stop being
    right, and retrying it bills for the privilege."""
    teacher = ScriptedTeacher([DECLINE])

    result = curate_case(impossible_case(), teacher, results_dir=tmp_path, max_attempts=3)

    assert result.status == "success"
    assert teacher.calls == 1
    assert result.attempts[0].refusal == {
        "expected": True,
        "observed": True,
        "kind": "contradictory",
    }
    index_path = tmp_path / "runs" / "req-impossible-001" / "curation.json"
    assert json.loads(index_path.read_text())["attempts"][0]["refusal"]["observed"] is True


def test_building_the_impossible_anyway_is_recorded_as_not_declining(tmp_path):
    teacher = ScriptedTeacher([plate_program(), plate_program(), plate_program()])

    result = curate_case(impossible_case(), teacher, results_dir=tmp_path, max_attempts=1)

    assert result.attempts[0].refusal == {
        "expected": True,
        "observed": False,
        "kind": "contradictory",
    }
    # A cradle built as a solid plate is also the wrong kind of thing, which the archetype check
    # now says out loud.
    assert result.status == "failed"
    assert [check["status"] for check in result.attempts[0].archetype_checks] == ["fail"]


def test_a_decline_on_an_ordinary_request_is_still_a_failure(tmp_path):
    teacher = ScriptedTeacher([DECLINE])

    result = curate_case(make_case(), teacher, results_dir=tmp_path, max_attempts=1)

    assert result.status == "failed"
    assert result.attempts[0].refusal == {"expected": False, "observed": True, "kind": None}


def test_a_truncated_reply_is_not_read_as_a_decline(tmp_path):
    """Both have no program; only one of them is refusing."""
    class Truncated(ScriptedTeacher):
        def complete(self, prompt, feedback, program=None):
            self.calls += 1
            return TeacherResponse(
                content=DECLINE,
                usage={"completion_tokens": 5},
                latency_s=0.01,
                finish_reason="length",
                seed_sent=True,
            )

    result = curate_case(impossible_case(), Truncated([]), results_dir=tmp_path, max_attempts=1)

    assert result.attempts[0].refusal == {
        "expected": True,
        "observed": False,
        "kind": "contradictory",
    }
    assert result.status == "failed"


def test_the_refusal_record_survives_a_resume(tmp_path):
    first = ScriptedTeacher([DECLINE])
    curate_case(impossible_case(), first, results_dir=tmp_path, max_attempts=3)

    second = ScriptedTeacher([])
    resumed = curate_case(
        impossible_case(), second, results_dir=tmp_path, max_attempts=3, resume=True
    )

    assert second.calls == 0
    assert resumed.status == "success"
    assert resumed.attempts[0].refusal == {
        "expected": True,
        "observed": True,
        "kind": "contradictory",
    }


OVERSIZE_PROGRAM = """```python
import cadquery as cq

result = cq.Workplane("XY").box(400, 120, 20)
```
"""


def test_a_part_bigger_than_the_bed_is_not_called_a_mesh_defect(tmp_path):
    """A 400 mm housing answered a 400 mm drawer request. The slicer was never the problem."""
    teacher = ScriptedTeacher([OVERSIZE_PROGRAM])

    result = curate_case(make_case(), teacher, results_dir=tmp_path, max_attempts=3)

    assert result.status == "failed"
    assert result.attempts[-1].error["code"] == "exceeds_bed"
    assert "400.0 mm" in result.attempts[-1].error["message"]
    assert "bed" in result.attempts[-1].error["message"]
    assert teacher.calls == 1


def print_feedback_case() -> Case:
    """A plain case that asks for print repair without gating the verdict on it."""
    case = make_case()
    return type(case)(
        case_id=case.case_id,
        split=case.split,
        tier=case.tier,
        family=case.family,
        assertable=case.assertable,
        spec=case.spec,
        prompt=case.prompt,
        print_intent=False,
        print_feedback=True,
    )


THIN_WALL_PROGRAM = """```python
import cadquery as cq

result = cq.Workplane("XY").box(40, 25, 0.4)
```
"""


def test_print_feedback_repairs_a_wall_without_gating_on_it(tmp_path):
    """A 0.4 mm wall is worth a repair packet, not worth failing correct geometry."""
    teacher = _SessionTeacher([THIN_WALL_PROGRAM, plate_program(thickness=4.0)])

    result = curate_case(print_feedback_case(), teacher, results_dir=tmp_path, max_attempts=2)

    assert teacher.calls == 2
    assert result.attempts[1].feedback["kind"] == "print_warning"
    assert "0.40 mm" in result.attempts[1].feedback["hard_warnings"][0]
    assert result.status == "success"
    assert result.attempts[-1].print_verdict["print_ready"] is True


def test_a_truncated_reply_does_not_spend_a_repair_attempt(tmp_path):
    """Being cut off at the token ceiling says nothing about whether the model can do the job."""
    cut_off = "```python\nimport cadquery as cq\nresult = cq.Workplane('XY').box(40, 25, "
    teacher = _SessionTeacher([cut_off, plate_program(thickness=4.0)])
    teacher.finish_reasons = {1: "length"}
    case = make_case()
    case = type(case)(
        case_id=case.case_id,
        split=case.split,
        tier=case.tier,
        family=case.family,
        assertable=case.assertable,
        spec=case.spec,
        prompt=case.prompt,
        print_intent=False,
        print_feedback=False,
    )

    result = curate_case(case, teacher, results_dir=tmp_path, max_attempts=1)

    assert teacher.calls == 2
    assert result.attempts[0].error["code"] == "truncated"
    assert result.attempts[1].error is None


def test_truncation_retries_are_capped(tmp_path):
    """Two runaway replies and the case is spending money on a runaway, not on a repair."""
    cut_off = "```python\nimport cadquery as cq\nresult = cq.Workplane('XY').box(40, 25, "
    teacher = _SessionTeacher([cut_off] * 6)
    teacher.finish_reasons = {index: "length" for index in range(1, 7)}

    result = curate_case(make_case(), teacher, results_dir=tmp_path, max_attempts=3)

    assert teacher.calls == 1 + MAX_TRUNCATION_RETRIES
    assert result.status == "failed"
    assert result.attempts[-1].error["code"] == "truncated"


def test_a_repair_names_the_defects_from_every_earlier_attempt(tmp_path):
    """A living hinge thickened its wall, collapsed an overhang, and ran out of attempts."""
    teacher = _SessionTeacher([THIN_WALL_PROGRAM, THIN_WALL_PROGRAM, plate_program(thickness=4.0)])

    curate_case(print_feedback_case(), teacher, results_dir=tmp_path, max_attempts=3)

    third = teacher.requests[2]["feedback"]
    assert third["kind"] == "print_warning"
    assert third["earlier_attempts"]
    assert "0.40 mm" in " ".join(third["earlier_attempts"][0]["defects"])
    rendered = format_feedback(third)
    assert "earlier attempts" in rendered
    assert "one program, not one per attempt" in rendered


def test_one_defect_is_named_once_even_when_both_lists_carry_it():
    """A stability warning that fails the part appears in two forms; the packet said nine problems
    where there were three."""
    from types import SimpleNamespace

    record = SimpleNamespace(
        attempt=1,
        error=None,
        print_verdict={
            "hard_warnings": [
                "minimum measured wall 0.42 mm is below 0.8 mm",
                "PrusaSlicer stability: Floating object part",
            ],
            "stability_warnings": ["Floating object part"],
        },
    )

    defects = _attempt_defects(record)

    assert defects == [
        "minimum measured wall 0.42 mm is below 0.8 mm",
        "PrusaSlicer stability: Floating object part",
    ]


HOLLOW_TRAY = """```python
import cadquery as cq


result = (
    cq.Workplane("XY")
    .box(120, 80, 40)
    .faces(">Z")
    .workplane()
    .rect(110, 70)
    .cutBlind(-30)
)
```
"""


def request_case(*, object_name: str = "tray", prompt: str | None = None) -> Case:
    from partcraft.requests import RequestSpec

    request = RequestSpec(
        object=object_name,
        action="holds",
        target="a 30 mm copper pipe",
        specificity="full",
        mechanism="none",
        constraints=(),
        flavour=False,
        size_class="handheld",
        dimensions=(120, 80, 40),
    )
    return Case(
        case_id=f"req-{object_name}-001",
        split="train",
        tier=2,
        family="open_ended",
        assertable=False,
        spec=None,
        prompt=prompt or "I need a tray that holds a 30 mm copper pipe, about 120 x 80 x 40 mm.",
        request=request,
    )


def test_a_wrong_size_earns_a_claim_repair(tmp_path):
    """The 40 mm part answering 'about 22 mm across' burned its attempts on printing instead."""
    teacher = _SessionTeacher([plate_program(), plate_program(length=120.0, width=80.0)])

    case = request_case(object_name="bracket", prompt="About 120 mm across.")

    result = curate_case(case, teacher, results_dir=tmp_path, max_attempts=2)

    assert teacher.calls == 2
    assert result.attempts[0].prompt_checks[0].status == "fail"
    assert result.attempts[1].feedback["kind"] == "claim_mismatch"
    assert "the request says 120 mm across" in format_feedback(result.attempts[1].feedback)
    assert result.status == "success"


def test_a_solid_answering_a_tray_earns_a_shape_repair(tmp_path):
    """A tray with no opening is the wrong kind of object, and no stated dimension catches it."""
    teacher = _SessionTeacher([plate_program(), HOLLOW_TRAY])
    case = request_case(prompt="I need a tray that holds a 30 mm copper pipe.")

    result = curate_case(case, teacher, results_dir=tmp_path, max_attempts=2)

    assert teacher.calls == 2
    assert result.attempts[0].archetype_checks[0]["status"] == "fail"
    assert result.attempts[1].feedback["kind"] == "shape_mismatch"
    assert "has_cavity" in format_feedback(result.attempts[1].feedback)
    assert result.status == "success"


def revision_case(
    followup: str = "Same as before, but 15 mm taller.",
    prompt: str = "Make a 40 mm by 25 mm plate that is 4 mm thick.",
) -> Case:
    from partcraft.requests import RequestSpec

    request = RequestSpec(
        object="bracket",
        action="holds",
        target="a 30 mm copper pipe",
        specificity="full",
        mechanism="none",
        constraints=(),
        flavour=False,
        dimensions=(40, 25, 4),
        revision=True,
        change="taller",
        change_mm=15,
    )
    return Case(
        case_id="req-revision-001",
        split="train",
        tier=1,
        family="open_ended",
        assertable=False,
        spec=None,
        prompt=prompt,
        followup=followup,
        request=request,
    )


def test_a_revision_asks_twice_and_the_second_call_sees_the_first_program(tmp_path):
    """The follow-up only means anything against the answer it refers to."""
    teacher = _SessionTeacher([plate_program(), plate_program(thickness=19.0)])

    result = curate_case(revision_case(), teacher, results_dir=tmp_path, max_attempts=2)

    assert teacher.calls == 2
    second = teacher.requests[1]
    assert second["prompt"] == "Same as before, but 15 mm taller."
    assert second["history"][0] == ("user", "Make a 40 mm by 25 mm plate that is 4 mm thick.")
    assert second["history"][1][0] == "assistant"
    assert "box(40.0, 25.0, 4.0" in second["history"][1][1]
    assert [record.turn for record in result.attempts] == [1, 2]
    assert result.status == "success"


def test_a_revision_the_teacher_ignored_earns_a_repair_naming_the_change(tmp_path):
    teacher = _SessionTeacher([plate_program(), plate_program(), plate_program(thickness=19.0)])

    result = curate_case(revision_case(), teacher, results_dir=tmp_path, max_attempts=2)

    assert result.attempts[2].feedback["kind"] == "claim_mismatch"
    assert "15 mm taller" in format_feedback(result.attempts[2].feedback)
    assert result.status == "success"


def test_a_first_turn_that_fails_never_asks_for_the_change(tmp_path):
    """Asking what to change about a part that was never built is a wasted call."""
    teacher = _SessionTeacher(
        [plate_program(length=120.0, thickness=40.0), plate_program(length=120.0, thickness=40.0)]
    )
    case = revision_case(prompt="Make a plate 40 x 25 x 4 mm.")

    result = curate_case(case, teacher, results_dir=tmp_path, max_attempts=2)

    assert teacher.calls == 2
    assert [record.turn for record in result.attempts] == [1, 1]
    assert result.status == "failed"


def rough_revision_case() -> Case:
    from partcraft.requests import RequestSpec

    request = RequestSpec(
        object="bracket",
        action="holds",
        target="a 169 mm parts bin",
        specificity="partial",
        mechanism="none",
        constraints=(),
        flavour=False,
        rough_size=158,
        revision=True,
        change="shorter",
        change_mm=25,
    )
    return Case(
        case_id="req-rough-revision-001",
        split="train",
        tier=2,
        family="open_ended",
        assertable=False,
        spec=None,
        prompt="I need a rack that divides a 169 mm parts bin. About 158 mm across.",
        followup="Same as before, but 133 mm across.",
        request=request,
    )


def test_a_rough_size_revision_is_judged_against_the_size_it_now_states(tmp_path):
    """The follow-up states the size outright, so an unchanged part must fail the claim."""
    teacher = _SessionTeacher(
        [plate_program(length=158.0), plate_program(length=158.0), plate_program(length=133.0)]
    )

    result = curate_case(rough_revision_case(), teacher, results_dir=tmp_path, max_attempts=2)

    turn_two = [record for record in result.attempts if record.turn == 2]
    assert [check.status for check in turn_two[0].prompt_checks] == ["fail"]
    assert "133.0 mm" in turn_two[0].prompt_checks[0].detail
    assert turn_two[1].feedback["kind"] == "claim_mismatch"
    assert result.status == "success"


def test_a_living_hinge_request_carries_its_own_wall_floor():
    """The floor is a property of the request, so it comes from the request's words."""
    from partcraft.curation import LIVING_HINGE_FLOOR_MM, _wall_floor_for

    hinge = dataclasses.replace(
        make_case(), prompt="Make a lid with a living hinge that survives 10,000 cycles."
    )
    plain = dataclasses.replace(make_case(), prompt="Make a 40 mm by 25 mm plate.")

    assert _wall_floor_for(hinge) == LIVING_HINGE_FLOOR_MM
    assert _wall_floor_for(plain) is None


def test_a_reloaded_attempt_keeps_its_prompt_checks_usable():
    """A resumed case reads its own attempts back from JSON.

    Prompt checks survive that round trip as JSON objects, so anything that reloads a case must
    rebuild them into the same type the live path produces. When it does not, the next attempt dies
    with `'dict' object has no attribute 'status'` -- on the cases that got furthest, which is the
    worst possible subset to lose.
    """
    from partcraft.curation import AttemptRecord

    record = AttemptRecord(
        attempt=1,
        turn=1,
        run_id="harness-attempt-1",
        prompt="make a 40 mm plate",
        feedback=None,
        response="```python\nresult = None\n```",
        program="result = None",
        execution=ExecutionResult(
            ok=True,
            error=None,
            measurement=None,
            elapsed_s=0.1,
            dfam=None,
            stderr="",
            stl_path=None,
        ),
        spec_check=None,
        print_verdict=None,
        usage={},
        latency_s=0.0,
        finish_reason="stop",
        error=None,
        created_at="2026-12-05T00:00:00Z",
        metadata={},
        prompt_checks=(
            ExpectationResult(
                expectation=Expectation(
                    kind="longest_dimension", values_mm=(40.0,), source="40 mm"
                ),
                status="pass",
                detail="ok",
            ),
        ),
        archetype_checks=(),
        refusal=None,
    )

    reloaded = AttemptRecord.from_dict(record.to_dict())

    assert [check.status for check in reloaded.prompt_checks] == ["pass"]
    assert reloaded.to_dict()["prompt_checks"] == record.to_dict()["prompt_checks"]
