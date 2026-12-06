import copy
import json
from functools import cache
from pathlib import Path

import pytest

from partcraft.checking import check_spec
from partcraft.executor import execute
from partcraft.specs import PartSpec

FIXTURES = Path(__file__).parent / "fixtures" / "good"


@cache
def execute_fixture(name: str) -> dict:
    outcome = execute((FIXTURES / name).read_text())
    assert outcome.ok, outcome.error
    assert outcome.measurement is not None
    return outcome.measurement


def part_spec(**changes) -> PartSpec:
    data = {
        "kind": "plate",
        "use_case": "",
        "units": "mm",
        "L": 40.0,
        "W": 25.0,
        "T": 4.0,
        "height": None,
        "arms": None,
        "holes": [],
        "cuts": [],
        "print": {
            "intent": False,
            "printer": "prusa_mk4_checked-in-profile",
            "material": "PLA",
            "bed": [250.0, 210.0, 210.0],
            "mating": None,
        },
        "notes": "",
        "missing": [],
    }
    data.update(changes)
    return PartSpec.from_dict(data)


def plate_spec(**changes) -> PartSpec:
    return part_spec(kind="plate", **changes)


def l_bracket_spec(*, height=34.0, **changes) -> PartSpec:
    return part_spec(kind="l_bracket", L=40.0, W=25.0, T=4.0, height=height, **changes)


def u_bracket_spec(*, L=30.0, gap=40.0, arm_height=30.0, thickness=4.0, **changes) -> PartSpec:
    return part_spec(
        kind="u_bracket",
        L=L,
        W=gap + 2 * thickness,
        T=4.0,
        arms={
            "present": True,
            "height": arm_height,
            "thickness": thickness,
            "gap": gap,
            "base": "bottom",
        },
        **changes,
    )


def anchored(face: str, offsets) -> dict:
    return {"face": face, "offset": list(offsets)}


def single_hole(*, d=5.0, anchor=None) -> dict:
    return {
        "d": d,
        "count": 1,
        "arrangement": "single",
        "anchor": anchor,
        "spacing": None,
        "direction": None,
    }


FOUR_HOLE_OFFSETS = ((-30.0, -18.0), (-30.0, 18.0), (30.0, -18.0), (30.0, 18.0))


def four_hole_pattern(*, d=5.0) -> list[dict]:
    return [
        single_hole(d=d, anchor=anchored("Z+", offsets)) for offsets in FOUR_HOLE_OFFSETS
    ]


def line_hole(*, d=4.0, count=2, spacing=24.0, direction="X", anchor=None) -> dict:
    return {
        "d": d,
        "count": count,
        "arrangement": "line",
        "anchor": anchor,
        "spacing": spacing,
        "direction": direction,
    }


def test_plate_fixture_without_holes_matches_spec():
    spec = plate_spec(L=40, W=25, T=4)
    result = check_spec(spec, execute_fixture("plate.py"))
    assert result.passed
    assert result.status == "pass"
    assert not result.unasserted


def test_block_fixture_matches_spec():
    spec = part_spec(kind="block", L=30, W=20, T=12)
    result = check_spec(spec, execute_fixture("block.py"))
    assert result.passed
    assert not result.unasserted


def test_wrong_bbox_fails():
    spec = plate_spec(L=100, W=25, T=4)
    result = check_spec(spec, execute_fixture("plate.py"))
    assert not result.passed
    assert any(
        check.name == "bbox_dimensions" and check.status == "fail"
        for check in result.checks
    )


def test_missing_measurement_fails_closed():
    result = check_spec(plate_spec(), None)
    assert result.status == "fail"
    assert not result.passed
    assert any(
        check.name == "measurement_present" and check.status == "fail"
        for check in result.checks
    )


def test_malformed_measurement_fails_closed():
    measurement = copy.deepcopy(execute_fixture("plate.py"))
    del measurement["bbox_mm"]
    result = check_spec(plate_spec(), measurement)
    assert result.status == "fail"
    assert any(
        check.name == "measurement_malformed" and check.status == "fail"
        for check in result.checks
    )


@pytest.mark.parametrize("key", ["units", "volume_mm3", "bbox_mm", "holes", "hole_count"])
def test_missing_measurement_keys_fail_closed(key):
    measurement = copy.deepcopy(execute_fixture("plate.py"))
    del measurement[key]
    result = check_spec(plate_spec(), measurement)
    assert result.status == "fail"
    assert any(
        check.name == "measurement_malformed" and check.status == "fail"
        for check in result.checks
    )


