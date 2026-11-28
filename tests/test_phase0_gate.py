from pathlib import Path

import pytest

from partcraft.executor import execute
from partcraft.pipeline import run_program
from partcraft.receipt import dump_evidence
from partcraft.retry import execute_with_retry

FIXTURES = Path(__file__).parent / "fixtures"
GOOD = sorted((FIXTURES / "good").glob("*.py"))


def test_twenty_good_fixtures_cover_four_families():
    assert len(GOOD) == 20
    for prefix in ("plate", "block", "l_bracket"):
        assert sum(path.name.startswith(prefix) for path in GOOD) == 5
    assert sum(path.name.startswith(("u_bracket", "servo")) for path in GOOD) == 5


@pytest.mark.parametrize("path", GOOD, ids=lambda path: path.stem)
def test_good_fixture_passes_complete_pipeline(path, tmp_path):
    result = run_program(
        path.read_text(),
        prompt=f"fixture: {path.stem}",
        results_dir=tmp_path,
        metadata={"arm": "fixture", "family": path.stem.split("_")[0]},
        model_output=False,
    )
    assert result["execution"].ok, result["execution"].error
    assert result["execution"].measurement["solid_count"] == 1
    assert result["execution"].dfam["dfam_pass"] is True
    assert result["print_verdict"]["print_ready"] is True, result["print_verdict"]["hard_warnings"]
    assert Path(result["execution"].stl_path).is_file()
    assert Path(result["execution"].render_path).is_file()
    assert (Path(result["path"]).parent / "part.gcode").is_file()


@pytest.mark.parametrize(
    ("name", "code"),
    [
        ("contract_violation.py", "contract_violation"),
        ("syntax_error.py", "syntax_error"),
        ("import_error.py", "import_error"),
        ("api_hallucination.py", "api_hallucination"),
        ("kernel_exception.py", "kernel_exception"),
        ("invalid_solid.py", "invalid_solid"),
        ("timeout.py", "timeout"),
    ],
)
def test_bad_fixture_classification(name, code):
    timeout = 1 if code == "timeout" else 15
    outcome = execute((FIXTURES / "bad" / name).read_text(), timeout_s=timeout)
    assert not outcome.ok
    assert outcome.error["code"] == code


def test_retry_repairs_bad_fixture():
    bad = (FIXTURES / "bad" / "api_hallucination.py").read_text()
    good = (FIXTURES / "good" / "block.py").read_text()
    outcome = execute_with_retry(
        "make a block", lambda prompt, feedback: bad if feedback is None else good,
        model_output=False,
    )
    assert outcome.ok
    assert len(outcome.attempts) == 2


@pytest.mark.parametrize("name", ["thin_wall.py", "oversized.py", "thin_pin.py", "small_hole.py"])
def test_unprintable_fixture_is_rejected(name, tmp_path):
    result = run_program(
        (FIXTURES / "unprintable" / name).read_text(),
        prompt=f"fixture: {name}",
        results_dir=tmp_path,
        metadata={"arm": "fixture", "family": "unprintable"},
        model_output=False,
    )
    assert result["execution"].ok, result["execution"].error
    assert result["print_verdict"]["print_ready"] is False
    assert result["print_verdict"]["hard_warnings"]


def test_gate_evidence_regenerates_identically(tmp_path):
    run_program(
        (FIXTURES / "good" / "plate.py").read_text(),
        prompt="gate evidence",
        results_dir=tmp_path,
        metadata={"arm": "fixture"},
        model_output=False,
    )
    first = {path.name: path.read_bytes() for path in dump_evidence(tmp_path)}
    second = {path.name: path.read_bytes() for path in dump_evidence(tmp_path)}
    assert first == second
