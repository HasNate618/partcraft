"""Tests for sampling open-ended requests from the taxonomy axes."""

from __future__ import annotations

from partcraft.requests import (
    CONSTRAINTS,
    MECHANISM_OBJECTS,
    MECHANISM_SHARE,
    OBJECT_ACTIONS,
    SPECIFICITY_WEIGHTS,
    coverage,
    sample_requests,
    targets_for,
)


def test_the_same_seed_produces_the_same_requests():
    assert sample_requests(20, seed=7) == sample_requests(20, seed=7)


def test_a_different_seed_produces_different_requests():
    assert sample_requests(20, seed=7) != sample_requests(20, seed=8)


def test_requests_are_distinct_on_the_axes_that_define_a_cell():
    specs = sample_requests(120, seed=11)

    keys = [spec.key for spec in specs]

    assert len(keys) == len(set(keys))


def test_the_mechanism_share_is_met_by_construction_not_by_luck():
    specs = sample_requests(200, seed=3)

    with_mechanism = sum(1 for spec in specs if spec.mechanism != "none")

    assert with_mechanism == round(200 * MECHANISM_SHARE)


def test_every_mechanism_cell_is_a_real_mechanism():
    mechanisms = {spec.mechanism for spec in sample_requests(200, seed=3)} - {"none"}

    assert mechanisms <= set(MECHANISM_OBJECTS)


def test_an_object_only_performs_actions_it_can_plausibly_perform():
    """Drawing the axes independently produced "a hook that joins a 27 inch monitor"."""
    for spec in sample_requests(300, seed=31):
        assert spec.action in OBJECT_ACTIONS[spec.object], spec


def test_a_target_is_one_the_action_can_act_on():
    for spec in sample_requests(300, seed=37):
        assert spec.target in targets_for(spec.action, spec.object), spec


def test_a_mechanism_never_carries_a_contradictory_constraint():
    from partcraft.requests import MECHANISM_EXCLUDED_CONSTRAINTS

    for spec in sample_requests(400, seed=43):
        banned = MECHANISM_EXCLUDED_CONSTRAINTS.get(spec.mechanism, ())
        assert not set(spec.constraints) & set(banned), spec


def test_a_hinge_is_asked_to_hinge_a_lid_not_a_parts_bin():
    hinges = [spec for spec in sample_requests(400, seed=47) if spec.object == "hinge"]

    assert hinges
    assert all("lid" in spec.target or "door" in spec.target for spec in hinges)


def test_a_mechanism_only_appears_on_an_object_it_belongs_to():
    for spec in sample_requests(300, seed=41):
        if spec.mechanism != "none":
            assert spec.object in MECHANISM_OBJECTS[spec.mechanism], spec


def test_the_specificity_mix_tracks_the_declared_weights():
    counts = coverage(sample_requests(400, seed=5))

    for level in ("full", "partial", "bare"):
        share = counts[level] / counts["total"]
        assert abs(share - SPECIFICITY_WEIGHTS[level]) < 0.06, level


def test_an_understated_request_still_carries_one_hard_requirement():
    """Bare and partial requests must have something the harness can be wrong about."""
    for spec in sample_requests(200, seed=13):
        if spec.specificity in ("partial", "bare"):
            assert len(spec.constraints) == 1
            assert spec.constraints[0] in CONSTRAINTS


def test_a_full_request_states_more_than_one_constraint_sometimes():
    full = [spec for spec in sample_requests(300, seed=17) if spec.specificity == "full"]

    assert any(len(spec.constraints) == 2 for spec in full)


def test_images_appear_on_roughly_a_third_of_requests():
    counts = coverage(sample_requests(300, seed=19))

    assert 0.25 <= counts["with_image"] / counts["total"] <= 0.45


def test_objects_vary_rather_than_collapsing_to_one():
    specs = sample_requests(200, seed=23)

    assert len({spec.object for spec in specs}) > len(OBJECT_ACTIONS) // 2


def test_every_mechanism_class_appears_in_a_large_sample():
    """A mechanism the corpus never says means a class of part the model never learns."""
    seen = {spec.mechanism for spec in sample_requests(400, seed=29)} - {"none"}

    assert seen == set(MECHANISM_OBJECTS)
