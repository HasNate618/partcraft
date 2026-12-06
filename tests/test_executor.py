from pathlib import Path
from typing import get_args

import cadquery as cq
import pytest

from partcraft import executor as executor_module
from partcraft.errors import ErrorCode
from partcraft.executor import execute
from partcraft.measure import measure_solid, result_shape

# Slow lane: this test pays a fixed external-process price for a worker or the slicer.
pytestmark = pytest.mark.slow



FIXTURES = Path(__file__).parent / "fixtures" / "good"


@pytest.mark.parametrize(
    "name",
    ["plate.py", "block.py", "l_bracket.py", "u_bracket.py", "servo_mount.py"],
)
def test_good_fixture_executes(name, tmp_path):
    outcome = execute(
        (FIXTURES / name).read_text(), export_stl=True, stl_path=tmp_path / f"{name}.stl"
    )
    assert outcome.ok, outcome.error
    assert outcome.measurement["solid_count"] == 1
    assert outcome.measurement["valid"] is True
    assert outcome.measurement["watertight"] is True
    assert outcome.dfam["dfam_pass"] is True
    assert outcome.dfam["min_wall_mm"] > 0
    # STL is persisted at the caller-supplied path; receipt storage arrives in M5.
    assert outcome.stl_path is not None


def test_exported_stl_persists(tmp_path):
    destination = tmp_path / "plate.stl"
    outcome = execute((FIXTURES / "plate.py").read_text(), export_stl=True, stl_path=destination)
    assert outcome.ok, outcome.error
    assert outcome.stl_path == str(destination)
    assert destination.is_file()
    assert destination.stat().st_size > 0


def test_thin_wall_executes_but_fails_dfam():
    program = (
        "import cadquery as cq\n"
        "result = cq.Workplane('XY').box(0.4, 20, 20, centered=(True, True, False))\n"
    )
    outcome = execute(program)
    assert outcome.ok, outcome.error
    assert outcome.dfam["dfam_pass"] is False
    assert any("wall" in warning for warning in outcome.dfam["hard_warnings"])


def test_plate_measurements():
    outcome = execute((FIXTURES / "plate.py").read_text())
    assert outcome.ok, outcome.error
    assert outcome.measurement["bbox_mm"]["x"] == pytest.approx(40)
    assert outcome.measurement["bbox_mm"]["y"] == pytest.approx(25)
    assert outcome.measurement["bbox_mm"]["z"] == pytest.approx(4)
    assert outcome.measurement["volume_mm3"] == pytest.approx(4000)


def test_servo_mount_has_z_and_x_cylinders():
    outcome = execute((FIXTURES / "servo_mount.py").read_text())
    assert outcome.ok, outcome.error
    cylinders = outcome.measurement["cylinders"]
    axes = {tuple(cylinder["axis"]) for cylinder in cylinders}
    assert (0.0, 0.0, 1.0) in axes
    assert (1.0, 0.0, 0.0) in axes
    assert outcome.measurement["cylinder_count"] == 4
    assert outcome.measurement["hole_count"] == 3
    holes = outcome.measurement["holes"]
    x_holes = [hole for hole in holes if tuple(hole["axis"]) == (1.0, 0.0, 0.0)]
    assert len(x_holes) == 1
    assert x_holes[0]["center"] == pytest.approx((0.0, 0.0, 20.0))
    assert x_holes[0]["depth"] == pytest.approx(48.0)
    assert x_holes[0]["drilled_depth"] == pytest.approx(8.0)
    z_holes = [hole for hole in holes if tuple(hole["axis"]) == (0.0, 0.0, 1.0)]
    assert sorted(hole["center"][1] for hole in z_holes) == pytest.approx([-25.0, 25.0])
    assert all(hole["center"][2] == pytest.approx(2.0) for hole in z_holes)
    assert outcome.measurement["bbox_mm"]["x"] == pytest.approx(48)
    assert outcome.measurement["bbox_mm"]["z"] == pytest.approx(34)


def test_external_pin_is_not_counted_as_a_hole():
    outcome = execute(
        "import cadquery as cq\nresult = cq.Workplane('XY').circle(3).extrude(10)\n"
    )
    assert outcome.ok, outcome.error
    assert outcome.measurement["cylinder_count"] == 1
    assert outcome.measurement["hole_count"] == 0


