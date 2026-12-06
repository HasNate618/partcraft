"""Cases built from sampled request specifications, and the numbers a pilot would report."""

from __future__ import annotations

import dataclasses
import json

import pytest

from partcraft.casebuilder import (
    build_case,
    build_cases,
    case_id_for,
    slots_for,
    tier_for,
    write_cases,
)
from partcraft.evaluation import load_cases, validate_cases
from partcraft.images import SLOT_KINDS
from partcraft.prompt_checks import extract_expectations
from partcraft.prompting import render_change, render_request
from partcraft.requests import BED_LIMIT_MM, sample_requests


def _specs(count: int = 300, seed: int = 601) -> list:
    return [spec for spec in sample_requests(count, seed=seed) if not spec.revision]


def test_a_case_carries_the_words_and_the_specification_it_came_from():
    spec = _specs()[0]
    case = build_case(spec)

    assert case.prompt == render_request(spec)
    assert case.request == spec
    assert case.spec is None
    assert case.assertable is False
    assert case.family == "open_ended"
    assert case.split == "train"


def test_a_case_id_is_content_addressed_so_a_resume_finds_it():
    spec = _specs()[0]

    assert case_id_for(spec, render_request(spec)) == build_case(spec).case_id
    other = _specs(count=400, seed=607)
    ids = {build_case(item).case_id for item in other}
    assert len(ids) == len(other)


def test_every_built_case_validates_as_a_curated_case():
    """The curated corpus lives in the train split, which the frozen bank must never contain."""
    cases = build_cases(_specs())

    validate_cases(cases, splits=("dev", "train"))


def test_a_built_case_still_validates_with_a_spec_only_rule():
    spec = _specs()[0]
    case = build_case(spec)

    with pytest.raises(ValueError, match="open-ended"):
        validate_cases(
            [
                type(case)(
                    case_id="bad-1",
                    split="train",
                    tier=1,
                    family="plate",
                    assertable=True,
                    spec=None,
                    prompt=case.prompt,
                    request=spec,
                )
            ],
            splits=("dev", "train"),
        )


def test_the_dimension_checker_reads_the_rendered_prompt():
    """A case is assertable only if something in the words can be checked against a measurement."""
    checked = 0
    for spec in _specs():
        if spec.dimensions is None:
            continue
        expectations = extract_expectations(build_case(spec).prompt)
        assert [item.kind for item in expectations] == ["bbox_triple"]
        checked += 1
    assert checked > 100


def test_a_mechanism_case_is_a_harder_tier_than_a_bracket():
    specs = _specs()
    mechanisms = [tier_for(spec) for spec in specs if spec.mechanism != "none"]
    plain = [
        tier_for(spec)
        for spec in specs
        if spec.mechanism == "none" and spec.assembly == "single"
    ]

    assert set(mechanisms) == {3}
    assert min(plain) == 1


def test_the_tier_spans_the_range_the_bank_documents():
    tiers = {tier_for(spec) for spec in _specs(1000, seed=613)}

    assert tiers <= {1, 2, 3}
    assert len(tiers) == 3


def test_every_sampled_request_becomes_a_case():
    specs = sample_requests(400, seed=617)

    assert len(build_cases(specs)) == len(specs)


def test_an_impossible_request_survives_into_the_case():
    specs = [
        spec
        for spec in sample_requests(1000, seed=619)
        if spec.impossible_kind == "exceeds_bed" and not spec.revision
    ]
    case = build_case(specs[0])

    assert case.request is not None and case.request.expects_refusal
    assert str(BED_LIMIT_MM) in case.prompt


def test_cases_round_trip_through_the_case_file(tmp_path):
    cases = build_cases(_specs(count=40))
    path = tmp_path / "pilot.jsonl"
    write_cases(path, cases)

    loaded = load_cases(path)

    assert len(loaded) == len(cases)
    for written, read in zip(cases, loaded, strict=True):
        assert read.case_id == written.case_id
        assert read.prompt == written.prompt
        assert read.tier == written.tier
        assert read.request == written.request


def test_a_case_file_is_one_json_object_per_line(tmp_path):
    cases = build_cases(_specs(count=20))
    path = tmp_path / "pilot.jsonl"
    write_cases(path, cases)

    lines = path.read_text().splitlines()

    assert len(lines) == len(cases)
    assert all(isinstance(json.loads(line), dict) for line in lines)


