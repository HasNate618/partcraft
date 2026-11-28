from pathlib import Path

import pytest

from partcraft.pipeline import run_program
from partcraft.sampler import servo_mount_spec
from partcraft.verbalizer import verbalize

FIXTURES = Path(__file__).parent / "fixtures"


def test_servo_spec_verbalizes_and_measured_fixture_matches(tmp_path):
    spec = servo_mount_spec()
    prompt = verbalize(spec)
    assert "40 mm" in prompt and "50 mm" in prompt
    assert "48 mm" not in prompt
    line_hole = next(hole for hole in spec.holes if hole.arrangement == "line")
    assert line_hole.direction == "Y"

    program = (FIXTURES / "good" / "servo_mount.py").read_text()
    result = run_program(
        program,
        prompt=prompt,
        results_dir=tmp_path,
        metadata={"arm": "phase1-expressibility", "family": "u_bracket"},
        model_output=False,
        slice_part=False,
    )
    assert result["execution"].ok, result["execution"].error
    measurement = result["execution"].measurement
    assert measurement["bbox_mm"]["x"] == pytest.approx(48, abs=0.1)
    measured_gap = measurement["bbox_mm"]["x"] - 2 * spec.arms.thickness
    assert measured_gap == pytest.approx(spec.arms.gap, abs=0.1)

    base_holes = [hole for hole in measurement["holes"] if hole["axis"] == [0.0, 0.0, 1.0]]
    assert len(base_holes) == 2
    spacing_axis = "XYZ".index(line_hole.direction)
    spacing = abs(base_holes[0]["center"][spacing_axis] - base_holes[1]["center"][spacing_axis])
    assert spacing == pytest.approx(50, abs=0.1)
    cross_arm = [hole for hole in measurement["holes"] if hole["axis"] == [1.0, 0.0, 0.0]]
    assert len(cross_arm) == 1
    assert cross_arm[0]["wall_face_count"] == 2