def test_native_stdout_does_not_corrupt_receipt():
    program = """
import os
import cadquery as cq
os.write(1, b"OpenCascade warning on the shared C stdout\\n")
result = cq.Workplane("XY").box(10, 10, 10)
"""
    outcome = execute(program)
    assert outcome.ok, outcome.error
    assert outcome.measurement["volume_mm3"] == pytest.approx(1000)


def test_system_exit_is_contract_violation():
    outcome = execute("import sys\nsys.exit(0)\n")
    assert not outcome.ok
    assert outcome.error["code"] == "contract_violation"


def test_stl_path_requires_export_flag(tmp_path):
    with pytest.raises(ValueError, match="export_stl=True"):
        execute(
            (FIXTURES / "plate.py").read_text(),
            export_stl=False,
            stl_path=tmp_path / "plate.stl",
        )


def test_measure_rejects_multiple_solids():
    shape = (
        cq.Workplane("XY")
        .box(1, 1, 1)
        .union(cq.Workplane("XY").box(1, 1, 1).translate((5, 0, 0)))
        .val()
    )
    with pytest.raises(ValueError, match="exactly one solid"):
        measure_solid(result_shape(shape))


def test_missing_result_is_contract_violation():
    outcome = execute("import cadquery as cq\ncq.Workplane('XY').box(1, 1, 1)\n")
    assert not outcome.ok
    assert outcome.error["code"] == "contract_violation"


def test_syntax_error():
    outcome = execute("result = (\n")
    assert not outcome.ok
    assert outcome.error["code"] == "syntax_error"


def test_import_error():
    outcome = execute("import definitely_not_installed\nresult = None\n")
    assert not outcome.ok
    assert outcome.error["code"] == "import_error"


def test_api_hallucination():
    outcome = execute("import cadquery as cq\nresult = cq.Workplane('XY').notARealMethod()\n")
    assert not outcome.ok
    assert outcome.error["code"] == "api_hallucination"


def test_aliased_workplane_api_error_is_api_hallucination():
    program = (
        "import cadquery as cq\n"
        "box = cq.Workplane('XY')\n"
        "result = box.notARealMethod()\n"
    )
    outcome = execute(program)
    assert not outcome.ok
    assert outcome.error["code"] == "api_hallucination"


def test_aliased_plain_python_attribute_error_is_contract_violation():
    program = "value = {}\nresult = value.notARealKey()\n"
    outcome = execute(program)
    assert not outcome.ok
    assert outcome.error["code"] == "contract_violation"


def test_stale_cadquery_result_does_not_hide_plain_python_error():
    program = (
        "import cadquery as cq\n"
        "result = cq.Workplane('XY').box(1, 1, 1)\n"
        "value = {}\n"
        "result = value.notARealKey()\n"
    )
    outcome = execute(program)
    assert not outcome.ok
    assert outcome.error["code"] == "contract_violation"


def test_aliased_workplane_call_type_error_is_api_hallucination():
    program = (
        "import cadquery as cq\n"
        "box = cq.Workplane('XY')\n"
        "result = box(1)\n"
    )
    outcome = execute(program)
    assert not outcome.ok
    assert outcome.error["code"] == "api_hallucination"


def test_plain_python_attribute_error_is_contract_violation():
    outcome = execute("result = {}.notARealKey()\n")
    assert not outcome.ok
    assert outcome.error["code"] == "contract_violation"


def test_plain_python_runtime_error_is_contract_violation():
    outcome = execute("result = 1 / 0\n")
    assert not outcome.ok
    assert outcome.error["code"] == "contract_violation"


def test_kernel_exception_is_not_plain_python_error():
    outcome = execute("import cadquery as cq\nresult = cq.Solid.makeCylinder(-1, 10)\n")
    assert not outcome.ok
    assert outcome.error["code"] == "kernel_exception"


def test_error_taxonomy_includes_eval_only_spec_mismatch():
    assert "spec_mismatch" in get_args(ErrorCode)


def test_invalid_solid():
    outcome = execute("result = None\n")
    assert not outcome.ok
    assert outcome.error["code"] == "invalid_solid"


def test_open_solid_is_invalid():
    program = """
import cadquery as cq
faces = cq.Workplane("XY").box(10, 10, 10).faces().vals()
result = cq.Solid.makeSolid(cq.Shell.makeShell(faces[:-1]))
"""
    outcome = execute(program)
    assert not outcome.ok
    assert outcome.error["code"] == "invalid_solid"