def test_a_case_that_asks_for_a_picture_describes_it():
    """An orphan placeholder asks for a picture nobody has said how to make."""
    cases = build_cases(_specs(1000, seed=631), images=True)
    slots = slots_for(cases)

    asked = [
        case
        for case in cases
        if case.request and case.request.slot_kind not in (None, "none")
    ]
    assert len(slots) == len(asked)
    assert len({slot.slot for slot in slots}) == len(slots)
    for slot in slots:
        assert slot.kind in SLOT_KINDS
        assert slot.description.strip()
        assert slot.case_id


def test_a_slot_is_named_for_the_request_that_asked_for_it():
    cases = [
        case
        for case in build_cases(_specs(1000, seed=641), images=True)
        if "{{image:" in case.prompt
    ]

    for case in cases[:20]:
        assert case.request is not None
        slot = slots_for((case,))[0]
        assert f"{{{{image:{slot.slot}}}}}" in case.prompt


def test_printability_is_a_metric_not_a_gate():
    """A right part that will not print is evidence about the printer; failing the case hides it."""
    case = build_case(_specs()[0])

    assert case.print_intent is False
    assert build_cases(_specs(count=20))[0].print_intent is False


def test_a_mechanism_case_gets_print_feedback_and_a_bracket_does_not():
    """A thread, a snap lip and a hinge web are the features the teacher was never told about."""
    specs = [spec for spec in _specs(1000, seed=811)]
    mechanisms = [build_case(spec) for spec in specs if spec.mechanism != "none"][:20]
    plain = [
        build_case(spec)
        for spec in specs
        if spec.mechanism == "none" and "3 mm minimum wall" not in spec.constraints
    ][:20]

    assert mechanisms and plain
    assert all(case.print_feedback for case in mechanisms)
    assert not any(case.print_feedback for case in plain)


def test_print_feedback_does_not_make_printing_a_gate():
    case = build_case([spec for spec in _specs() if spec.mechanism != "none"][0])

    assert case.print_feedback is True
    assert case.print_intent is False


def test_print_feedback_survives_the_case_file(tmp_path):
    cases = build_cases(_specs(200, seed=823))
    path = tmp_path / "cases.jsonl"
    write_cases(path, cases)

    loaded = load_cases(path)

    assert [case.print_feedback for case in loaded] == [case.print_feedback for case in cases]


def test_built_cases_carry_no_image_placeholder_by_default():
    """The teacher is text-only, so a case that claims a photo would teach modality neglect."""
    cases = build_cases(_specs(400, seed=911))
    with_slots = [
        case
        for case in cases
        if case.request and case.request.slot_kind not in (None, "none")
    ]

    assert with_slots
    assert all("{{image:" not in case.prompt for case in cases)
    assert slots_for(cases) == ()


def test_a_vision_run_keeps_its_slots():
    specs = [
        spec for spec in _specs(400, seed=919) if spec.slot_kind and spec.slot_kind != "none"
    ][:3]
    cases = build_cases(specs, images=True)

    assert all("{{image:" in case.prompt for case in cases)
    assert len(slots_for(cases)) == len(cases)


def test_a_revision_becomes_a_two_turn_case():
    """A revision is the core interaction, and one fabricated prompt is not the interaction."""
    specs = [spec for spec in sample_requests(400, seed=653) if spec.revision]

    assert specs
    cases = build_cases(specs)

    assert len(cases) == len(specs)
    for case, spec in zip(cases, specs, strict=True):
        assert case.followup == render_change(spec)
        stated = spec.change_mm if spec.dimensions is not None else spec.revised_rough_size
        assert str(stated) in case.followup
        assert case.prompt != case.followup
        assert case.request is spec


def test_a_revision_gets_its_own_case_id():
    """The base request and its revision must not share a checkpoint: different transcripts."""
    spec = next(spec for spec in sample_requests(400, seed=659) if spec.revision)
    base = build_case(dataclasses.replace(spec, revision=False, change=None, change_mm=None))
    revised = build_case(spec)

    assert base.case_id != revised.case_id


def test_a_two_turn_case_survives_a_round_trip_through_the_file(tmp_path):
    """A follow-up lost in the file would silently turn a revision back into a plain request."""
    specs = [spec for spec in sample_requests(200, seed=661) if spec.revision][:3]
    cases = build_cases(specs)
    path = tmp_path / "cases.jsonl"

    write_cases(path, cases)
    loaded = load_cases(path)

    assert [case.followup for case in loaded] == [case.followup for case in cases]
    assert all(case.followup and "Same as before" in case.followup for case in loaded)
