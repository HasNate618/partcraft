import json
import math

import cadquery as cq
import pytest

from partcraft.features import FeatureReport, analyse, slice_areas
from partcraft.measure import measure_solid


def _jar_cap() -> cq.Shape:
    """The threaded, knurled cap from the pretrial case, rebuilt in process.

    Copied from the program the judge praised for its thread: 65 mm OD, top wall, blind bore, a
    swept helical ridge and straight knurl flutes. It is the only fixture whose form is only
    visible to the kernel.
    """
    radius, height, top_wall, bore_radius = 32.5, 20.0, 3.0, 29.5
    pitch, thread_height, thread_start = 4.0, 11.0, 1.5
    crest_radius, root_radius = 28.3, 30.0

    cap = cq.Workplane("XY").circle(radius).extrude(height)
    cap = cap.cut(cq.Workplane("XY").circle(bore_radius).extrude(height - top_wall))
    cap = cap.union(
        cq.Workplane("XY").circle(radius).extrude(top_wall).translate((0, 0, height - top_wall))
    )
    cap = cap.edges(">Z").chamfer(0.8)
    cap = cap.edges("<Z").chamfer(0.5)

    flutes = 52
    points = [
        (32.6 * math.cos(math.tau * index / flutes), 32.6 * math.sin(math.tau * index / flutes))
        for index in range(flutes)
    ]
    knurl = cq.Workplane("XY").pushPoints(points).circle(1.0).extrude(height - 1.0)
    cap = cap.cut(knurl)

    helix = cq.Wire.makeHelix(pitch, thread_height, 29.0)
    section = (
        cq.Workplane("XZ")
        .moveTo(root_radius, -1.15)
        .lineTo(crest_radius, -0.50)
        .lineTo(crest_radius, 0.50)
        .lineTo(root_radius, 1.15)
        .close()
        .wire()
    )
    thread = section.sweep(cq.Workplane(obj=helix), isFrenet=True).translate((0, 0, thread_start))
    return cap.union(thread).val()


def _pen_cup() -> cq.Shape:
    """A cup with the bore cut from the top, so the wall is at -Z."""
    return (
        cq.Workplane("XY")
        .circle(20)
        .extrude(40)
        .cut(cq.Workplane("XY").workplane(offset=3).circle(17).extrude(37))
        .val()
    )


def _through_hole_plate() -> cq.Shape:
    return (
        cq.Workplane("XY")
        .box(40, 40, 6, centered=(True, True, False))
        .faces(">Z")
        .workplane()
        .hole(10)
        .val()
    )


def _plain_box() -> cq.Shape:
    return cq.Workplane("XY").box(30, 20, 10, centered=(True, True, False)).val()


def _box_with_internal_void() -> cq.Shape:
    """A 40x40x20 box with a 30x30x10 cavity sealed inside it, so both ends are walls."""
    return cq.Workplane("XY").box(40, 40, 20).cut(cq.Workplane("XY").box(30, 30, 10)).val()


def _three_solids() -> cq.Shape:
    return (
        cq.Workplane("XY")
        .box(10, 10, 10)
        .union(cq.Workplane("XY").box(10, 10, 10).translate((20, 0, 0)))
        .union(cq.Workplane("XY").box(10, 10, 10).translate((40, 0, 0)))
        .val()
    )


@pytest.fixture(scope="module")
def jar_cap() -> cq.Shape:
    return _jar_cap()


@pytest.fixture(scope="module")
def jar_cap_report(jar_cap: cq.Shape) -> FeatureReport:
    return analyse(jar_cap)


def test_a_threaded_cap_reads_as_one_closed_end_a_blind_bore_and_a_thread(jar_cap_report):
    report = jar_cap_report
    assert report.closed_end == "+Z"
    assert report.blind_bore is True
    assert report.thread_like is True
    assert report.hole_count == 1
    assert report.hole_diameters_mm[0] == pytest.approx(59.0, abs=0.1)


def test_thread_evidence_names_the_oscillation_and_the_swept_surfaces(jar_cap_report):
    evidence = jar_cap_report.thread_evidence
    # A ridge swells the section by about a tenth; a closed wall would swell it several fold, so
    # the band is what separates a thread from a thick top.
    assert 1.05 < evidence["interior_area_ratio"] < 1.5
    assert evidence["interior_peak_slice"] != evidence["interior_trough_slice"]
    assert 0 < evidence["interior_peak_slice"] < len(jar_cap_report.cross_section_mm2) - 1
    assert evidence["bspline_faces"] + evidence["cone_faces"] > 0
    assert jar_cap_report.surface_census["bspline"] == evidence["bspline_faces"]


def test_a_blind_bore_depth_comes_from_the_hole_inventory_not_the_slices(jar_cap_report):
    # measure_solid reports how deep each bore runs, and the slice profile can only bracket that
    # to one slice interval. The kernel's own number is the one to quote.
    assert jar_cap_report.bore_depth_mm == pytest.approx(16.5, abs=0.1)
    assert any("hole inventory reports a bore" in note for note in jar_cap_report.notes)