def test_non_dictionary_measurement_fails_closed():
    result = check_spec(plate_spec(), "not a measurement")
    assert result.status == "fail"
    assert any(
        check.name == "measurement_malformed" and check.status == "fail"
        for check in result.checks
    )


def test_non_unit_hole_axis_is_malformed():
    measurement = copy.deepcopy(execute_fixture("plate_two_holes.py"))
    measurement["holes"][0]["axis"] = [2.0, 0.0, 0.0]
    result = check_spec(plate_two_holes_spec(line_hole(anchor=None)), measurement)
    assert result.status == "fail"
    assert any(
        check.name == "measurement_malformed" and check.status == "fail"
        for check in result.checks
    )


def test_malformed_hole_entry_fails_closed():
    measurement = copy.deepcopy(execute_fixture("plate_two_holes.py"))
    del measurement["holes"][0]["radius"]
    result = check_spec(plate_two_holes_spec(line_hole(anchor=None)), measurement)
    assert result.status == "fail"
    assert any(
        check.name == "measurement_malformed" and check.status == "fail"
        for check in result.checks
    )


def measured_volume(volume_mm3: float) -> dict:
    measurement = copy.deepcopy(execute_fixture("plate.py"))
    measurement["volume_mm3"] = volume_mm3
    return measurement


def test_volume_at_positive_three_percent_boundary_passes():
    result = check_spec(plate_spec(), measured_volume(4120.0))
    assert result.status == "pass"
    assert any(
        check.name == "volume" and check.status == "pass" for check in result.checks
    )


def test_volume_just_past_positive_three_percent_boundary_fails():
    result = check_spec(plate_spec(), measured_volume(4120.01))
    assert result.status == "fail"
    assert any(
        check.name == "volume" and check.status == "fail" for check in result.checks
    )


def test_volume_at_negative_three_percent_boundary_passes():
    result = check_spec(plate_spec(), measured_volume(3880.0))
    assert result.status == "pass"


def test_volume_just_past_negative_three_percent_boundary_fails():
    result = check_spec(plate_spec(), measured_volume(3879.99))
    assert result.status == "fail"


def test_zero_volume_measurement_fails():
    result = check_spec(plate_spec(), measured_volume(0.0))
    assert result.status == "fail"
    assert any(
        check.name == "positive_volume" and check.status == "fail"
        for check in result.checks
    )


def test_volume_check_is_omitted_for_holed_spec():
    result = check_spec(
        plate_spec(L=80, W=50, T=4, holes=four_hole_pattern()),
        execute_fixture("plate_four_holes.py"),
    )
    assert "volume" not in {check.name for check in result.checks}


def test_volume_check_is_omitted_for_cut_spec():
    spec = plate_spec(
        cuts=[
            {
                "type": "pocket",
                "L": 10.0,
                "W": 5.0,
                "depth": 2.0,
                "anchor": None,
            }
        ]
    )
    result = check_spec(spec, execute_fixture("plate.py"))
    assert "volume" not in {check.name for check in result.checks}


def test_l_bracket_fixture_matches_spec():
    result = check_spec(l_bracket_spec(), execute_fixture("l_bracket.py"))
    assert result.passed
    assert not result.unasserted


def test_wrong_l_bracket_height_fails():
    result = check_spec(l_bracket_spec(height=30.0), execute_fixture("l_bracket.py"))
    assert result.status == "fail"
    assert any(
        check.name == "l_bracket_height" and check.status == "fail"
        for check in result.checks
    )


def test_u_bracket_fixture_matches_spec():
    result = check_spec(u_bracket_spec(), execute_fixture("u_bracket.py"))
    assert result.passed
    assert not result.unasserted


def test_wrong_u_bracket_gap_fails():
    result = check_spec(
        u_bracket_spec(gap=38.0, thickness=4.0), execute_fixture("u_bracket.py")
    )
    assert result.status == "fail"
    assert any(
        check.name == "u_bracket_gap" and check.status == "fail"
        for check in result.checks
    )


