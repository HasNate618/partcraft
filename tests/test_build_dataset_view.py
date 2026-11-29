"""Smoke tests for the self-contained dataset viewer generator."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "build_dataset_view.py"


def load_viewer() -> ModuleType:
    spec = importlib.util.spec_from_file_location("build_dataset_view", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


viewer = load_viewer()


def attempt_record(
    attempt: int,
    *,
    print_ready: bool | None = True,
    executed_ok: bool = True,
    warnings: list[str] | None = None,
    feedback: object = None,
    prompt_checks: list[dict] | None = None,
) -> dict:
    record: dict = {
        "attempt": attempt,
        "run_id": f"harness-attempt-{attempt}",
        "prompt": f"prompt text for attempt {attempt}",
        "program": f"program text for attempt {attempt}",
        "execution": {
            "ok": executed_ok,
            "error": None,
            "measurement": {
                "bbox_mm": {"x": 20.0, "y": 10.0, "z": 5.0},
                "hole_count": 2,
            },
        },
        "print_verdict": None,
        "latency_s": 12.5,
        "usage": {"completion_tokens": 1234},
        "finish_reason": "stop",
        "feedback": feedback,
    }
    if executed_ok:
        record["execution"]["dfam"] = {
            "bbox_mm": [20.0, 10.0, 5.0],
            "min_wall_mm": 0.6,
            "hard_warnings": [],
        }
        if prompt_checks is not None:
            record["prompt_checks"] = prompt_checks
        record["print_verdict"] = {
            "print_ready": print_ready,
            "hard_warnings": warnings or [],
            "dfam": record["execution"]["dfam"],
        }
    else:
        record["execution"]["error"] = {
            "code": "invalid_solid",
            "stage": "measure",
            "message": "expected exactly one solid",
        }
    return record


def write_case(
    root: Path,
    experiment: str,
    case_id: str,
    records: list[dict],
    *,
    render: bool = True,
    curation: bool = True,
) -> Path:
    case_dir = root / experiment / "runs" / case_id
    case_dir.mkdir(parents=True)
    lines = "\n".join(json.dumps(record) for record in records)
    (case_dir / "attempts.jsonl").write_text(lines + "\n", encoding="utf-8")
    for record in records:
        run_id = record.get("run_id", f"harness-attempt-{record['attempt']}")
        run_dir = case_dir / "runs" / run_id
        run_dir.mkdir(parents=True)
        if render:
            (run_dir / "part.svg").write_text(
                '<?xml version="1.0" encoding="utf-8"?>\n'
                '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="10">'
                '<rect width="20" height="10" fill="white" /></svg>',
                encoding="utf-8",
            )
    if curation:
        (case_dir / "curation.json").write_text(
            json.dumps(
                {
                    "status": "success",
                    "provenance": {"model": "test-model", "teacher": "TeacherClient"},
                }
            ),
            encoding="utf-8",
        )
    return case_dir


def test_builds_one_row_per_attempt_with_inline_render(tmp_path: Path) -> None:
    root = tmp_path / "teacher-pilot"
    warning = "minimum measured wall 0.60 mm is below 0.8 mm"
    feedback = {"kind": "print_warning", "hard_warnings": [warning]}
    write_case(
        root,
        "dev-hard-repair",
        "hard-001",
        [
            attempt_record(1, print_ready=False, warnings=[warning], feedback=feedback),
            attempt_record(2, print_ready=True),
        ],
    )

    rows, notices = viewer.collect_rows(root)

    assert len(rows) == 2
    assert notices == []
    assert rows[0].experiment == "dev-hard-repair"
    assert rows[0].case_id == "hard-001"
    assert rows[0].attempt == 1
    assert rows[0].print_ready is False
    assert rows[0].min_wall_mm == 0.6
    assert rows[0].bbox_mm == (20.0, 10.0, 5.0)
    assert rows[0].hole_count == 2
    assert rows[0].completion_tokens == 1234
    assert rows[0].warnings == (warning,)

    document = viewer.build_dataset_view(root)

    assert document.count('class="attempt-row"') == 2
    assert 'data-experiment="dev-hard-repair"' in document
    assert 'data-failed="true"' in document
    assert 'data-failed="false"' in document
    assert "hard-001" in document
    assert "<svg" in document
    assert "20\u00d710\u00d75" in document
    assert warning in document
    assert "prompt text for attempt 1" in document
    assert "program text for attempt 1" in document
    assert "print_warning" in document
    assert 'id="filter"' in document
    assert 'id="print-ready-only"' in document
    assert 'id="failures-only"' in document
    assert 'id="experiment-toggles"' in document
    assert "<script src=" not in document
    assert "<link" not in document


def test_a_printable_part_of_the_wrong_size_shows_up_in_its_own_column(tmp_path: Path) -> None:
    """The viewer must show dimension drift next to print readiness, not buried in detail."""
    root = tmp_path / "teacher-pilot"
    write_case(
        root,
        "dev-hard-guidance-hi",
        "hard-001",
        [
            attempt_record(
                1,
                print_ready=True,
                prompt_checks=[
                    {
                        "kind": "bbox_triple",
                        "values_mm": [90.0, 60.0, 25.0],
                        "source": "90 x 60 x 25 mm",
                        "status": "fail",
                        "detail": "197.2 mm against 90.0 mm (+119.1%)",
                    }
                ],
            )
        ],
    )

    rows, _ = viewer.collect_rows(root)
    empty_root = tmp_path / "empty"
    empty_root.mkdir()
    plain_rows, _ = viewer.collect_rows(empty_root)

    assert rows[0].dimension_status == "fail"
    assert "197.2 mm against 90.0 mm" in (rows[0].dimension_detail or "")
    assert plain_rows == []

    document = viewer.build_dataset_view(root)

    assert "<th>Dims</th>" in document
    assert 'data-dimension="fail"' in document
    assert 'id="dimension-fails-only"' in document
    assert "197.2 mm against 90.0 mm (+119.1%)" in document
    assert 'data-print-ready="true"' in document


def test_missing_and_malformed_files_become_visible_placeholders(tmp_path: Path) -> None:
    root = tmp_path / "teacher-pilot"
    case_dir = write_case(
        root,
        "dev-hard",
        "hard-002",
        [attempt_record(1, executed_ok=False)],
        render=False,
        curation=False,
    )
    with (case_dir / "attempts.jsonl").open("a", encoding="utf-8") as handle:
        handle.write('{"attempt": 2, "execution": \n')

    missing_attempts = root / "dev-hard" / "runs" / "hard-003"
    missing_attempts.mkdir(parents=True)
    (missing_attempts / "curation.json").write_text(
        json.dumps({"status": "pending", "provenance": {}}), encoding="utf-8"
    )

    malformed_curation = write_case(
        root,
        "dev-hard",
        "hard-004",
        [attempt_record(1, print_ready=True)],
    )
    (malformed_curation / "curation.json").write_text("{not json", encoding="utf-8")

    document = viewer.build_dataset_view(root)

    assert "line 2 is malformed" in document
    assert "No render found" in document
    assert "curation.json is missing" in document
    assert "curation.json could not be read" in document
    assert "attempts.jsonl is missing" in document
    assert "invalid_solid / measure" in document
    assert "No feedback packet was sent." in document

    missing_root_document = viewer.build_dataset_view(tmp_path / "absent")
    assert "Results root not found" in missing_root_document
    assert missing_root_document.count('class="attempt-row"') == 0


def test_main_writes_a_self_contained_file(tmp_path: Path) -> None:
    root = tmp_path / "teacher-pilot"
    write_case(
        root,
        "dev-hard-repair",
        "hard-001",
        [attempt_record(1, print_ready=True)],
    )
    output = tmp_path / "nested" / "dataset-view.html"

    exit_code = viewer.main(["--results-root", str(root), "--out", str(output)])

    assert exit_code == 0
    assert output.is_file()
    document = output.read_text(encoding="utf-8")
    assert document.startswith("<!doctype html>")
    assert "hard-001" in document
    assert "<svg" in document