def test_a_bore_without_a_reported_depth_falls_back_to_the_bracketed_wall(monkeypatch):
    """A hole inventory without depths still yields a depth, with the slack stated in a note."""
    import partcraft.features as features

    shape = cq.Workplane("XY").circle(20).extrude(20).faces(">Z").workplane().hole(30, depth=15)
    measurement = measure_solid(shape.val())
    blind = dict(measurement)
    blind["holes"] = [
        {key: value for key, value in hole.items() if key != "depth"}
        for hole in measurement["holes"]
    ]
    report = features.analyse(shape.val(), blind)
    assert report.bore_depth_mm > 0.0
    assert any("closed wall lies between" in note for note in report.notes)


def test_the_slice_helper_sees_an_annulus_under_a_closed_top(jar_cap):
    cross = slice_areas(jar_cap, [1.0, 5.0, 10.0, 15.0, 19.0])
    assert [z for z, _ in cross] == [1.0, 5.0, 10.0, 15.0, 19.0]
    wall_band = [area for _, area in cross[:4]]
    # An annulus of 65 mm outside and 59 mm inside is about 520 to 600 mm2; the closed top is a
    # full disc of some 3300 mm2. That gap is the whole closed-end test.
    assert all(450.0 < area < 700.0 for area in wall_band)
    assert cross[-1][1] > 5 * max(wall_band)


def test_an_open_cup_is_blind_from_the_end_that_carries_the_wall():
    report = analyse(_pen_cup())
    assert report.closed_end == "-Z"
    assert report.blind_bore is True
    # Four millimetres of wall on a forty millimetre cup, bracketed to the slice spacing.
    assert report.bore_depth_mm == pytest.approx(36.0, abs=2.0)
    assert report.thread_like is False
    assert report.hole_count == 1


def test_a_through_hole_leaves_neither_end_closed():
    report = analyse(_through_hole_plate())
    assert report.closed_end == "none"
    assert report.blind_bore is False
    assert report.bore_depth_mm == 0.0
    assert report.hole_count == 1
    assert report.hole_diameters_mm == [pytest.approx(10.0, abs=0.01)]
    assert report.thread_like is False


def test_an_enclosed_void_is_closed_at_both_ends_and_still_not_a_blind_bore():
    report = analyse(_box_with_internal_void())
    assert report.closed_end == "both"
    assert report.blind_bore is False
    assert report.hole_count == 0


def test_a_plain_box_has_no_feature_to_report():
    report = analyse(_plain_box())
    assert report.closed_end == "none"
    assert report.blind_bore is False
    assert report.thread_like is False
    assert report.hole_count == 0
    assert report.hole_diameters_mm == []
    assert report.bore_depth_mm == 0.0


def test_three_solids_are_refused_rather_than_judged():
    report = analyse(_three_solids())
    assert report.blind_bore is False
    assert report.thread_like is False
    assert report.cross_section_mm2 == []
    assert any("3 solids" in note for note in report.notes)


def test_a_flat_face_has_no_profile_to_judge():
    report = analyse(cq.Workplane("XY").circle(10).val())
    assert report.blind_bore is False
    assert report.thread_like is False
    assert report.cross_section_mm2 == []
    assert report.notes != []


def test_a_slice_past_the_end_of_a_part_reports_no_material():
    assert slice_areas(_plain_box(), [5.0, 25.0]) == [(5.0, 601.0), (25.0, 0.0)]


def test_an_existing_measurement_is_reused_rather_than_taken_again():
    box = _plain_box()
    report = analyse(box, measure_solid(box))
    assert report.surface_census == {"plane": 6}
    assert report.hole_count == 0
    assert report.thread_like is False


def test_a_measurement_of_several_solids_is_refused_even_when_supplied():
    report = analyse(_plain_box(), {"solid_count": 2, "hole_count": 0, "surface_types": {}})
    assert report.cross_section_mm2 == []
    assert report.blind_bore is False
    assert any("2 solids" in note for note in report.notes)


def test_the_report_serialises_for_a_judge_prompt(jar_cap_report):
    payload = json.loads(json.dumps(jar_cap_report.to_dict()))
    assert payload["closed_end"] == "+Z"
    assert payload["thread_evidence"]["interior_area_ratio"] > 1.0
    assert len(payload["cross_section_mm2"]) == 10


def test_a_through_hole_is_not_a_blind_bore_even_when_one_end_is_thicker():
    """An L-bracket is 45 mm tall and 5 mm thick at the leg; its M5 holes go straight through.

    Inferring "blind" from one end of the part being thicker than the other is what reported those
    four through holes as a blind bore, which is a claim a judge would then repeat.
    """
    leg = cq.Workplane("XY").box(80, 60, 5, centered=(True, True, False))
    upright = cq.Workplane("XY").box(5, 60, 40, centered=(False, True, False))
    bracket = leg.union(upright)
    holed = (
        bracket.faces(">Z")
        .workplane(centerOption="CenterOfBoundBox")
        .pushPoints([(-25, -18), (-25, 20), (25, -18), (25, 20)])
        .hole(5.5)
    )
    shape = holed.val()
    report = analyse(shape, measure_solid(shape))
    assert report.hole_count == 4
    assert report.thread_like is False
    assert report.blind_bore is False
    assert report.bore_depth_mm == 0.0
