"""Tests for deterministic dataset manifests, buckets, and split guards."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from difflib import SequenceMatcher
from pathlib import Path
from types import SimpleNamespace

import pytest

from partcraft import dataset
from partcraft.dataset import (
    BUCKETS,
    ManifestRecord,
    assert_no_split_leakage,
    build_manifest,
    classify_attempts,
    deduplicate,
)
from partcraft.evaluation import Case, normalize_prompt, numeric_signature

PROMPT = "Make a 60 mm by 40 mm plate that is 5 mm thick."
PROGRAM = "import cadquery as cq\nresult = cq.Workplane('XY').box(60, 40, 5)\n"
REPAIRED_PROGRAM = (
    "import cadquery as cq\n"
    "result = cq.Workplane('XY').box(60, 40, 5, centered=(True, True, False))\n"
)
SPEC_HASH = "spec-hash-001"
MEASUREMENT = {
    "units": "mm",
    "solid_count": 1,
    "valid": True,
    "watertight": True,
    "volume_mm3": 12000.0,
    "bbox_mm": {
        "x": 60.0,
        "y": 40.0,
        "z": 5.0,
        "min": [-30.0, -20.0, 0.0],
        "max": [30.0, 20.0, 5.0],
    },
    "hole_count": 0,
    "holes": [],
}


def attempt_record(
    number: int,
    *,
    execution_ok: bool = True,
    spec_status: str | None = "pass",
    print_ready: bool | None = True,
    program: str | None = PROGRAM,
    error: dict | None = None,
    failure_code: str = "syntax_error",
    feedback: dict | None = None,
    prompt: str = PROMPT,
    spec_hash: str | None = SPEC_HASH,
    extra: dict | None = None,
) -> dict:
    """Build one ``attempts.jsonl`` row with only the fields the manifest reads."""
    execution: dict = {
        "ok": execution_ok,
        "measurement": MEASUREMENT if execution_ok else None,
    }
    if not execution_ok:
        execution["error"] = {"code": failure_code, "message": "boom"}
    return {
        "attempt": number,
        "run_id": f"harness-attempt-{number}",
        "prompt": prompt,
        "feedback": feedback,
        "response": "",
        "program": program,
        "execution": execution,
        "spec_check": (
            None
            if spec_status is None
            else {
                "status": spec_status,
                "passed": spec_status == "pass",
                "checks": [],
                "unasserted": [],
            }
        ),
        "print_verdict": None if print_ready is None else {"print_ready": print_ready},
        "usage": {},
        "latency_s": 0.0,
        "finish_reason": "stop",
        "error": error,
        "created_at": "2026-01-01T00:00:00+00:00",
        "metadata": {
            "attempt": number,
            "prompt_hash": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
            "spec_hash": spec_hash,
            "model": "test-model",
            "endpoint": "http://test.invalid/v1",
            "temperature": 0.2,
            "seed": 7,
            "max_tokens": 128,
            "reasoning_effort": "low",
            "print_constraints": False,
        },
        **(extra or {}),
    }


def write_case(
    runs_dir: Path,
    case_id: str,
    attempts: list[dict],
    *,
    complete: bool = True,
    split: str = "dev",
    tier: int = 1,
) -> Path:
    """Write the curated artifacts ``build_manifest`` consumes for one case."""
    case_dir = runs_dir / case_id
    case_dir.mkdir(parents=True, exist_ok=True)
    lines = "".join(json.dumps(record, sort_keys=True) + "\n" for record in attempts)
    (case_dir / "attempts.jsonl").write_text(lines, encoding="utf-8")
    index = {
        "status": "success" if complete else "transport_error",
        "complete": complete,
        "stop_reason": "success" if complete else "teacher_error",
        "transport_error": None if complete else "connection lost",
        "provenance": {"case_id": case_id, "split": split, "tier": tier},
    }
    (case_dir / "curation.json").write_text(json.dumps(index), encoding="utf-8")
    return case_dir


def manifest_record(
    case_id: str = "dev-plate-001",
    *,
    prompt: str = PROMPT,
    family: str = "plate",
    bucket: str = "printable_gold",
    spec_hash: str | None = SPEC_HASH,
    program: str = PROGRAM,
    prompt_hash: str | None = None,
    program_hash: str | None = None,
) -> ManifestRecord:
    """Build a manifest record directly for ordering and leakage tests."""
    return ManifestRecord(
        case_id=case_id,
        split="dev",
        family=family,
        tier=1,
        bucket=bucket,
        bucket_reasons=("constructed for a test",),
        prompt=prompt,
        program=program,
        failed_program=None,
        feedback=None,
        spec_hash=spec_hash,
        prompt_hash=prompt_hash or hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        program_hash=program_hash or hashlib.sha256(program.encode("utf-8")).hexdigest(),
        measurement=MEASUREMENT,
        print_verdict={"print_ready": True},
        provenance={"model": "test-model"},
    )


def test_buckets_are_listed_in_precedence_order():
    assert BUCKETS == (
        "failed",
        "valid_but_wrong",
        "refused_correctly",
        "ignored_impossible",
        "teacher_repaired",
        "runtime_repair_pair",
        "prompt_verified",
        "printable_gold",
        "gold",
        "spec_correct_unprintable",
        "execution_only",
    )


def test_printable_gold_requires_execution_and_spec_pass():
    classification = classify_attempts([attempt_record(1)])

    assert classification.bucket == "printable_gold"
    assert classification.reasons


def test_valid_but_wrong_is_not_gold():
    classification = classify_attempts([attempt_record(1, spec_status="fail", print_ready=None)])

    assert classification.bucket == "valid_but_wrong"
    assert classification.bucket != "gold"


def test_valid_but_wrong_is_separable_from_training_records(tmp_path):
    runs = tmp_path / "runs"
    write_case(runs, "dev-plate-001", [attempt_record(1, spec_status="fail", print_ready=None)])

    records = build_manifest(runs, tmp_path / "manifest.jsonl")

    assert [record.bucket for record in records] == ["valid_but_wrong"]
    assert [record for record in records if record.bucket == "printable_gold"] == []


def test_prompt_verified_does_not_outrank_the_print_checks():
    """Verified geometry that did not slice is unprintable, not verified."""
    unprintable = attempt_record(1, spec_status=None, print_ready=False)
    unprintable["prompt_checks"] = [{"status": "pass"}]

    sliced = attempt_record(1, spec_status=None, print_ready=None)
    sliced["prompt_checks"] = [{"status": "pass"}]
    sliced["error"] = {"code": "slice_error", "message": "slicer died"}

    assert classify_attempts([unprintable]).bucket == "spec_correct_unprintable"
    assert classify_attempts([sliced]).bucket == "spec_correct_unprintable"


def test_a_repair_does_not_lose_the_gold_label():
    """repair_used is provenance; the bucket reports the quality of the final part."""
    broken = attempt_record(
        1, execution_ok=False, spec_status=None, print_ready=None, failure_code="syntax_error"
    )
    fixed = attempt_record(2, feedback={"kind": "execution_error", "code": "syntax_error"})

    classification = classify_attempts([broken, fixed])

    assert classification.bucket == "printable_gold"
    assert classification.repair_used is True
    assert classification.repair_kind == "runtime_repair_pair"


def test_an_open_ended_attempt_matching_its_prompt_is_prompt_verified_not_unverified():
    """Spec-less cases have no hand-authored numbers, but the prompt states some."""
    attempt = attempt_record(1, spec_status=None, print_ready=True)
    attempt["prompt_checks"] = [
        {"source": "60 x 40 x 12 mm", "status": "pass", "detail": "within tolerance"}
    ]

    classification = classify_attempts([attempt])

    assert classification.bucket == "prompt_verified"


def test_an_open_ended_attempt_that_misses_a_stated_dimension_is_valid_but_wrong():
    attempt = attempt_record(1, spec_status=None, print_ready=True)
    attempt["prompt_checks"] = [
        {
            "source": "60 x 40 x 12 mm",
            "status": "fail",
            "detail": "measured length 120 mm, stated 60 mm",
        }
    ]

    classification = classify_attempts([attempt])

    assert classification.bucket == "valid_but_wrong"


def test_an_open_ended_attempt_with_no_assertion_at_all_stays_unverified():
    classification = classify_attempts([attempt_record(1, spec_status=None, print_ready=True)])

    assert classification.bucket == "execution_only"


def test_slice_error_with_spec_pass_is_spec_correct_unprintable():
    attempt = attempt_record(
        1,
        print_ready=None,
        error={"code": "slice_error", "message": "slicer failed"},
    )

    classification = classify_attempts([attempt])

    assert classification.bucket == "spec_correct_unprintable"
    assert any("slice" in reason for reason in classification.reasons)


def test_print_failure_is_spec_correct_unprintable():
    classification = classify_attempts([attempt_record(1, print_ready=False)])

    assert classification.bucket == "spec_correct_unprintable"


def test_repair_pair_requires_failed_then_corrected_attempt():
    failed = attempt_record(
        1,
        execution_ok=False,
        spec_status=None,
        print_ready=None,
        failure_code="syntax_error",
    )
    repaired = attempt_record(
        2,
        feedback={"kind": "execution_error", "code": "syntax_error"},
        program=REPAIRED_PROGRAM,
    )
    still_failed = attempt_record(
        2,
        execution_ok=False,
        spec_status=None,
        print_ready=None,
        failure_code="kernel_exception",
    )

    classification = classify_attempts([failed, repaired])

    # The repair is provenance; the quality label belongs to the final part.
    assert classification.bucket == "printable_gold"
    assert classification.repair_used is True
    assert classification.repair_kind == "runtime_repair_pair"
    assert classification.failed_index == 0
    assert classify_attempts([repaired]).bucket == "printable_gold"
    assert classify_attempts([repaired]).repair_used is False
    assert classify_attempts([failed, still_failed]).bucket == "failed"


def test_teacher_repaired_is_distinguished_from_runtime_repair_pair():
    spec_failed = attempt_record(1, spec_status="fail", print_ready=None)
    runtime_failed = attempt_record(
        1,
        execution_ok=False,
        spec_status=None,
        print_ready=None,
        failure_code="api_hallucination",
    )
    repaired = attempt_record(
        2,
        feedback={"kind": "spec_mismatch"},
        program=REPAIRED_PROGRAM,
    )

    teacher = classify_attempts([spec_failed, repaired])
    runtime = classify_attempts([runtime_failed, repaired])

    # Both are printable gold parts that needed a repair; the kind of repair is the difference.
    assert teacher.bucket == "printable_gold"
    assert runtime.bucket == "printable_gold"
    assert teacher.repair_kind == "teacher_repaired"
    assert runtime.repair_kind == "runtime_repair_pair"

    mixed_runtime = attempt_record(
        1,
        execution_ok=False,
        spec_status=None,
        print_ready=None,
        failure_code="timeout",
    )
    mixed_spec = attempt_record(2, spec_status="fail", print_ready=None)
    mixed_success = attempt_record(
        3, feedback={"kind": "spec_mismatch"}, program=REPAIRED_PROGRAM
    )
    mixed = classify_attempts([mixed_runtime, mixed_spec, mixed_success])
    assert mixed.bucket == "printable_gold"
    assert mixed.repair_kind == "teacher_repaired"


def test_print_failure_repaired_by_a_later_print_pass_is_teacher_repaired():
    print_failed = attempt_record(1, print_ready=False)
    print_repaired = attempt_record(
        2,
        print_ready=True,
        feedback={"kind": "print_warning"},
        program=REPAIRED_PROGRAM,
    )

    classification = classify_attempts([print_failed, print_repaired])

    assert classification.bucket == "printable_gold"
    assert classification.repair_kind == "teacher_repaired"


def test_print_failing_final_attempt_is_not_a_teacher_repair():
    spec_failed = attempt_record(1, spec_status="fail", print_ready=None)
    final_print_failed = attempt_record(
        2,
        print_ready=False,
        feedback={"kind": "spec_mismatch"},
        program=REPAIRED_PROGRAM,
    )

    classification = classify_attempts([spec_failed, final_print_failed])

    assert classification.bucket == "spec_correct_unprintable"
    assert classification.failed_index is None
    assert any("print_ready=false" in reason for reason in classification.reasons)


def test_contract_violation_repair_is_runtime_repair_pair():
    contract_failed = attempt_record(
        1,
        execution_ok=False,
        spec_status=None,
        print_ready=None,
        program=None,
        failure_code="contract_violation",
    )
    repaired = attempt_record(
        2,
        feedback={"kind": "execution_error", "code": "contract_violation"},
        program=REPAIRED_PROGRAM,
    )

    classification = classify_attempts([contract_failed, repaired])

    assert classification.bucket == "printable_gold"
    assert classification.repair_kind == "runtime_repair_pair"
    assert classification.failed_index == 0


def test_gold_is_spec_correct_with_no_print_verdict():
    classification = classify_attempts([attempt_record(1, print_ready=None)])

    assert classification.bucket == "gold"
    assert classification.bucket != "printable_gold"


def test_all_failed_attempts_land_in_failed():
    failed_one = attempt_record(
        1, execution_ok=False, spec_status=None, print_ready=None, failure_code="syntax_error"
    )
    failed_two = attempt_record(
        2, execution_ok=False, spec_status=None, print_ready=None, failure_code="timeout"
    )
    wrong_one = attempt_record(1, spec_status="fail", print_ready=None)
    wrong_two = attempt_record(2, spec_status="fail", print_ready=None)

    assert classify_attempts([failed_one, failed_two]).bucket == "failed"
    assert classify_attempts([wrong_one, wrong_two]).bucket == "valid_but_wrong"


def test_open_ended_complete_case_is_execution_only():
    classification = classify_attempts([attempt_record(1, spec_status=None, print_ready=True)])

    assert classification.bucket == "execution_only"
    assert classification.bucket != "printable_gold"


def test_unasserted_spec_case_is_execution_only():
    classification = classify_attempts(
        [attempt_record(1, spec_status="unasserted", print_ready=True)]
    )

    assert classification.bucket == "execution_only"


def test_build_manifest_records_repair_pair_programs(tmp_path):
    runs = tmp_path / "runs"
    failed = attempt_record(
        1,
        execution_ok=False,
        spec_status=None,
        print_ready=None,
        program="broken program",
        failure_code="api_hallucination",
    )
    repaired = attempt_record(
        2,
        feedback={"kind": "execution_error", "code": "api_hallucination"},
        program=REPAIRED_PROGRAM,
    )
    write_case(runs, "dev-block-001", [failed, repaired])

    record = build_manifest(runs, tmp_path / "manifest.jsonl")[0]

    assert record.bucket == "printable_gold"
    assert record.repair_kind == "runtime_repair_pair"
    assert record.failed_program == "broken program"
    assert record.program == REPAIRED_PROGRAM
    assert record.feedback == {"kind": "execution_error", "code": "api_hallucination"}
    assert record.program_hash == hashlib.sha256(REPAIRED_PROGRAM.encode("utf-8")).hexdigest()


def test_build_manifest_records_provenance_and_hashes(tmp_path):
    runs = tmp_path / "runs"
    write_case(runs, "dev-plate-001", [attempt_record(1)], split="dev", tier=2)

    record = build_manifest(runs, tmp_path / "manifest.jsonl")[0]

    assert record.bucket == "printable_gold"
    assert (record.split, record.tier, record.family) == ("dev", 2, "plate")
    assert record.prompt == PROMPT
    assert record.program == PROGRAM
    assert record.prompt_hash == hashlib.sha256(PROMPT.encode("utf-8")).hexdigest()
    assert record.program_hash == hashlib.sha256(PROGRAM.encode("utf-8")).hexdigest()
    assert record.spec_hash == SPEC_HASH
    assert record.measurement == MEASUREMENT
    assert record.print_verdict == {"print_ready": True}
    assert record.provenance == {
        "model": "test-model",
        "endpoint": "http://test.invalid/v1",
        "temperature": 0.2,
        "seed": 7,
        "max_tokens": 128,
        "reasoning_effort": "low",
        "print_constraints": False,
    }
    assert record.bucket_reasons
    payload = json.loads((tmp_path / "manifest.jsonl").read_text(encoding="utf-8"))
    assert payload["bucket"] == "printable_gold"
    assert payload["bucket_reasons"] == list(record.bucket_reasons)


def test_build_manifest_sorts_by_family_then_case_id(tmp_path):
    runs = tmp_path / "runs"
    write_case(runs, "dev-plate-002", [attempt_record(1, program=PROGRAM)])
    write_case(runs, "dev-block-001", [attempt_record(1, program="block program")])
    write_case(runs, "dev-plate-001", [attempt_record(1, program="plate program")])
    output_path = tmp_path / "out" / "manifest.jsonl"

    records = build_manifest(runs, output_path)

    assert [(record.family, record.case_id) for record in records] == [
        ("block", "dev-block-001"),
        ("plate", "dev-plate-001"),
        ("plate", "dev-plate-002"),
    ]
    text = output_path.read_text(encoding="utf-8")
    assert text.endswith("\n")
    lines = text.splitlines()
    assert [json.loads(line)["case_id"] for line in lines] == [
        record.case_id for record in records
    ]
    for line in lines:
        assert json.dumps(json.loads(line), sort_keys=True) == line


def test_build_manifest_is_byte_identical_across_runs(tmp_path):
    runs = tmp_path / "runs"
    write_case(runs, "dev-plate-001", [attempt_record(1, program=PROGRAM)])
    write_case(runs, "dev-block-001", [attempt_record(1, program="block program")])
    first = tmp_path / "first.jsonl"
    second = tmp_path / "second.jsonl"

    build_manifest(runs, first)
    build_manifest(runs, second)

    assert first.read_bytes() == second.read_bytes()


def test_incomplete_case_dir_is_skipped_and_reported(tmp_path, capsys):
    runs = tmp_path / "runs"
    write_case(runs, "dev-plate-001", [attempt_record(1)], complete=False)
    (runs / "dev-plate-002").mkdir(parents=True)
    write_case(runs, "dev-plate-003", [])

    records = build_manifest(runs, tmp_path / "manifest.jsonl")

    assert records == ()
    stderr = capsys.readouterr().err
    assert "dev-plate-001" in stderr and "incomplete" in stderr
    assert "dev-plate-002" in stderr and "curation.json" in stderr
    assert "dev-plate-003" in stderr and "attempt" in stderr


def test_servo_case_id_is_rejected(tmp_path):
    runs = tmp_path / "runs"
    write_case(runs, "dev-servo-001", [attempt_record(1)])

    with pytest.raises(ValueError, match="servo"):
        build_manifest(runs, tmp_path / "manifest.jsonl")


def test_case_bank_supplies_identity_when_the_case_id_is_not_conventional(tmp_path):
    runs = tmp_path / "runs"
    write_case(runs, "custom-001", [attempt_record(1)], split="dev", tier=3)
    case = Case(
        case_id="custom-001",
        split="dev",
        tier=3,
        family="open_ended",
        assertable=False,
        spec=None,
        prompt=PROMPT,
    )

    records = build_manifest(runs, tmp_path / "manifest.jsonl", cases=[case])

    assert records[0].family == "open_ended"
    assert (records[0].split, records[0].tier) == ("dev", 3)


def test_case_bank_missing_case_id_raises(tmp_path):
    runs = tmp_path / "runs"
    write_case(runs, "custom-001", [attempt_record(1)])

    with pytest.raises(ValueError, match="custom-001"):
        build_manifest(runs, tmp_path / "manifest.jsonl", cases=[])


def test_case_bank_prompt_mismatch_raises(tmp_path):
    runs = tmp_path / "runs"
    write_case(runs, "dev-plate-001", [attempt_record(1)])
    case = Case(
        case_id="dev-plate-001",
        split="dev",
        tier=1,
        family="plate",
        assertable=False,
        spec=None,
        prompt="A different prompt.",
    )

    with pytest.raises(ValueError, match="dev-plate-001.*prompt"):
        build_manifest(runs, tmp_path / "manifest.jsonl", cases=[case])


def test_unknown_case_id_prefix_raises_without_a_case_bank(tmp_path):
    runs = tmp_path / "runs"
    write_case(runs, "custom-001", [attempt_record(1)])

    with pytest.raises(ValueError, match="custom-001"):
        build_manifest(runs, tmp_path / "manifest.jsonl")


def test_family_fallback_resolves_the_authored_case_ids(tmp_path):
    runs = tmp_path / "runs"
    write_case(runs, "dev-lbracket-001", [attempt_record(1, program="l bracket program")])
    write_case(runs, "dev-open-001", [attempt_record(1, spec_status=None, program="open program")])
    write_case(runs, "dev-ubracket-001", [attempt_record(1, program="u bracket program")])

    records = build_manifest(runs, tmp_path / "manifest.jsonl")

    assert [(record.case_id, record.family) for record in records] == [
        ("dev-lbracket-001", "l_bracket"),
        ("dev-open-001", "open_ended"),
        ("dev-ubracket-001", "u_bracket"),
    ]


def test_missing_runs_dir_raises_value_error(tmp_path):
    with pytest.raises(ValueError, match="no curated case directories"):
        build_manifest(tmp_path / "absent", tmp_path / "manifest.jsonl")


def test_servo_prompt_is_skipped_instead_of_aborting_the_build(tmp_path, capsys):
    runs = tmp_path / "runs"
    write_case(runs, "dev-plate-001", [attempt_record(1, prompt="Make a servo mount plate.")])

    records = build_manifest(runs, tmp_path / "manifest.jsonl")

    assert records == ()
    stderr = capsys.readouterr().err
    assert "dev-plate-001" in stderr and "servo" in stderr


def test_exact_duplicate_eval_prompt_blocks_train_split():
    train = [
        manifest_record(
            case_id="dev-plate-001", prompt="Create a plate 80 mm long and 50 mm wide."
        )
    ]
    held = [
        manifest_record(
            case_id="eval-plate-001", prompt="Create a plate 80 mm long and 50 mm wide."
        )
    ]

    with pytest.raises(ValueError, match="leakage") as excinfo:
        assert_no_split_leakage(train, held)

    message = str(excinfo.value)
    assert "dev-plate-001" in message and "eval-plate-001" in message
    assert "identical normalized prompt" in message


def test_near_duplicate_eval_prompt_blocks_train_split():
    train = [
        manifest_record(
            case_id="dev-plate-001", prompt="Create a plate 80 mm long and 50 mm wide."
        )
    ]
    held = [
        manifest_record(
            case_id="eval-plate-001", prompt="Create a plate 80 mm long and 55 mm wide."
        )
    ]
    ratio = SequenceMatcher(
        None,
        normalize_prompt(train[0].prompt),
        normalize_prompt(held[0].prompt),
    ).ratio()
    assert ratio >= 0.92
    assert numeric_signature(train[0].family, train[0].prompt) != numeric_signature(
        held[0].family, held[0].prompt
    )

    with pytest.raises(ValueError, match="leakage") as excinfo:
        assert_no_split_leakage(train, held)

    assert "similarity" in str(excinfo.value)


def test_identical_numeric_signature_blocks_split_even_with_different_wording():
    train = [manifest_record(case_id="dev-plate-001", prompt=PROMPT)]
    held = [
        manifest_record(
            case_id="eval-plate-001",
            prompt="A 60 x 40 x 5 mm flat rectangular slab, no holes.",
        )
    ]
    assert numeric_signature(train[0].family, train[0].prompt) == numeric_signature(
        held[0].family, held[0].prompt
    )
    assert SequenceMatcher(
        None,
        normalize_prompt(train[0].prompt),
        normalize_prompt(held[0].prompt),
    ).ratio() < 0.92

    with pytest.raises(ValueError, match="leakage") as excinfo:
        assert_no_split_leakage(train, held)

    assert "numeric signature" in str(excinfo.value)


def test_similarity_below_threshold_passes():
    train = [
        manifest_record(
            case_id="dev-plate-001",
            prompt=(
                "Build a mounting plate 80 mm by 50 mm and 4 mm thick. "
                "Add 4 holes of 5 mm diameter."
            ),
        )
    ]
    held = [
        manifest_record(
            case_id="eval-plate-001",
            prompt=(
                "Build a mounting plate 85 mm by 55 mm, 6 mm thick. "
                "Add 2 holes of 6 mm diameter."
            ),
        )
    ]
    ratio = SequenceMatcher(
        None,
        normalize_prompt(train[0].prompt),
        normalize_prompt(held[0].prompt),
    ).ratio()
    assert ratio < 0.92
    assert numeric_signature(train[0].family, train[0].prompt) != numeric_signature(
        held[0].family, held[0].prompt
    )

    assert_no_split_leakage(train, held)


def test_similarity_boundary_at_threshold_fails(monkeypatch):
    train = [manifest_record(case_id="dev-plate-001", prompt="Make a 10 mm plate.")]
    held = [manifest_record(case_id="eval-block-001", prompt="Make a 20 mm block.", family="block")]

    monkeypatch.setattr(
        dataset, "SequenceMatcher", lambda *args: SimpleNamespace(ratio=lambda: 0.9199)
    )
    assert_no_split_leakage(train, held)

    monkeypatch.setattr(
        dataset, "SequenceMatcher", lambda *args: SimpleNamespace(ratio=lambda: 0.92)
    )
    with pytest.raises(ValueError, match="leakage"):
        assert_no_split_leakage(train, held)


def test_deduplicate_keeps_first_of_identical_records():
    first = manifest_record(case_id="dev-plate-002", bucket="printable_gold")
    duplicate = manifest_record(case_id="dev-plate-003", bucket="gold")
    other = manifest_record(
        case_id="dev-plate-004",
        prompt="Make a 70 mm by 45 mm plate that is 6 mm thick.",
        program=REPAIRED_PROGRAM,
    )

    kept = deduplicate([first, duplicate, other])

    assert [record.case_id for record in kept] == ["dev-plate-002", "dev-plate-004"]
    assert kept[0].bucket == "printable_gold"


def test_deduplicate_preserves_order():
    first = manifest_record(case_id="dev-plate-003")
    second = manifest_record(case_id="dev-plate-001", program=REPAIRED_PROGRAM)
    duplicate = manifest_record(case_id="dev-plate-009")

    kept = deduplicate([first, second, duplicate])

    assert [record.case_id for record in kept] == ["dev-plate-003", "dev-plate-001"]


def test_dataset_is_not_imported_by_runtime_modules():
    package = Path(__file__).resolve().parents[1] / "partcraft"
    forbidden = (
        "from partcraft import dataset",
        "from partcraft.dataset",
        "import partcraft.dataset",
        'import_module("partcraft.dataset")',
        "import_module('partcraft.dataset')",
    )
    # dataset.py is the manifest side and sft.py is the transcript side; both are training-data
    # modules, and neither may reach the runtime path the executor and pipeline live on.
    training = {"dataset.py", "sft.py"}
    offenders = []
    for path in package.rglob("*.py"):
        if path.name in training:
            continue
        text = path.read_text(encoding="utf-8")
        if any(pattern in text for pattern in forbidden):
            offenders.append(str(path.relative_to(package.parent)))
    assert offenders == []


def test_runtime_entrypoint_imports_no_dataset_module():
    repository = Path(__file__).resolve().parents[1]
    script = (
        "import sys\n"
        "import partcraft.pipeline\n"
        "import partcraft.web.app\n"
        "assert 'partcraft.dataset' not in sys.modules, "
        "'the runtime path imported partcraft.dataset'\n"
    )
    completed = subprocess.run(
        [sys.executable, "-c", script],
        cwd=repository,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr


FOLLOWUP = "Same as before, but 20 mm taller."
TALLER_PROGRAM = "import cadquery as cq\nresult = cq.Workplane('XY').box(60, 40, 25)\n"


def test_a_two_turn_case_keeps_its_history_and_its_follow_up(tmp_path):
    """Pairing a turn-one prompt with a turn-two program teaches a change nobody asked for."""
    runs = tmp_path / "runs"
    write_case(
        runs,
        "req-two-turn-001",
        [
            attempt_record(1, program=PROGRAM, prompt=PROMPT),
            dict(attempt_record(2, program=TALLER_PROGRAM, prompt=FOLLOWUP), turn=2),
        ],
        split="train",
    )

    records = build_manifest(runs, tmp_path / "manifest.jsonl")

    assert len(records) == 1
    record = records[0]
    assert record.prompt == PROMPT
    assert record.followup == FOLLOWUP
    assert record.turn == 2
    assert record.program == TALLER_PROGRAM
    assert record.history_program == PROGRAM


def test_a_two_turn_case_needs_a_first_turn_that_worked(tmp_path):
    """Without an accepted first program there is nothing for the follow-up to change."""
    runs = tmp_path / "runs"
    write_case(
        runs,
        "req-two-turn-002",
        [
            attempt_record(1, program=None, execution_ok=False, failure_code="syntax_error"),
            dict(attempt_record(2, program=TALLER_PROGRAM), turn=2),
        ],
        split="train",
    )

    records = build_manifest(runs, tmp_path / "manifest.jsonl")

    assert records == ()


def test_a_correct_decline_is_training_data_not_a_failure(tmp_path):
    """The refusal is the answer the runtime has to imitate when a request cannot be met."""
    runs = tmp_path / "runs"
    write_case(
        runs,
        "req-refused-001",
        [
            attempt_record(
                1,
                program=None,
                execution_ok=False,
                failure_code="contract_violation",
                extra={"refusal": {"expected": True, "observed": True, "kind": "contradictory"}},
            )
        ],
        split="train",
    )

    records = build_manifest(runs, tmp_path / "manifest.jsonl")

    assert records[0].bucket == "refused_correctly"
    assert records[0].refusal["observed"] is True
    assert "declined" in records[0].bucket_reasons[0]


def test_building_the_impossible_anyway_is_recorded_as_its_own_bucket(tmp_path):
    runs = tmp_path / "runs"
    write_case(
        runs,
        "req-ignored-001",
        [
            attempt_record(
                1,
                extra={"refusal": {"expected": True, "observed": False, "kind": "contradictory"}},
            )
        ],
        split="train",
    )

    records = build_manifest(runs, tmp_path / "manifest.jsonl")

    assert records[0].bucket == "ignored_impossible"


def test_a_solid_answering_a_tray_is_valid_but_wrong(tmp_path):
    """The archetype check is a correctness claim, so an unmet one cannot be gold."""
    runs = tmp_path / "runs"
    write_case(
        runs,
        "req-shape-001",
        [
            attempt_record(
                1,
                extra={
                    "archetype_checks": [
                        {"metric": "has_cavity", "status": "fail", "detail": "False eq True"}
                    ]
                },
            )
        ],
        split="train",
    )

    records = build_manifest(runs, tmp_path / "manifest.jsonl")

    assert records[0].bucket == "valid_but_wrong"


def test_a_turn_two_recording_the_first_prompt_is_refused(tmp_path):
    """Old evidence recorded the case prompt on every turn; the transcript would repeat it."""
    runs = tmp_path / "runs"
    write_case(
        runs,
        "req-two-turn-003",
        [
            attempt_record(1, program=PROGRAM, prompt=PROMPT),
            dict(attempt_record(2, program=TALLER_PROGRAM, prompt=PROMPT), turn=2),
        ],
        split="train",
    )

    records = build_manifest(runs, tmp_path / "manifest.jsonl")

    assert records == ()


def test_a_rejudged_verdict_overrides_the_verdict_recorded_at_curation(tmp_path):
    """A run judged against a profile the slicer never loaded keeps its old verdict on disk.

    The correction travels alongside the run rather than being written into it, so the manifest has
    to apply it explicitly, and has to leave every other field of the attempt untouched.
    """
    from partcraft.dataset import load_rejudged

    path = tmp_path / "rejudge.jsonl"
    path.write_text(
        '{"case_id": "req-1", "attempt": 2, "old_ready": false, "new_ready": true,'
        ' "new_warnings": []}\n'
        '{"case_id": "req-2", "attempt": 1, "old_ready": null, "new_ready": null,'
        ' "error": "invalid_solid"}\n'
    )

    corrected = load_rejudged(path)

    assert corrected[("req-1", 2)] == {"print_ready": True, "hard_warnings": []}
    assert ("req-2", 1) not in corrected
