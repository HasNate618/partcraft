"""Tests for the geometry probes and the archetype assertions built on them."""

from __future__ import annotations

import cadquery as cq

from partcraft.archetypes import (
    OBJECT_ARCHETYPES,
    VESSEL_CLOSED,
    VESSEL_OPEN,
    checks_for,
    classify_object,
    evaluate,
)
from partcraft.measure import measure_solid


def bottle() -> cq.Shape:
    """A revolved bottle with a 2 mm wall and a 2.5 mm floor, plus a neck."""
    return (
        cq.Workplane("XZ")
        .moveTo(0, 0)
        .lineTo(36.0, 0)
        .lineTo(36.0, 200.0)
        .lineTo(34.0, 200.0)
        .lineTo(34.0, 2.5)
        .lineTo(0.0, 2.5)
        .close()
        .revolve(360, (0, 0, 0), (0, 1, 0))
        .val()
    )


def test_a_hollow_vessel_reports_a_cavity_and_a_wall():
    measurement = measure_solid(bottle())

    assert measurement["has_cavity"] is True
    assert measurement["max_inner_loops"] >= 1
    assert measurement["fill_ratio"] < 0.6
    assert 1.5 <= measurement["min_wall_mm"] <= 2.5


def test_a_solid_cylinder_is_not_a_vessel():
    """This is the failure the probes exist for: a cylinder dressed up as a bottle."""
    measurement = measure_solid(cq.Workplane("XY").circle(20).extrude(60).val())

    assert measurement["has_cavity"] is False
    assert measurement["max_inner_loops"] == 0


def test_fill_ratio_alone_does_not_separate_a_solid_from_a_vessel():
    """A cylinder fills pi/4 of its box, which is why hollowness needs sections as well."""
    measurement = measure_solid(cq.Workplane("XY").circle(20).extrude(60).val())

    assert 0.7 < measurement["fill_ratio"] < 0.85


def test_an_external_boss_is_inventoried_as_a_boss_not_a_hole():
    plate = cq.Workplane("XY").box(80, 60, 4).faces(">Z").workplane().circle(8).extrude(10).val()

    measurement = measure_solid(plate)

    assert measurement["hole_count"] == 0
    assert measurement["external_count"] == 1
    assert measurement["externals"][0]["diameter"] == 16.0


def test_a_drilled_hole_is_still_a_hole():
    plate = cq.Workplane("XY").box(80, 60, 4).faces(">Z").workplane().hole(6).val()

    measurement = measure_solid(plate)

    assert measurement["hole_count"] == 1
    assert measurement["external_count"] == 0


def test_a_hollow_bottle_passes_the_vessel_checks():
    measurement = measure_solid(bottle())

    results = evaluate(checks_for(VESSEL_CLOSED), measurement)

    assert [result["status"] for result in results] == ["pass", "pass", "pass"]
    assert {result["provenance"] for result in results} == {"inferred_from_object"}


def test_a_solid_cylinder_fails_the_vessel_checks():
    measurement = measure_solid(cq.Workplane("XY").circle(20).extrude(60).val())

    results = evaluate(checks_for(VESSEL_CLOSED), measurement)

    failing = [result["metric"] for result in results if result["status"] == "fail"]

    assert "has_cavity" in failing


def test_a_tray_is_not_judged_on_fill_ratio():
    """An open tray is hollow but may fill most of its box; only the opening is asserted."""
    checks = checks_for(VESSEL_OPEN)

    assert [check["metric"] for check in checks] == ["has_cavity"]


def test_a_bracket_is_never_asked_to_be_hollow():
    """The plan's Tier-2 checks applied globally would reject every correct bracket."""
    assert classify_object("bracket") == "panel"
    assert checks_for("panel") == ()


def test_every_sampled_object_has_an_archetype():
    from partcraft.requests import OBJECT_ACTIONS

    missing = set(OBJECT_ACTIONS) - set(OBJECT_ARCHETYPES)

    assert not missing, missing


def test_an_unmeasured_metric_is_unasserted_rather_than_failed():
    check = {
        "metric": "min_wall_mm",
        "op": "gte",
        "target": 1.0,
        "provenance": "inferred_from_object",
    }

    results = evaluate([check], {})

    assert results[0]["status"] == "unasserted"
    assert results[0]["detail"] == "not measured"
