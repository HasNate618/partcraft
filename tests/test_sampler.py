import random

import pytest

from partcraft.sampler import sample_spec, sample_specs, servo_mount_spec
from partcraft.specs import PartSpec

SERVO_SPEC_DICT = {
    "kind": "u_bracket",
    "use_case": "mount a servo under a shelf",
    "units": "mm",
    "L": 60.0,
    "W": 48.0,
    "T": 4.0,
    "height": None,
    "arms": {
        "present": True,
        "height": 30.0,
        "thickness": 4.0,
        "gap": 40.0,
        "base": "bottom",
    },
    "holes": [
        {
            "d": 3.4,
            "count": 2,
            "arrangement": "line",
            "anchor": {"face": "Z+", "offset": [0.0, 0.0]},
            "spacing": 50.0,
            "direction": "Y",
        },
        {
            "d": 3.4,
            "count": 1,
            "arrangement": "single",
            "anchor": {"face": "X+", "offset": [0.0, 20.0]},
            "spacing": None,
            "direction": None,
        },
    ],
    "cuts": [],
    "print": {
        "intent": True,
        "printer": "prusa_mk4_checked-in-profile",
        "material": "PLA",
        "bed": [250.0, 210.0, 210.0],
        "mating": None,
    },
    "notes": "base mounting holes are 50 mm apart; one cross-arm hole through both arms",
    "missing": [],
}


def test_sampling_is_seed_reproducible():
    assert sample_specs(12, seed=17) == sample_specs(12, seed=17)


def test_sampler_cycles_all_four_families_in_order():
    specs = sample_specs(10, seed=23)
    assert [spec.kind for spec in specs] == [
        "plate",
        "block",
        "l_bracket",
        "u_bracket",
        "plate",
        "block",
        "l_bracket",
        "u_bracket",
        "plate",
        "block",
    ]


def test_sampler_covers_all_four_families():
    specs = sample_specs(40, seed=23)
    assert {spec.kind for spec in specs} == {"plate", "block", "l_bracket", "u_bracket"}


def test_u_bracket_width_is_derived_from_gap_and_thickness():
    spec = servo_mount_spec()
    assert spec.W == 48
    assert spec.arms.gap == 40
    assert spec.arms.thickness == 4


def test_servo_mount_spec_matches_canonical_dictionary_exactly():
    assert servo_mount_spec().to_dict() == SERVO_SPEC_DICT
    assert servo_mount_spec() == PartSpec.from_dict(SERVO_SPEC_DICT)


def test_sample_specs_honors_explicit_kind_and_empty_count():
    specs = sample_specs(5, seed=7, kind="u_bracket")
    assert len(specs) == 5
    assert {spec.kind for spec in specs} == {"u_bracket"}
    assert sample_specs(0, seed=7) == []


def test_sample_specs_rejects_negative_count_and_unsupported_kind():
    with pytest.raises(ValueError):
        sample_specs(-1, seed=7)
    with pytest.raises(ValueError):
        sample_specs(2, seed=7, kind="bracket")
    with pytest.raises(ValueError):
        sample_specs(0, seed=7, kind="bracket")


def test_sample_spec_rejects_unsupported_explicit_kind():
    with pytest.raises(ValueError):
        sample_spec(random.Random(1), kind="bracket")


def test_sample_spec_preserves_explicit_use_case():
    spec = sample_spec(random.Random(1), kind="plate", use_case="calibration plate")
    assert spec.use_case == "calibration plate"


@pytest.mark.parametrize(
    ("kind", "ranges"),
    [
        ("plate", {"L": (20, 100), "W": (15, 80), "T": (2, 8)}),
        ("block", {"L": (20, 100), "W": (15, 80), "T": (2, 8)}),
        ("l_bracket", {"L": (25, 100), "W": (20, 80), "T": (3, 8)}),
    ],
)
def test_sampled_dimensions_stay_in_controller_ranges(kind, ranges):
    specs = [sample_spec(random.Random(seed), kind=kind) for seed in range(100)]
    for spec in specs:
        for field, (minimum, maximum) in ranges.items():
            value = getattr(spec, field)
            assert isinstance(value, int)
            assert minimum <= value <= maximum


def test_sampled_u_bracket_uses_controller_ranges_and_derived_width():
    specs = [sample_spec(random.Random(seed), kind="u_bracket") for seed in range(100)]
    for spec in specs:
        assert 40 <= spec.L <= 120
        assert 3 <= spec.T <= 8
        assert 20 <= spec.arms.gap <= 60
        assert 3 <= spec.arms.thickness <= 6
        assert 20 <= spec.arms.height <= 60
        assert spec.arms.base == "bottom"
        assert spec.W == spec.arms.gap + 2 * spec.arms.thickness


def test_sampled_l_brackets_have_controller_height_range():
    specs = [sample_spec(random.Random(seed), kind="l_bracket") for seed in range(100)]
    for spec in specs:
        assert isinstance(spec.height, int)
        assert 20 <= spec.height <= 80


def test_non_l_bracket_samples_have_no_overall_height():
    for spec in sample_specs(24, seed=11):
        if spec.kind == "l_bracket":
            assert spec.height is not None
        else:
            assert spec.height is None


@pytest.mark.parametrize(
    ("kind", "direction"),
    [("plate", "X"), ("block", "X"), ("u_bracket", "Y")],
)
def test_sampled_line_holes_record_controller_direction(kind, direction):
    lines = [
        hole
        for seed in range(100)
        for hole in sample_spec(random.Random(seed), kind=kind).holes
        if hole.arrangement == "line"
    ]
    assert lines
    assert {hole.direction for hole in lines} == {direction}


def test_sampled_single_holes_have_no_direction():
    singles = [
        hole
        for seed in range(100)
        for hole in sample_spec(random.Random(seed), kind="plate").holes
        if hole.arrangement == "single"
    ]
    assert singles
    assert {hole.direction for hole in singles} == {None}


def test_every_sample_has_offline_print_defaults():
    for spec in sample_specs(24, seed=11):
        assert spec.units == "mm"
        assert spec.print.intent is True
        assert spec.print.printer == "prusa_mk4_checked-in-profile"
        assert spec.print.material == "PLA"
        assert spec.print.bed == [250.0, 210.0, 210.0]
        assert spec.print.mating is None
        assert spec.cuts == []
        assert spec.notes == ""
        assert spec.missing == []
        assert isinstance(spec.to_dict(), dict)


def test_sampled_hole_sets_are_valid_and_fit_the_part():
    arrangements = set()
    diameters = set()
    anchored = False
    for seed in range(200):
        spec = sample_spec(random.Random(seed), kind="plate")
        for hole in spec.holes:
            arrangements.add(hole.arrangement)
            diameters.add(hole.d)
            assert hole.d in {2.5, 3.0, 3.4, 4.0, 5.0, 6.0}
            if hole.arrangement == "single":
                assert hole.count == 1
                assert hole.spacing is None
                assert hole.direction is None
            else:
                assert 2 <= hole.count <= 4
                assert hole.direction == "X"
                assert hole.d <= hole.spacing
                extent = (hole.count - 1) * hole.spacing + hole.d
                assert extent <= spec.L
            if hole.anchor is not None:
                anchored = True
                assert hole.anchor.face == "Z+"
                assert hole.anchor.offset == [0.0, 0.0]
    assert arrangements == {"single", "line"}
    assert len(diameters) > 1
    assert anchored


def test_sampler_can_produce_empty_hole_sets():
    assert any(not spec.holes for spec in sample_specs(40, seed=3))
