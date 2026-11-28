from dataclasses import FrozenInstanceError

import pytest

from partcraft.specs import Anchor, ArmsSpec, CutSpec, HoleSpec, PartSpec, PrintSpec

SERVO_SPEC_DICT = {
    "kind": "u_bracket",
    "use_case": "mount a servo under a shelf",
    "units": "mm",
    "L": 60.0,
    "W": 48.0,
    "T": 4.0,
    "arms": {"present": True, "height": 30.0, "thickness": 4.0, "gap": 40.0, "base": "bottom"},
    "holes": [
        {"d": 3.4, "count": 2, "arrangement": "line",
         "anchor": {"face": "Z+", "offset": [0.0, 0.0]}, "spacing": 50.0},
        {"d": 3.4, "count": 1, "arrangement": "single",
         "anchor": {"face": "X+", "offset": [0.0, 20.0]}, "spacing": None},
    ],
    "cuts": [],
    "print": {"intent": True, "printer": "prusa_mk4_checked-in-profile",
              "material": "PLA", "bed": [250.0, 210.0, 210.0], "mating": None},
    "notes": "base mounting holes are 50 mm apart; one cross-arm hole through both arms",
    "missing": [],
}


def test_part_spec_json_round_trip():
    spec = PartSpec.from_dict(SERVO_SPEC_DICT)
    assert PartSpec.from_dict(spec.to_dict()) == spec
    assert spec.to_dict() == SERVO_SPEC_DICT


def test_non_u_bracket_rejects_arms():
    data = dict(SERVO_SPEC_DICT, kind="plate")
    with pytest.raises(ValueError):
        PartSpec.from_dict(data)


def test_invalid_dimensions_and_hole_arrangements_are_rejected():
    data = dict(SERVO_SPEC_DICT, T=0)
    with pytest.raises(ValueError):
        PartSpec.from_dict(data)

    data = dict(SERVO_SPEC_DICT, holes=[{
        "d": 3.4, "count": 2, "arrangement": "single",
        "anchor": None, "spacing": None,
    }])
    with pytest.raises(ValueError):
        PartSpec.from_dict(data)


def test_non_u_bracket_round_trips_null_arms():
    data = dict(SERVO_SPEC_DICT, kind="plate", arms=None)
    spec = PartSpec.from_dict(data)
    assert spec.arms is None
    assert spec.to_dict()["arms"] is None
    assert spec.to_dict() == data


@pytest.mark.parametrize("field", ["L", "W", "T"])
@pytest.mark.parametrize("value", [0, -1, float("nan"), float("inf")])
def test_part_dimensions_must_be_positive_and_finite(field, value):
    with pytest.raises(ValueError):
        PartSpec.from_dict(dict(SERVO_SPEC_DICT, **{field: value}))


@pytest.mark.parametrize(
    ("field", "value"),
    [("kind", "bracket"), ("units", "in")],
)
def test_part_kind_and_units_are_validated(field, value):
    with pytest.raises(ValueError):
        PartSpec.from_dict(dict(SERVO_SPEC_DICT, **{field: value}))


@pytest.mark.parametrize("present", [None, False])
def test_u_bracket_requires_present_arms(present):
    arms = dict(SERVO_SPEC_DICT["arms"], present=present)
    with pytest.raises(ValueError):
        PartSpec.from_dict(dict(SERVO_SPEC_DICT, arms=arms))


def test_u_bracket_rejects_missing_arms():
    with pytest.raises(ValueError):
        PartSpec.from_dict(dict(SERVO_SPEC_DICT, arms=None))


def test_arms_base_is_validated():
    arms = dict(SERVO_SPEC_DICT["arms"], base="front")
    with pytest.raises(ValueError):
        PartSpec.from_dict(dict(SERVO_SPEC_DICT, arms=arms))


