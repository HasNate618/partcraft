"""Tests for the thin curation CLI."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from partcraft import curation
from partcraft.teacher import TeacherResponse


def print_spec(intent: bool = False) -> dict:
    return {
        "intent": intent,
        "printer": "prusa_mk4_checked-in-profile",
        "material": "PLA",
        "bed": [250.0, 210.0, 210.0],
        "mating": None,
    }


def plate_spec() -> dict:
    return {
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


def write_cases(tmp_path: Path) -> Path:
    path = tmp_path / "cases.jsonl"
    path.write_text(
        json.dumps(
            {
                "case_id": "dev-plate-test",
                "split": "dev",
                "tier": 1,
                "family": "plate",
                "assertable": True,
                "spec": plate_spec(),
                "prompt": "Make a 40 mm by 25 mm plate that is 4 mm thick.",
            }
        )
        + "\n",
        encoding="utf-8",
    )
    return path


class ScriptedTeacher:
    def __init__(self, responses) -> None:
        self.responses = list(responses)
        self.calls = 0

    def complete(self, prompt: str, feedback: dict | None, program: str | None = None):
        index = self.calls
        self.calls += 1
        item = self.responses[index]
        if isinstance(item, BaseException):
            raise item
        return TeacherResponse(
            content=item,
            usage={},
            latency_s=0.01,
            finish_reason="stop",
            seed_sent=True,
        )


def required_args(tmp_path: Path, cases: Path) -> list[str]:
    return [
        "--cases",
        str(cases),
        "--results-dir",
        str(tmp_path / "results"),
        "--model",
        "test-model",
        "--endpoint",
        "http://test.invalid/v1",
    ]


def test_help_exits_zero_and_lists_arguments(capsys):
    with pytest.raises(SystemExit) as caught:
        curation.main(["--help"])

    assert caught.value.code == 0
    output = capsys.readouterr().out
    for flag in ("--cases", "--results-dir", "--model", "--endpoint", "--resume"):
        assert flag in output


def test_required_arguments_are_enforced():
    with pytest.raises(SystemExit) as caught:
        curation.main([])

    assert caught.value.code == 2


def test_resume_and_max_attempts_are_forwarded(tmp_path, monkeypatch):
    cases = write_cases(tmp_path)
    seen: list[dict] = []

    def fake_sweep(case_list, teacher, **kwargs):
        seen.append({"cases": [case.case_id for case in case_list], **kwargs})
        return SimpleNamespace(
            results=(), skipped=(), halted=False, halt_reason=None, errors=()
        )

    monkeypatch.setattr(curation, "curate_cases", fake_sweep)

    code = curation.main(required_args(tmp_path, cases) + ["--resume", "--max-attempts", "2"])

    assert code == 0
    assert seen == [
        {
            "cases": ["dev-plate-test"],
            "results_dir": tmp_path / "results",
            "max_attempts": 2,
            "resume": True,
            "max_workers": 1,
            "stop_after_transport_failures": 3,
        }
    ]


def test_cli_uses_deterministic_harness_run_ids_and_model_output(
    tmp_path, monkeypatch, capsys
):
    cases = write_cases(tmp_path)
    teacher = ScriptedTeacher(["prose without a fenced block"])
    monkeypatch.setattr(curation, "TeacherClient", lambda config: teacher)

    code = curation.main(required_args(tmp_path, cases) + ["--max-attempts", "1"])

    assert code == 0
    capsys.readouterr()
    receipt_path = (
        tmp_path
        / "results"
        / "runs"
        / "dev-plate-test"
        / "runs"
        / "harness-attempt-1"
        / "receipt.json"
    )
    receipt = json.loads(receipt_path.read_text())
    assert receipt["execution"]["error"]["code"] == "contract_violation"
    assert receipt["run_id"] == "harness-attempt-1"


def test_import_and_help_do_not_open_network_connections():
    repository = Path(__file__).resolve().parents[1]
    script = (
        "import socket\n"
        "def deny(*args, **kwargs):\n"
        "    raise AssertionError('network access during CLI help')\n"
        "socket.socket.connect = deny\n"
        "socket.socket.connect_ex = deny\n"
        "socket.create_connection = deny\n"
        "from partcraft.curation import main\n"
        "try:\n"
        "    main(['--help'])\n"
        "except SystemExit as exc:\n"
        "    raise SystemExit(exc.code or 0)\n"
    )
    completed = subprocess.run(
        [sys.executable, "-c", script],
        cwd=repository,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr


def test_script_entry_point_delegates_to_curation_main():
    repository = Path(__file__).resolve().parents[1]
    completed = subprocess.run(
        [sys.executable, "scripts/curate_dataset.py", "--help"],
        cwd=repository,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr
    assert "--cases" in completed.stdout


def test_module_entry_point_prints_help():
    repository = Path(__file__).resolve().parents[1]
    completed = subprocess.run(
        [sys.executable, "-m", "partcraft.curation", "--help"],
        cwd=repository,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr
    assert "--cases" in completed.stdout