def test_u_bracket_accepts_arms_on_either_horizontal_axis():
    measurement = copy.deepcopy(execute_fixture("u_bracket.py"))
    bbox = measurement["bbox_mm"]
    bbox["x"], bbox["y"] = bbox["y"], bbox["x"]
    bbox["min"][0], bbox["min"][1] = bbox["min"][1], bbox["min"][0]
    bbox["max"][0], bbox["max"][1] = bbox["max"][1], bbox["max"][0]
    result = check_spec(u_bracket_spec(), measurement)
    assert result.passed


def measured_bbox_extent(axis: str, value: float) -> dict:
    measurement = copy.deepcopy(execute_fixture("plate.py"))
    measurement["bbox_mm"][axis] = value
    return measurement


def test_bbox_at_tolerance_boundary_passes():
    # Plate length 40 mm: max(0.5 mm, 1%) = 0.5 mm.
    result = check_spec(plate_spec(), measured_bbox_extent("x", 40.5))
    assert result.status == "pass"


def test_bbox_just_past_tolerance_boundary_fails():
    result = check_spec(plate_spec(), measured_bbox_extent("x", 40.51))
    assert result.status == "fail"
    assert any(
        check.name == "bbox_dimensions" and check.status == "fail"
        for check in result.checks
    )


def test_wrong_hole_count_fails():
    spec = plate_spec(
        L=50, W=30, T=4, holes=[single_hole(d=4.0, anchor=anchored("Z+", (0.0, 0.0)))]
    )
    result = check_spec(spec, execute_fixture("plate_two_holes.py"))
    assert result.status == "fail"
    assert any(
        check.name == "hole_count" and check.status == "fail" for check in result.checks
    )


def test_wrong_hole_diameter_fails():
    spec = plate_spec(L=80, W=50, T=4, holes=four_hole_pattern(d=4.5))
    result = check_spec(spec, execute_fixture("plate_four_holes.py"))
    assert result.status == "fail"
    assert any(
        check.name == "hole_diameter[0]" and check.status == "fail"
        for check in result.checks
    )


def test_wrong_hole_axis_fails():
    spec = plate_spec(
        L=50, W=30, T=4, holes=[single_hole(d=4.0, anchor=anchored("X+", (0.0, 2.0)))]
    )
    result = check_spec(spec, execute_fixture("plate_two_holes.py"))
    assert result.status == "fail"
    assert any(
        check.name == "hole_axis[0]" and check.status == "fail" for check in result.checks
    )


def test_oblique_hole_axis_fails():
    measurement = copy.deepcopy(execute_fixture("plate_two_holes.py"))
    measurement["holes"][0]["axis"] = [0.7071067811865476, 0.7071067811865476, 0.0]
    measurement["holes"][1]["radius"] = 3.0
    spec = plate_spec(
        L=50, W=30, T=4, holes=[single_hole(d=4.0, anchor=anchored("X+", (0.0, 2.0)))]
    )
    result = check_spec(spec, measurement)
    assert result.status == "fail"
    assert any(
        check.name == "hole_axis[0]" and check.status == "fail" for check in result.checks
    )


def plate_two_holes_spec(hole) -> PartSpec:
    return plate_spec(L=50, W=30, T=4, holes=[hole])


def test_wrong_line_spacing_fails():
    hole = line_hole(spacing=20.0, anchor=anchored("Z+", (0.0, 0.0)))
    result = check_spec(plate_two_holes_spec(hole), execute_fixture("plate_two_holes.py"))
    assert result.status == "fail"
    assert any(
        check.name == "hole_spacing[0]" and check.status == "fail"
        for check in result.checks
    )


def test_wrong_line_direction_fails():
    hole = line_hole(spacing=24.0, direction="Y", anchor=anchored("Z+", (0.0, 0.0)))
    result = check_spec(plate_two_holes_spec(hole), execute_fixture("plate_two_holes.py"))
    assert result.status == "fail"
    checks = {check.name: check for check in result.checks}
    assert checks["hole_line_direction[0]"].status == "fail"
    # Direction is still guarded by spacing even though the line checks are
    # separate facts.
    assert checks["hole_spacing[0]"].status == "fail"


def test_unanchored_line_asserts_direction_and_spacing():
    hole = line_hole(spacing=24.0, direction="X", anchor=None)
    result = check_spec(plate_two_holes_spec(hole), execute_fixture("plate_two_holes.py"))
    checks = {check.name: check for check in result.checks}
    assert checks["hole_line_direction[0]"].status == "pass"
    assert checks["hole_spacing[0]"].status == "pass"
    assert checks["hole_axis[0]"].status == "unasserted"
    assert "hole_axis[0]" in result.unasserted