@pytest.mark.parametrize(
    "changes",
    [
        {"count": 1},
        {"count": 0},
        {"spacing": 0},
        {"spacing": None},
        {"arrangement": "grid"},
    ],
)
def test_line_hole_arrangement_is_validated(changes):
    hole = dict(SERVO_SPEC_DICT["holes"][0], **changes)
    with pytest.raises(ValueError):
        PartSpec.from_dict(dict(SERVO_SPEC_DICT, holes=[hole]))


@pytest.mark.parametrize(
    "changes",
    [
        {"count": 2},
        {"count": 0},
        {"spacing": 10.0},
        {"arrangement": "grid"},
    ],
)
def test_single_hole_arrangement_is_validated(changes):
    hole = dict(SERVO_SPEC_DICT["holes"][1], **changes)
    with pytest.raises(ValueError):
        PartSpec.from_dict(dict(SERVO_SPEC_DICT, holes=[hole]))


@pytest.mark.parametrize("diameter", [0, -1, float("nan"), float("inf")])
def test_hole_diameter_must_be_positive_and_finite(diameter):
    hole = dict(SERVO_SPEC_DICT["holes"][1], d=diameter)
    with pytest.raises(ValueError):
        PartSpec.from_dict(dict(SERVO_SPEC_DICT, holes=[hole]))


def test_nullable_anchor_is_preserved():
    hole = dict(SERVO_SPEC_DICT["holes"][1], anchor=None)
    spec = PartSpec.from_dict(dict(SERVO_SPEC_DICT, holes=[hole]))
    assert spec.holes[0].anchor is None
    assert spec.to_dict()["holes"][0]["anchor"] is None


@pytest.mark.parametrize("face", ["X", "Z", "z+", ""])
def test_anchor_face_is_validated(face):
    anchor = {"face": face, "offset": [0.0, 0.0]}
    hole = dict(SERVO_SPEC_DICT["holes"][1], anchor=anchor)
    with pytest.raises(ValueError):
        PartSpec.from_dict(dict(SERVO_SPEC_DICT, holes=[hole]))


@pytest.mark.parametrize("offset", [[0.0], [0.0, 1.0, 2.0], [0.0, float("nan")]])
def test_anchor_offset_must_have_two_finite_coordinates(offset):
    anchor = {"face": "Y-", "offset": offset}
    hole = dict(SERVO_SPEC_DICT["holes"][1], anchor=anchor)
    with pytest.raises(ValueError):
        PartSpec.from_dict(dict(SERVO_SPEC_DICT, holes=[hole]))


def test_cut_contract_round_trip():
    cut = {
        "type": "slot",
        "L": 10.0,
        "W": 3.0,
        "depth": 2.0,
        "anchor": {"face": "Z-", "offset": [-5.0, 12.5]},
    }
    spec = PartSpec.from_dict(dict(SERVO_SPEC_DICT, cuts=[cut]))
    assert isinstance(spec.cuts[0], CutSpec)
    assert spec.to_dict()["cuts"] == [cut]


@pytest.mark.parametrize("field", ["L", "W", "depth"])
@pytest.mark.parametrize("value", [0, -1, float("nan"), float("inf")])
def test_cut_dimensions_must_be_positive_and_finite(field, value):
    cut = {"type": "rect", "L": 10.0, "W": 3.0, "depth": 2.0, "anchor": None}
    cut[field] = value
    with pytest.raises(ValueError):
        PartSpec.from_dict(dict(SERVO_SPEC_DICT, cuts=[cut]))


def test_cut_type_is_validated():
    cut = {"type": "circle", "L": 10.0, "W": 3.0, "depth": 2.0, "anchor": None}
    with pytest.raises(ValueError):
        PartSpec.from_dict(dict(SERVO_SPEC_DICT, cuts=[cut]))


def test_nested_specs_use_frozen_dataclasses():
    spec = PartSpec.from_dict(SERVO_SPEC_DICT)
    assert isinstance(spec.arms, ArmsSpec)
    assert isinstance(spec.holes[0], HoleSpec)
    assert isinstance(spec.holes[0].anchor, Anchor)
    assert isinstance(spec.print, PrintSpec)
    with pytest.raises(FrozenInstanceError):
        spec.T = 5.0