def test_zero_volume_revolved_surface_is_rejected_before_export(tmp_path):
    program = """
import cadquery as cq

body_r = 35.0
body_h = 145.0
shoulder_h = 20.0
neck_h = 15.0
lip_h = 5.0
wall = 2.2
bottom_t = 3.0
neck_r = 16.0
lip_r = 18.0
inner_body_r = body_r - wall
inner_neck_r = neck_r - wall
shoulder_top = body_h + shoulder_h
neck_top = shoulder_top + neck_h
lip_top = neck_top + lip_h
profile = [
    (0.0, 0.0), (body_r, 0.0), (body_r, body_h),
    (neck_r, shoulder_top), (neck_r, neck_top),
    (lip_r, neck_top), (lip_r, lip_top),
    (inner_neck_r, lip_top), (inner_neck_r, shoulder_top),
    (inner_body_r, body_h), (inner_body_r, bottom_t), (0.0, bottom_t),
]
result = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360.0, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))
)
"""
    stl_path = tmp_path / "degenerate.stl"
    outcome = execute(program, export_stl=True, stl_path=stl_path)
    assert not outcome.ok
    assert outcome.error["code"] == "invalid_solid"
    assert outcome.error["stage"] == "measure"
    assert "positive volume" in outcome.error["message"]
    assert not stl_path.exists()


def test_timeout():
    outcome = execute("import time\ntime.sleep(5)\nresult = None\n", timeout_s=1)
    assert not outcome.ok
    assert outcome.error["code"] == "timeout"


def test_signal_killed_worker_is_timeout(monkeypatch):
    class KilledProcess:
        pid = 12345
        returncode = -9

        def communicate(self, timeout=None):
            return "", ""

    monkeypatch.setattr(executor_module.subprocess, "Popen", lambda *a, **k: KilledProcess())
    outcome = execute("result = None\n")
    assert not outcome.ok
    assert outcome.error["code"] == "timeout"
    assert "signal" in outcome.error["message"]


@pytest.mark.parametrize("signal_number", [6, 11])
def test_abnormal_worker_death_is_kernel_exception(monkeypatch, signal_number):
    class CrashedProcess:
        pid = 12345
        returncode = -signal_number

        def communicate(self, timeout=None):
            return "", "native worker crashed"

    monkeypatch.setattr(executor_module.subprocess, "Popen", lambda *a, **k: CrashedProcess())
    outcome = execute("result = None\n", memory_mb=2048)
    assert not outcome.ok
    assert outcome.error["code"] == "kernel_exception"
    assert "2048 MB" in outcome.error["message"]


def test_timeout_kill_race_parses_completed_receipt(monkeypatch):
    class CompletedProcess:
        pid = 12345
        returncode = 0

        def __init__(self, command, **kwargs):
            self.receipt_path = Path(command[6])
            self.calls = 0

        def communicate(self, timeout=None):
            self.calls += 1
            if self.calls == 1:
                raise executor_module.subprocess.TimeoutExpired("worker", timeout)
            self.receipt_path.write_text(
                '{"ok": true, "measurement": {}, "error": null, "stl": null}'
            )
            return "", ""

    def already_exited(pid, sig):
        raise ProcessLookupError

    monkeypatch.setattr(executor_module.subprocess, "Popen", CompletedProcess)
    monkeypatch.setattr(executor_module.os, "killpg", already_exited)
    outcome = execute("result = None\n", timeout_s=1)
    assert outcome.ok


def test_a_hinge_floor_reaches_the_worker_that_measures_the_wall():
    """The floor has to cross the process boundary: the worker is what computes DfAM.

    Passing it to ``execute`` and forgetting to forward it would look like a judge that ignores it,
    so the assertion is on the recorded threshold, not on the call.
    """
    program = (
        "import cadquery as cq\n"
        "result = cq.Workplane('XY').box(20, 20, 0.5, centered=(True, True, False))\n"
    )

    default = execute(program, timeout_s=60)
    hinged = execute(program, timeout_s=60, min_wall_mm=0.4)

    assert default.dfam["minimum_wall_threshold_mm"] == 0.8
    assert default.dfam["dfam_pass"] is False
    assert hinged.dfam["minimum_wall_threshold_mm"] == 0.4
    assert hinged.dfam["dfam_pass"] is True