def test_unanchored_line_direction_allows_depth_difference():
    measurement = copy.deepcopy(execute_fixture("plate_two_holes.py"))
    measurement["holes"][1]["center"] = [-12.0, 0.0, 3.0]
    hole = line_hole(d=4.0, count=2, spacing=24.0, direction="X", anchor=None)
    result = check_spec(plate_two_holes_spec(hole), measurement)
    checks = {check.name: check for check in result.checks}
    assert checks["hole_line_direction[0]"].status == "pass"
    # The centres do not advance along X, so spacing still guards the direction.
    assert checks["hole_spacing[0]"].status == "fail"


def test_ambiguous_unanchored_line_group_is_unasserted():
    hole = line_hole(d=5.0, spacing=60.0, direction="X", anchor=None)
    spec = plate_spec(L=80, W=50, T=4, holes=[hole])
    result = check_spec(spec, execute_fixture("plate_four_holes.py"))
    checks = {check.name: check for check in result.checks}
    assert checks["hole_count"].status == "fail"
    assert checks["hole_line_direction[0]"].status == "unasserted"
    assert checks["hole_spacing[0]"].status == "unasserted"
    assert {"hole_line_direction[0]", "hole_spacing[0]"} <= set(result.unasserted)


def test_plate_fixture_matches_spec():
    spec = plate_spec(L=80, W=50, T=4, holes=four_hole_pattern())
    result = check_spec(spec, execute_fixture("plate_four_holes.py"))
    assert result.passed
    assert not result.unasserted


def test_unanchored_position_is_unasserted_not_pass():
    spec = plate_spec(holes=[single_hole(anchor=None)])
    result = check_spec(spec, execute_fixture("plate.py"))
    assert "hole_position[0]" in result.unasserted
    assert not any(
        check.name == "hole_position[0]" and check.status == "pass"
        for check in result.checks
    )


def test_wrong_hole_position_fails():
    spec = part_spec(
        kind="block",
        L=40,
        W=30,
        T=12,
        holes=[single_hole(d=8.0, anchor=anchored("Z+", (5.0, 0.0)))],
    )
    result = check_spec(spec, execute_fixture("block_bore.py"))
    assert result.status == "fail"
    assert any(
        check.name == "hole_position[0]" and check.status == "fail"
        for check in result.checks
    )


@pytest.mark.parametrize(
    ("offset", "expected_status"),
    [((0.5, 0.0), "pass"), ((0.51, 0.0), "fail")],
)
def test_hole_position_tolerance_boundary(offset, expected_status):
    spec = part_spec(
        kind="block",
        L=40,
        W=30,
        T=12,
        holes=[single_hole(d=8.0, anchor=anchored("Z+", offset))],
    )
    result = check_spec(spec, execute_fixture("block_bore.py"))
    assert result.status == expected_status


@pytest.mark.parametrize(
    ("spacing", "expected_status"),
    [(24.5, "pass"), (24.51, "fail")],
)
def test_line_spacing_tolerance_boundary(spacing, expected_status):
    hole = line_hole(spacing=spacing, anchor=anchored("Z+", (0.0, 0.0)))
    result = check_spec(plate_two_holes_spec(hole), execute_fixture("plate_two_holes.py"))
    assert result.status == expected_status


def test_missing_anchor_reports_unasserted_status():
    spec = part_spec(
        kind="block", L=40, W=30, T=12, holes=[single_hole(d=8.0, anchor=None)]
    )
    result = check_spec(spec, execute_fixture("block_bore.py"))
    assert result.status == "unasserted"
    assert not result.passed
    assert {"hole_axis[0]", "hole_position[0]"} <= set(result.unasserted)


def test_unasserted_names_are_deduplicated_and_sorted():
    spec = plate_spec(
        L=50,
        W=30,
        T=4,
        holes=[
            single_hole(d=4.0, anchor=None),
            single_hole(d=4.0, anchor=None),
        ],
    )
    result = check_spec(spec, execute_fixture("plate_two_holes.py"))
    assert result.status == "unasserted"
    assert result.unasserted == (
        "hole_axis[0]",
        "hole_axis[1]",
        "hole_position[0]",
        "hole_position[1]",
    )


