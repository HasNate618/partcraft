"""Tests for assertions derived from the dimensions a prompt states out loud."""

from __future__ import annotations

from partcraft.prompt_checks import (
    check_expectations,
    extract_expectations,
    revised_expectation,
)

ENCLOSURE = (
    "Make a two-piece snap-fit enclosure for a 90 x 60 x 25 mm board. 2 mm walls, "
    "0.2 mm clearance between the halves, and a 0.4 mm snap lip on the long side. "
    "Add four M3 standoffs in the corners, 8 mm tall with 3.2 mm pilot holes."
)
HINGE = (
    "Design a hinge as one printable part: two leaves 60 x 40 mm and 3 mm thick, joined by "
    "a 4 mm pin along the 60 mm edge."
)
GEARBOX = (
    "A gearbox cover for a 90 mm bolt circle: six 4 mm holes on that circle, 110 mm outer "
    "diameter, 12 mm tall, 3 mm walls."
)
HOLDER = "A pen holder that stacks: 55 mm outside diameter, 95 mm tall, 3 mm walls."


def _bbox(x: float, y: float, z: float) -> dict:
    return {"bbox_mm": {"x": x, "y": y, "z": z}, "hole_count": 0}


def test_extracts_the_three_part_dimensions_a_prompt_states():
    expected = extract_expectations(ENCLOSURE)

    triples = [e for e in expected if e.kind == "bbox_triple"]
    assert len(triples) == 1
    assert triples[0].values_mm == (90.0, 60.0, 25.0)


def test_two_dimensional_feature_pairs_are_not_treated_as_a_part_size():
    """`60 x 40 mm` sizes a hinge leaf, not the whole printable part."""
    assert [e for e in extract_expectations(HINGE) if e.kind == "bbox_triple"] == []


def test_extracts_outer_diameter_and_ignores_a_bolt_circle():
    diameters = [e for e in extract_expectations(GEARBOX) if e.kind == "diameter"]

    assert [e.values_mm for e in diameters] == [(110.0,)]


def test_extracts_outside_diameter_from_a_holder_prompt():
    diameters = [e for e in extract_expectations(HOLDER) if e.kind == "diameter"]

    assert [e.values_mm for e in diameters] == [(55.0,)]


def test_a_part_twice_the_requested_length_fails():
    """hard-001 shipped 197 x 69 x 36 mm for a 90 x 60 x 25 mm board."""
    results = check_expectations(extract_expectations(ENCLOSURE), _bbox(197.2, 69.4, 35.8))

    failing = [r for r in results if r.status == "fail"]
    assert failing, "a part more than double the requested length must not pass"
    assert "197.2" in failing[0].detail and "90.0" in failing[0].detail


def test_a_part_inside_tolerance_passes_but_still_reports_its_drift():
    """hard-008 shipped a 61.6 mm diameter for a 55 mm request."""
    results = check_expectations(extract_expectations(HOLDER), _bbox(61.6, 61.6, 95.0))

    diameter = [r for r in results if r.expectation.kind == "diameter"][0]
    assert diameter.status == "pass"
    assert "+12.0%" in diameter.detail


def test_a_prompt_without_dimensions_yields_no_expectations():
    assert extract_expectations("Make a nice little box for my desk.") == ()


def test_a_rough_size_is_read_as_the_longest_side():
    expectations = extract_expectations("I need a spool that holds a tablet. About 23 mm across.")

    assert [item.kind for item in expectations] == ["longest_dimension"]
    assert expectations[0].values_mm == (23.0,)


def test_a_part_four_times_the_rough_size_is_a_miss():
    """The first paid pilot's 91.5 mm answer to a 21 mm request is exactly this case."""
    expectations = extract_expectations("About 21 mm across.")
    measured = {"bbox_mm": {"x": 91.5, "y": 30.0, "z": 40.0}}

    results = check_expectations(expectations, measured)

    assert [result.status for result in results] == ["fail"]


