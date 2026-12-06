"""The four mechanism fixtures: threaded joint, snap arm, living hinge and a hollow vessel.

Each is executed through the real worker, so a fixture that stops slicing or stops being a single
valid solid fails here rather than costing pilot attempts. Geometry must build in under five
seconds of kernel time; the worker's own start-up is measured separately and not counted.
"""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from partcraft.executor import execute
from partcraft.measure import measure_solid, result_shape
from partcraft.print_judge import slice_stl

# Slow lane: this test pays a fixed external-process price for a worker or the slicer.
pytestmark = pytest.mark.slow


FIXTURES = Path(__file__).parent / "fixtures" / "good"
MECHANISMS = (
    "threaded_bottle.py",
    "threaded_cap.py",
    "snap_enclosure.py",
    "living_hinge.py",
    "hollow_bottle.py",
)

BUILD_BUDGET_S = 5.0


def build(source: str):
    """Run a fixture's program in-process and return its solid."""
    namespace: dict[str, object] = {}
    exec(compile(source, "<fixture>", "exec"), namespace)  # noqa: S102 - our own fixture
    return result_shape(namespace["result"])


@pytest.mark.parametrize("name", MECHANISMS)
def test_a_mechanism_fixture_builds_within_budget(name):
    source = (FIXTURES / name).read_text()

    started = time.time()
    solid = build(source)
    elapsed = time.time() - started

    assert elapsed < BUILD_BUDGET_S, f"{name} took {elapsed:.2f}s of kernel time"
    assert solid.isValid() is True
    assert len(solid.Solids()) == 1


@pytest.mark.parametrize("name", MECHANISMS)
def test_a_mechanism_fixture_passes_the_worker_gate(name, tmp_path):
    outcome = execute(
        (FIXTURES / name).read_text(),
        export_stl=True,
        stl_path=tmp_path / f"{name}.stl",
    )

    assert outcome.ok, outcome.error
    assert outcome.measurement["valid"] is True
    assert outcome.measurement["watertight"] is True
    assert outcome.dfam["dfam_pass"] is True, outcome.dfam["hard_warnings"]


def test_the_hollow_bottle_is_measured_as_a_vessel():
    measurement = measure_solid(build((FIXTURES / "hollow_bottle.py").read_text()))

    assert measurement["has_cavity"] is True
    assert 1.8 <= measurement["min_wall_mm"] <= 2.2


def test_the_threaded_bottle_carries_an_external_thread():
    """A swept thread is a spline surface, not a cylinder: the census is what makes it visible."""
    measurement = measure_solid(build((FIXTURES / "threaded_bottle.py").read_text()))

    assert measurement["surface_types"].get("bspline", 0) >= 3, measurement["surface_types"]
    # The neck's outermost full circle sits at the thread flank roots, so 32 mm rather than the
    # 30 mm core: the thread is what trims the core's cylindrical faces away.
    assert 32.0 in [round(item["diameter"], 1) for item in measurement["externals"]]


def test_the_cap_carries_a_bore_and_an_internal_thread():
    measurement = measure_solid(build((FIXTURES / "threaded_cap.py").read_text()))

    assert measurement["surface_types"].get("bspline", 0) >= 3, measurement["surface_types"]
    radii = sorted(round(item["radius"], 2) for item in measurement["holes"])
    assert radii and radii[0] == pytest.approx(16.8, abs=0.3), radii


def test_an_unthreaded_part_has_no_spline_faces():
    """The thread signal has to be absent from plain prismatic work, or it means nothing."""
    measurement = measure_solid(build((FIXTURES / "snap_enclosure.py").read_text()))

    assert measurement["surface_types"] == {"plane": 17}


def test_the_snap_arm_is_thin_enough_to_flex_and_thick_enough_to_print():
    solid = build((FIXTURES / "snap_enclosure.py").read_text())
    measurement = measure_solid(solid)

    assert measurement["bbox_mm"]["x"] == pytest.approx(60.0, abs=0.1)
    assert 1.0 <= measurement["min_wall_mm"] <= 2.0


@pytest.mark.parametrize("name", ["threaded_bottle.py", "snap_enclosure.py"])
def test_a_mechanism_fixture_slices(name, tmp_path):
    """Printability is measured, not assumed: the two riskiest fixtures must slice without error."""
    source = (FIXTURES / name).read_text()
    stl = tmp_path / f"{name}.stl"
    outcome = execute(source, export_stl=True, stl_path=stl)
    assert outcome.ok, outcome.error

    gcode = tmp_path / f"{name}.gcode"
    sliced = slice_stl(stl, gcode)

    assert "error" not in sliced, sliced
    assert gcode.is_file()
