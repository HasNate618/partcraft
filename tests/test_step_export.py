from pathlib import Path

import pytest

from partcraft.executor import execute
from partcraft.pipeline import run_program, slice_existing_run

# Slow lane: this test pays a fixed external-process price for a worker or the slicer.
pytestmark = pytest.mark.slow




FIXTURE = Path(__file__).parent / "fixtures" / "good" / "plate.py"


def test_execute_exports_step(tmp_path):
    step_path = tmp_path / "part.step"
    outcome = execute(FIXTURE.read_text(), step_path=step_path)
    assert outcome.ok, outcome.error
    assert outcome.step_path == str(step_path)
    assert step_path.is_file()
    assert step_path.stat().st_size > 0


def test_run_program_exports_geometry_without_slicing(tmp_path):
    result = run_program(
        "import cadquery as cq\nresult = cq.Workplane('XY').box(20, 10, 4)\n",
        prompt="make a plate",
        results_dir=tmp_path,
        model_output=False,
        slice_part=False,
    )
    receipt_path = Path(result["path"])
    assert result["execution"].ok
    assert result["execution"].step_path is not None
    assert Path(result["execution"].step_path).is_file()
    assert Path(result["execution"].stl_path).is_file()
    assert Path(result["execution"].render_path).is_file()
    assert result["print_verdict"] is None
    assert receipt_path.with_name("part.gcode").exists() is False


def test_slice_existing_run_updates_receipt(tmp_path, monkeypatch):
    result = run_program(
        "import cadquery as cq\nresult = cq.Workplane('XY').box(20, 10, 4)\n",
        prompt="make a plate",
        results_dir=tmp_path,
        model_output=False,
        slice_part=False,
    )

    verdict = {"print_ready": True, "hard_warnings": [], "metrics": {}}

    def fake_judge(stl_path, dfam, output_gcode):
        output_gcode.write_text("; fake gcode\n")
        return verdict

    monkeypatch.setattr("partcraft.pipeline.judge_print", fake_judge)

    receipt = slice_existing_run(tmp_path, result["run_id"])
    assert receipt["print_verdict"] == verdict
    assert Path(result["path"]).with_name("part.gcode").is_file()
