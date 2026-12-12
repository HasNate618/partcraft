"""Tests for the mating frame and the interference check built on it."""

from __future__ import annotations

from pathlib import Path

import cadquery as cq
import pytest

from partcraft.assembly import assembly_check, find_mating_pair
from partcraft.measure import measure_solid

FIXTURES = Path(__file__).parent / "fixtures" / "good"


def boss() -> cq.Shape:
    """A 30 mm boss, 12 mm tall, on a 4 mm plate."""
    return (
        cq.Workplane("XY").box(60, 40, 4).faces(">Z").workplane().circle(15.0).extrude(12.0).val()
    )


def lid(clearance: float) -> cq.Shape:
    """A 38 mm cup whose bore clears the boss by ``clearance``."""
    return (
        cq.Workplane("XY")
        .circle(19.0)
        .extrude(16.0)
        .faces("<Z")
        .workplane()
        .circle(15.0 + clearance)
        .cutBlind(-14.0)
        .val()
    )


def build(name: str) -> cq.Shape:
    namespace: dict[str, object] = {}
    exec(compile((FIXTURES / name).read_text(), name, "exec"), namespace)  # noqa: S102
    return namespace["result"].val()


def check(first: cq.Shape, second: cq.Shape) -> dict:
    return assembly_check(first, second, measure_solid(first), measure_solid(second))


def test_a_bore_over_a_boss_mates():
    result = check(boss(), lid(0.4))

    assert result["status"] == "pass"
    assert result["interference_mm3"] == 0.0
    assert result["interface"]["clearance_mm"] == pytest.approx(0.4, abs=0.01)


def test_an_undersized_bore_is_a_collision():
    """The bore is within the mating window but too small to clear the boss."""
    result = check(boss(), lid(-0.15))

    assert result["status"] == "fail"
    assert result["interference_mm3"] > result["tolerance_mm3"]


def test_a_pair_with_no_shared_interface_is_unverifiable_not_failed():
    """Shapes that share no cylinder may be right; the check simply cannot say."""
    result = check(boss(), cq.Workplane("XY").box(20, 20, 2).val())

    assert result["status"] == "assembly_unverifiable"
    assert result["reason"] == "no_mating_interface"


def test_a_bore_far_too_small_is_not_silently_paired():
    """Beyond twice the clearance the radii are not an interface, so the check declines."""
    result = check(boss(), lid(-3.0))

    assert result["status"] == "assembly_unverifiable"


def test_the_mating_frame_is_derived_from_measurement_not_from_position():
    """Both parts sit on the origin; only measured geometry can tell them how to meet."""
    first, second = boss(), lid(0.4)
    first_measurement, second_measurement = measure_solid(first), measure_solid(second)
    before = (first.BoundingBox().center, second.BoundingBox().center)

    result = assembly_check(first, second, first_measurement, second_measurement)

    assert result["status"] == "pass"
    assert result["attempts"]
    # The check seats a copy. If it moved the caller's parts, the next measurement would describe
    # geometry nobody built.
    assert (first.BoundingBox().center, second.BoundingBox().center) == before


def test_the_tightest_candidate_wins_when_several_cylinders_match():
    plate = (
        cq.Workplane("XY")
        .box(120, 40, 4)
        .faces(">Z")
        .workplane()
        .pushPoints([(-40, 0), (40, 0)])
        .circle(10.0)
        .extrude(6.0)
        .val()
    )
    cup = (
        cq.Workplane("XY")
        .circle(14.0)
        .extrude(10.0)
        .faces("<Z")
        .workplane()
        .circle(10.6)
        .cutBlind(-8.0)
        .val()
    )

    pair = find_mating_pair(measure_solid(plate), measure_solid(cup))

    assert pair is not None
    assert pair.clearance_mm == pytest.approx(0.6, abs=0.01)


def test_a_threaded_pair_is_reported_rather_than_judged():
    """Crests meet roots at an angle the check cannot know, so it names the ambiguity."""
    result = check(build("threaded_bottle.py"), build("threaded_cap.py"))

    assert result["status"] == "assembly_unverifiable"
    assert result["reason"] == "threaded_phase"
    assert result["threaded"] is True
    assert result["interference_mm3"] > 0
    assert result["note"]


def test_a_threaded_pair_one_size_too_small_stays_unverifiable():
    """A threaded mismatch cannot be attributed, so it is reported, not failed."""
    wide = (
        cq.Workplane("XY")
        .circle(15.0)
        .extrude(20.0)
        .faces(">Z")
        .workplane()
        .circle(9.0)
        .cutBlind(-18.0)
        .val()
    )

    result = check(wide, build("threaded_cap.py"))

    assert result["status"] in {"fail", "assembly_unverifiable"}
    assert result["status"] != "pass"


def test_measure_solid_names_each_solid_when_several():
    main = cq.Workplane("XY").box(20, 20, 50).val()
    floater = cq.Workplane("XY").box(30, 10, 5).translate((0, 0, 80)).val()
    shape = cq.Compound.makeCompound([main, floater])

    with pytest.raises(ValueError) as caught:
        measure_solid(shape)

    message = str(caught.value)
    assert "expected exactly one solid, found 2" in message
    # Largest first: the main body, then the floater with its own extent.
    assert "solid 1: volume=20000.0mm3" in message
    assert "solid 2: volume=1500.0mm3" in message
    assert "z[77.5,82.5]" in message