def test_servo_mount_fixture_matches_spec():
    spec = u_bracket_spec(
        L=60,
        holes=[
            line_hole(d=3.4, spacing=50.0, direction="Y", anchor=anchored("Z+", (0.0, 0.0))),
            single_hole(d=3.4, anchor=anchored("X+", (0.0, 20.0))),
        ],
    )
    result = check_spec(spec, execute_fixture("servo_mount.py"))
    assert result.passed
    assert not result.unasserted


def test_checks_follow_documented_order():
    result = check_spec(plate_spec(), execute_fixture("plate.py"))
    assert [check.name for check in result.checks] == [
        "measurement_present",
        "measurement_malformed",
        "solid_count",
        "valid",
        "watertight",
        "positive_volume",
        "volume",
        "bbox_x",
        "bbox_y",
        "bbox_z",
        "bbox_dimensions",
        "hole_count",
    ]


def test_per_hole_check_names_are_indexed_in_spec_order():
    spec = part_spec(
        kind="block",
        L=40,
        W=30,
        T=12,
        holes=[single_hole(d=8.0, anchor=anchored("Z+", (0.0, 0.0)))],
    )
    result = check_spec(spec, execute_fixture("block_bore.py"))
    assert [check.name for check in result.checks][-3:] == [
        "hole_diameter[0]",
        "hole_axis[0]",
        "hole_position[0]",
    ]


def test_per_hole_position_names_distinguish_pass_and_fail():
    spec = plate_spec(
        L=50,
        W=30,
        T=4,
        holes=[
            single_hole(d=4.0, anchor=anchored("Z+", (0.0, 0.0))),
            single_hole(d=4.0, anchor=anchored("Z+", (12.0, 0.0))),
        ],
    )
    result = check_spec(spec, execute_fixture("plate_two_holes.py"))
    positions = {
        check.name: check
        for check in result.checks
        if check.name.startswith("hole_position[")
    }
    assert set(positions) == {"hole_position[0]", "hole_position[1]"}
    assert positions["hole_position[0]"].status == "fail"
    assert positions["hole_position[1]"].status == "pass"
    assert result.status == "fail"
    assert result.passed is False


def test_line_position_checks_are_indexed_per_hole():
    hole = line_hole(
        d=4.0, count=2, spacing=24.0, direction="X", anchor=anchored("Z+", (0.0, 0.0))
    )
    result = check_spec(plate_two_holes_spec(hole), execute_fixture("plate_two_holes.py"))
    positions = {
        check.name: check
        for check in result.checks
        if check.name.startswith("hole_position[")
    }
    assert set(positions) == {"hole_position[0]", "hole_position[1]"}
    assert positions["hole_position[0]"].status == "pass"
    assert positions["hole_position[1]"].status == "pass"


def test_diameter_checks_consume_matches_in_spec_order():
    measurement = copy.deepcopy(execute_fixture("plate_four_holes.py"))
    measurement["holes"][0]["radius"] = 3.0
    spec = plate_spec(L=80, W=50, T=4, holes=four_hole_pattern())
    result = check_spec(spec, measurement)
    diameters = {
        check.name: check
        for check in result.checks
        if check.name.startswith("hole_diameter[")
    }
    assert any(check.status == "fail" for check in diameters.values())
    assert result.status == "fail"


def test_check_names_are_unique_for_multiple_holes_and_lines():
    spec = plate_spec(
        L=80,
        W=50,
        T=4,
        holes=[
            line_hole(
                d=5.0, spacing=60.0, direction="X", anchor=anchored("Z+", (0.0, -18.0))
            ),
            line_hole(
                d=5.0, spacing=60.0, direction="X", anchor=anchored("Z+", (0.0, 18.0))
            ),
        ],
    )
    result = check_spec(spec, execute_fixture("plate_four_holes.py"))
    names = [check.name for check in result.checks]
    assert len(names) == len(set(names))


def test_result_to_dict_is_json_serialisable():
    result = check_spec(
        plate_spec(L=80, W=50, T=4, holes=four_hole_pattern()),
        execute_fixture("plate_four_holes.py"),
    )
    payload = json.loads(json.dumps(result.to_dict()))
    assert payload["status"] == "pass"
    assert payload["passed"] is True
    assert payload["unasserted"] == []
    assert payload["checks"][0]["name"] == "measurement_present"