def test_a_part_that_encloses_something_is_not_a_miss():
    """A rough size is a gross-miss detector: 40% over because it must enclose something is fine."""
    expectations = extract_expectations("About 100 mm across.")
    measured = {"bbox_mm": {"x": 140.0, "y": 120.0, "z": 30.0}}

    assert [result.status for result in check_expectations(expectations, measured)] == ["pass"]


def test_a_measurement_without_a_bounding_box_is_unknown_not_a_failure():
    expectations = extract_expectations("About 100 mm across.")

    assert [result.status for result in check_expectations(expectations, {})] == ["unknown"]


def test_the_band_is_tight_enough_to_catch_the_observed_miss():
    """A 40 mm part answered 'about 22 mm across' and passed when the ceiling was 2.0x."""
    expectations = extract_expectations("About 22 mm across.")
    measured = {"bbox_mm": {"x": 40.0, "y": 36.0, "z": 24.0}}

    assert [result.status for result in check_expectations(expectations, measured)] == ["fail"]


def test_the_band_still_allows_a_part_that_has_to_enclose_something():
    expectations = extract_expectations("About 100 mm across.")
    measured = {"bbox_mm": {"x": 150.0, "y": 120.0, "z": 30.0}}

    assert [result.status for result in check_expectations(expectations, measured)] == ["pass"]


def test_a_revision_is_judged_against_the_size_it_asked_for():
    """'Same as before, but 15 mm taller' has a known answer: the model only had to add."""
    expectation = revised_expectation((120, 80, 55), "15 mm taller")
    unchanged = {"bbox_mm": {"x": 120.0, "y": 80.0, "z": 40.0}}
    taller = {"bbox_mm": {"x": 120.0, "y": 80.0, "z": 55.0}}

    assert check_expectations((expectation,), unchanged)[0].status == "fail"
    assert check_expectations((expectation,), taller)[0].status == "pass"
    assert "55.0 mm against 55.0 mm" in check_expectations((expectation,), taller)[0].detail


def test_a_hole_diameter_is_not_the_diameter_of_the_part():
    """`4 holes of 6 mm diameter` sizes the holes; demanding a 6 mm part is a different request."""
    prompt = "Make a block 40 x 25 x 4 mm with 4 holes of 6 mm diameter, 11 mm apart."

    diameters = [e for e in extract_expectations(prompt) if e.kind == "diameter"]

    assert diameters == []
    assert [e.values_mm for e in extract_expectations(prompt) if e.kind == "bbox_triple"] == [
        (40.0, 25.0, 4.0)
    ]


def test_hole_spacing_is_not_a_second_diameter():
    """`diameter 11 mm apart` read the pitch between holes as the part's own size."""
    prompt = "A block with 4 holes of 6 mm diameter 11 mm apart."

    assert [e for e in extract_expectations(prompt) if e.kind == "diameter"] == []


def test_an_outer_diameter_still_counts():
    prompt = "A gearbox cover with a 110 mm outer diameter, 12 mm tall."

    diameters = [e for e in extract_expectations(prompt) if e.kind == "diameter"]

    assert [e.values_mm for e in diameters] == [(110.0,)]


def test_a_unitless_triple_is_not_a_millimetre_envelope():
    """`2 x 3 x 4 grid` describes a layout, not a 2 mm part."""
    assert extract_expectations("Arrange a 2 x 3 x 4 grid of slots.") == ()


def test_a_two_millimetre_wall_is_not_satisfied_by_a_sheet_thinner_than_paper():
    """The lower bound subtracted a 3 mm allowance, so a 2 mm expectation accepted 0.01 mm."""
    expectation = extract_expectations("Make a plate 40 x 25 x 2 mm overall.")[0]

    thin = check_expectations((expectation,), _bbox(40.0, 25.0, 0.01))
    close = check_expectations((expectation,), _bbox(40.0, 25.0, 1.8))

    assert thin[0].status == "fail"
    assert close[0].status == "pass"


def test_a_zero_thickness_axis_is_a_failure_not_a_missing_measurement():
    expectation = extract_expectations("Make a plate 40 x 25 x 2 mm overall.")[0]

    result = check_expectations((expectation,), _bbox(40.0, 25.0, 0.0))

    assert result[0].status == "fail"
