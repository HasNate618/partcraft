"""Tests for sampling open-ended requests from the taxonomy axes."""

from __future__ import annotations

from partcraft.requests import (
    ANCHOR_FLOOR_MM,
    ANCHORED_ACTIONS,
    CONSTRAINTS,
    CONTAINING_ARCHETYPES,
    FIT_CLEARANCE_MM,
    LID_AND_BODY_OBJECTS,
    MATERIAL_WEIGHTS,
    MECHANISM_OBJECTS,
    MECHANISM_SHARE,
    OBJECT_ACTIONS,
    REVISION_CHANGES,
    REVISION_SHARE,
    SIZE_CLASSES,
    SPANNING_ACTIONS,
    SPECIFICITY_WEIGHTS,
    RequestSpec,
    coverage,
    sample_requests,
    sample_target,
    size_class_of,
    target_is_flat,
    target_millimetres,
    target_template,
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
        vocabulary = {target_template(item) for item in targets_for(spec.action, spec.object)}
        assert target_template(spec.target) in vocabulary, spec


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
        if spec.expects_refusal:
            continue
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


def test_only_a_full_request_states_dimensions():
    for spec in sample_requests(300, seed=53):
        if spec.specificity == "full":
            assert spec.dimensions is not None
            assert spec.rough_size is None
        elif spec.specificity == "partial":
            assert spec.dimensions is None
            assert spec.rough_size is not None
        else:
            assert spec.dimensions is None
            assert spec.rough_size is None


def test_stated_dimensions_descend_and_match_their_size_class():
    for spec in sample_requests(300, seed=59):
        if spec.dimensions is None:
            continue
        assert spec.dimensions == tuple(sorted(spec.dimensions, reverse=True)), spec
        assert size_class_of(spec.dimensions[0]) == spec.size_class, spec


def test_a_part_that_fits_something_is_sized_by_it():
    """A 145 mm tray asked to divide a 120 mm bin is a request that cannot be met."""
    checked = 0
    for spec in sample_requests(300, seed=101):
        if spec.expects_refusal:
            continue
        target_mm = target_millimetres(spec.target)
        if spec.dimensions is None or target_mm is None:
            continue
        if spec.action not in ANCHORED_ACTIONS:
            continue
        checked += 1
        longest = spec.dimensions[0]
        anchor = max(target_mm, ANCHOR_FLOOR_MM)
        assert anchor * 0.8 <= longest <= anchor * 1.2, spec
    assert checked > 50


def test_scale_varies_instead_of_clustering_on_one_default():
    specs = sample_requests(300, seed=61)
    lengths = {spec.dimensions[0] for spec in specs if spec.dimensions is not None}

    assert len(lengths) > 20
    assert max(lengths) > 250
    assert min(lengths) < 60


def test_assemblies_appear_and_lid_and_body_stays_on_a_box():
    specs = sample_requests(400, seed=67)
    kinds = {spec.assembly for spec in specs}

    assert kinds == {"single", "mated_pair", "lid_and_body"}
    for spec in specs:
        if spec.assembly == "lid_and_body":
            assert spec.object in LID_AND_BODY_OBJECTS, spec


def test_the_assembly_mix_is_the_declared_mix():
    """An undirected draw realised 1.8% lid-and-body against a declared 10%."""
    from partcraft.requests import ASSEMBLY_WEIGHTS

    counts = coverage(sample_requests(1000, seed=71))["assemblies"]

    for name, weight in ASSEMBLY_WEIGHTS.items():
        assert abs(counts[name] / 1000 - weight) < 0.02, (name, counts)


def test_coverage_reports_counts_it_can_be_compared_against():
    counts = coverage(sample_requests(300, seed=73))

    assert set(counts["assemblies"]) == {"single", "mated_pair", "lid_and_body"}
    assert set(counts["materials"]) == set(MATERIAL_WEIGHTS)
    assert set(counts["size_classes"]) == set(SIZE_CLASSES)


def test_a_part_that_spans_something_is_never_smaller_than_it():
    """A lid for a 70 mm jar cannot be 60 mm across."""
    from partcraft.requests import SPANNING_ACTIONS

    for spec in sample_requests(400, seed=79):
        if spec.expects_refusal:
            continue
        if spec.dimensions is None or spec.action not in SPANNING_ACTIONS:
            continue
        target_mm = target_millimetres(spec.target)
        if target_mm is None:
            continue
        assert spec.dimensions[0] >= max(target_mm, ANCHOR_FLOOR_MM), spec


def test_the_sample_scales_further_than_the_first_cell_table():
    """The corpus target is thousands of requests, not hundreds."""
    specs = sample_requests(2000, seed=83)

    assert len({spec.key for spec in specs}) == 2000


def test_a_mechanism_states_what_it_must_survive():
    for spec in sample_requests(300, seed=73):
        if spec.mechanism != "none":
            assert spec.requirement, spec
        else:
            assert spec.requirement is None


def test_a_revision_names_the_change_it_asks_for():
    """'Make it taller' was only a flag: 161 of 1,000 requests could not be put into words."""
    revisions = [spec for spec in sample_requests(1000, seed=31) if spec.revision]

    assert revisions
    for spec in revisions:
        assert spec.change in REVISION_CHANGES, spec
        assert spec.change_mm is not None and spec.change_mm > 0, spec


def test_a_revision_keeps_the_sizes_it_started_from():
    revisions = [
        spec
        for spec in sample_requests(1000, seed=37)
        if spec.revision and spec.dimensions is not None
    ]

    assert revisions
    for spec in revisions:
        assert spec.revised_dimensions != spec.dimensions
        assert all(value >= 4 for value in spec.revised_dimensions), spec


def test_a_revision_changes_the_axis_its_words_name():
    spec = RequestSpec(
        object="tray",
        action="holds",
        target="a 30 mm copper pipe",
        specificity="full",
        mechanism="none",
        constraints=(),
        flavour=False,
        dimensions=(120, 80, 40),
        revision=True,
        change="shorter",
        change_mm=10,
    )

    assert spec.revised_dimensions == (120, 80, 30)


def test_a_revision_of_an_unsized_request_states_a_rough_size_to_beat():
    """A partial request states only 'about 100 mm across', so the change has to carry a number."""
    spec = RequestSpec(
        object="tray",
        action="holds",
        target="a 30 mm copper pipe",
        specificity="partial",
        mechanism="none",
        constraints=(),
        flavour=False,
        rough_size=100,
        revision=True,
        change="longer",
        change_mm=20,
    )

    assert spec.revised_dimensions is None
    assert spec.revised_rough_size == 120


def test_some_requests_are_revisions_of_the_previous_answer():
    counts = coverage(sample_requests(400, seed=79))

    assert abs(counts["revisions"] / counts["total"] - REVISION_SHARE) < 0.06


def test_material_varies_and_includes_a_flexible_one():
    specs = sample_requests(300, seed=83)

    assert {spec.material for spec in specs} == set(MATERIAL_WEIGHTS)
    assert any(spec.material == "TPU" for spec in specs)


def test_an_object_never_carries_a_constraint_it_cannot_meet():
    from partcraft.requests import OBJECT_EXCLUDED_CONSTRAINTS

    for spec in sample_requests(400, seed=89):
        banned = OBJECT_EXCLUDED_CONSTRAINTS.get(spec.object, ())
        assert not set(spec.constraints) & set(banned), spec


def test_printing_in_place_needs_something_that_moves():
    for spec in sample_requests(400, seed=97):
        if "prints in place" in spec.constraints:
            assert spec.mechanism != "none", spec


def test_an_object_is_only_sampled_at_a_scale_it_exists_at():
    from partcraft.requests import OBJECT_SIZE_CLASSES

    for spec in sample_requests(400, seed=103):
        # An impossible request may be impossible because it is out of scale for its object;
        # that is the defect it is there to have.
        if spec.expects_refusal:
            continue
        allowed = OBJECT_SIZE_CLASSES.get(spec.object)
        if allowed is None:
            continue
        # A part anchored to something it must span follows that thing, even if the object
        # would normally be smaller: a cover for a 400 mm drawer front is 400 mm wide.
        anchored = spec.action in ANCHORED_ACTIONS and target_millimetres(spec.target) is not None
        if anchored and spec.specificity == "full":
            continue
        assert spec.size_class in allowed, spec


def test_a_knob_is_never_sized_for_a_drawer():
    knobs = [spec for spec in sample_requests(200, seed=107) if spec.object == "knob"]

    assert knobs
    assert all(spec.size_class == "pocket" for spec in knobs)


def test_the_object_table_reaches_fifty_four():
    from partcraft.requests import OBJECT_ACTIONS

    assert len(OBJECT_ACTIONS) == 54


def test_sizes_are_continuous_rather_than_stepped():
    """A grid of 5 mm made every part a round number and the corpus repeat itself."""
    specs = sample_requests(1000, seed=211)
    longest = [spec.dimensions[0] for spec in specs if spec.dimensions is not None]

    assert len(set(longest)) > 150
    assert sum(1 for value in longest if value % 5 == 0) < len(longest) * 0.3


def test_proportions_follow_the_object_rather_than_one_default():
    """A panel is flat and a closed vessel is tall; a single ratio table made both wrong."""
    from partcraft.archetypes import classify_object

    specs = sample_requests(1000, seed=223)
    panels = [spec for spec in specs if spec.dimensions and classify_object(spec.object) == "panel"]
    vessels = [
        spec
        for spec in specs
        if spec.dimensions and classify_object(spec.object) == "vessel_closed"
    ]

    assert panels and vessels
    floor = [
        spec
        for spec in panels
        if spec.mechanism != "none" or "3 mm minimum wall" in spec.constraints
    ]
    # A cap with a snap arm is thicker than its proportions want, and the floor wins.
    for spec in panels:
        if spec in floor:
            continue
        longest, middle, shortest = spec.dimensions
        assert shortest / middle <= 0.25, spec
    for spec in vessels:
        longest, middle, shortest = spec.dimensions
        if target_millimetres(spec.target) is not None:
            # A part that has to clear its target is as wide as the target plus clearance, which is
            # wider than the archetype's proportions want. The fit wins, as the floor does.
            required = max(target_millimetres(spec.target), ANCHOR_FLOOR_MM) + 2 * FIT_CLEARANCE_MM
            if middle >= min(required, longest) - 1:
                continue
        assert middle / longest <= 0.9, spec


def test_impossible_requests_appear_at_the_declared_share():
    from partcraft.requests import IMPOSSIBLE_SHARE

    counts = coverage(sample_requests(1000, seed=227))

    assert abs(counts["impossible"] / counts["total"] - IMPOSSIBLE_SHARE) < 0.02
    assert set(counts["impossible_kinds"]) == {"contradictory", "exceeds_bed"}
    assert all(counts["impossible_kinds"][kind] > 0 for kind in counts["impossible_kinds"])


def test_an_impossible_request_breaks_exactly_one_thing():
    from partcraft.requests import BED_LIMIT_MM, CONTRADICTORY_CONSTRAINTS

    for spec in sample_requests(1000, seed=229):
        if not spec.expects_refusal:
            continue
        if spec.impossible_kind == "contradictory":
            # The contradiction is the defect and the only one: size follows the target as usual.
            assert spec.constraints == CONTRADICTORY_CONSTRAINTS, spec
        else:
            assert spec.impossible_kind == "exceeds_bed", spec
            size = spec.dimensions[0] if spec.dimensions else spec.rough_size
            assert size is not None and size > BED_LIMIT_MM, spec


def test_a_feasible_request_is_not_made_impossible_by_its_own_size():
    """An anchored divider is legitimately longer than the bed; an unanchored part is not."""
    from partcraft.requests import ANCHORED_ACTIONS, BED_LIMIT_MM

    for spec in sample_requests(1000, seed=233):
        if spec.expects_refusal or spec.dimensions is None:
            continue
        anchored = spec.action in ANCHORED_ACTIONS and target_millimetres(spec.target) is not None
        if anchored:
            continue
        assert spec.dimensions[0] <= BED_LIMIT_MM, spec


def test_a_request_never_asks_for_a_thickness_its_own_constraints_forbid():
    """A 2 mm cap with a 3 mm wall and a snap arm is a contradiction, not a hard request."""
    from partcraft.requests import MECHANISM_FLOOR_MM, PRINT_FLOOR_MM, WALL_FLOOR_MM

    for spec in sample_requests(1000, seed=251):
        if spec.dimensions is None or spec.expects_refusal:
            continue
        thinnest = min(spec.dimensions)
        assert thinnest >= PRINT_FLOOR_MM, spec
        if spec.mechanism != "none":
            assert thinnest >= MECHANISM_FLOOR_MM, spec
        if "3 mm minimum wall" in spec.constraints:
            assert thinnest >= WALL_FLOOR_MM, spec


def test_the_floor_wins_over_the_proportions_without_breaking_their_order():
    specs = [
        spec
        for spec in sample_requests(1000, seed=257)
        if spec.dimensions is not None and spec.mechanism != "none"
    ]

    assert specs
    for spec in specs:
        longest, middle, shortest = spec.dimensions
        assert longest >= middle >= shortest >= 4, spec


def test_a_target_size_varies_so_a_phrase_does_not_repeat_a_hundred_times():
    import random

    sizes = {
        sample_target(random.Random(seed), "holds", "spool")
        for seed in range(400)
    }

    assert len(sizes) > 40


def test_a_product_size_pair_is_left_alone():
    """'a 100 x 70 mm phone' is one product; rescaling half of it invents a phone."""
    import random

    drawn = {sample_target(random.Random(seed), "holds", "cradle") for seed in range(400)}

    assert "a 100 x 70 mm phone" in drawn
    assert not any("100 x" in phrase and "70 mm" not in phrase for phrase in drawn)


def test_a_bare_request_is_never_a_revision():
    """A request that states no size has nothing for 'make it taller' to refer to."""
    revisions = [spec for spec in sample_requests(1000, seed=41) if spec.revision]

    assert revisions
    assert all(spec.specificity != "bare" for spec in revisions)
    assert all(
        spec.dimensions is not None or spec.rough_size is not None for spec in revisions
    )


def test_a_container_is_big_enough_to_contain_what_it_is_for():
    """A housing that covers a 19 mm tube cannot be 12 mm across; a teacher refused exactly that."""
    from partcraft.archetypes import classify_object

    spanning = [
        spec
        for spec in sample_requests(2000, seed=43)
        if spec.dimensions is not None
        and spec.action in SPANNING_ACTIONS
        and classify_object(spec.object) in CONTAINING_ARCHETYPES
        and not target_is_flat(spec.target)
    ]

    assert spanning
    for spec in spanning:
        anchor = max(target_millimetres(spec.target) or 0, ANCHOR_FLOOR_MM)
        required = anchor + 2 * FIT_CLEARANCE_MM
        assert spec.dimensions[0] >= required, spec
        assert spec.dimensions[1] >= min(required, spec.dimensions[0]), spec


def test_a_living_hinge_is_never_also_asked_to_come_apart():
    """One continuous piece that also separates is not a hard request, it is two parts."""
    hinges = [spec for spec in sample_requests(2000, seed=47) if spec.mechanism == "living hinge"]

    assert hinges
    assert all("must come apart again" not in spec.constraints for spec in hinges)


def test_a_part_that_must_span_its_target_is_never_smaller_than_it():
    """A cap that covers a 193 mm pot cannot be 164 mm across.

    The full-specificity branch always knew this; the partial branch drew every rough size from
    0.85x the target, so every "covers a 193 mm pot ... about 164 mm across" in the eval bank was
    an unwinnable case counting against the model.
    """
    from partcraft.requests import (
        ANCHORED_ACTIONS,
        SPANNING_ACTIONS,
        sample_requests,
        target_millimetres,
    )

    offenders = []
    for spec in sample_requests(4000, seed=11):
        if spec.action not in SPANNING_ACTIONS or spec.action not in ANCHORED_ACTIONS:
            continue
        anchor = target_millimetres(spec.target)
        if anchor is None:
            continue
        size = spec.rough_size if spec.rough_size is not None else (
            spec.dimensions[0] if spec.dimensions else None
        )
        if size is not None and size < max(anchor, 20):
            offenders.append((spec.object, spec.action, spec.target, size, anchor))
    assert offenders == [], offenders[:5]


def test_streaming_reassembles_tool_call_fragments(monkeypatch):
    """A streamed tool-calling turn used to come back with no calls, reading as a text answer."""
    import json as _json
    import urllib.request

    from partcraft.teacher import TeacherClient, TeacherConfig

    events = [
        {"choices": [{"delta": {"tool_calls": [
            {"index": 0, "id": "c1", "function": {"name": "build", "arguments": ""}}
        ]}, "finish_reason": None}]},
        {"choices": [{"delta": {"tool_calls": [
            {"index": 0, "function": {"arguments": '{"program": "res'}}
        ]}, "finish_reason": None}]},
        {"choices": [{"delta": {"tool_calls": [
            {"index": 0, "function": {"arguments": 'ult = 1"}'}}
        ]}, "finish_reason": "tool_calls"}]},
    ]
    body = "".join(f"data: {_json.dumps(event)}\n\n" for event in events) + "data: [DONE]\n\n"

    class Stream:
        headers = {"Content-Type": "text/event-stream"}

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def __iter__(self):
            return iter([line.encode() for line in body.splitlines(keepends=True)])

    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: Stream())
    client = TeacherClient(TeacherConfig(endpoint="http://x", model="m", stream=True))

    reply = client.chat([{"role": "user", "content": "hi"}], tools=[])

    assert reply.tool_calls is not None
    assert reply.tool_calls[0]["function"]["name"] == "build"
    assert _json.loads(reply.tool_calls[0]["function"]["arguments"]) == {"program": "result = 1"}
