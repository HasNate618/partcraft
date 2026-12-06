import cadquery as cq
import pytest

from partcraft.dfam import check_dfam


def test_plate_wall_and_bed_checks():
    shape = cq.Workplane("XY").box(40, 25, 4, centered=(True, True, False)).val()
    result = check_dfam(shape, bed_mm=(250, 210, 210))
    assert result["min_wall_mm"] == pytest.approx(4)
    assert result["fits_bed"] is True
    assert result["hard_warnings"] == []


def test_thin_wall_is_rejected():
    shape = cq.Workplane("XY").box(0.4, 20, 20, centered=(True, True, False)).val()
    result = check_dfam(shape)
    assert result["min_wall_mm"] == pytest.approx(0.4, abs=1e-5)
    assert result["fits_bed"] is True
    assert any("wall" in warning for warning in result["hard_warnings"])


def test_thin_pin_is_rejected():
    shape = cq.Workplane("XY").circle(0.2).extrude(20).val()
    result = check_dfam(shape)
    assert result["min_wall_mm"] == pytest.approx(0.4, abs=1e-5)
    assert any("wall" in warning for warning in result["hard_warnings"])


def test_small_hole_is_rejected_but_wall_can_be_thick():
    shape = cq.Workplane("XY").box(20, 20, 10).faces(">Z").workplane().hole(1).val()
    result = check_dfam(shape)
    assert result["min_hole_diameter_mm"] == pytest.approx(1)
    assert any("hole" in warning for warning in result["hard_warnings"])


def test_oversized_part_does_not_fit_bed():
    shape = cq.Workplane("XY").box(260, 20, 4, centered=(True, True, False)).val()
    result = check_dfam(shape)
    assert result["fits_bed"] is False
    assert any("bed" in warning for warning in result["hard_warnings"])


def test_a_hinge_leaf_is_judged_against_the_hinge_floor_not_the_wall_floor():
    """A living hinge is thin by design: the wall floor exists to catch walls, not hinges.

    Judging an 0.5 mm leaf against the 0.8 mm wall minimum fails the one feature the request asked
    for, and the repair that follows thickens it until it no longer bends.
    """
    leaf = cq.Workplane("XY").box(20, 20, 0.5, centered=(True, True, False)).val()

    as_a_wall = check_dfam(leaf)
    as_a_hinge = check_dfam(leaf, min_wall_mm=0.4)

    assert as_a_wall["dfam_pass"] is False
    assert as_a_hinge["dfam_pass"] is True
    assert as_a_hinge["minimum_wall_threshold_mm"] == 0.4
    assert as_a_hinge["min_wall_mm"] == pytest.approx(0.5, abs=1e-6)
