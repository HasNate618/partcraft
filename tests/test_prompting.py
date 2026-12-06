"""The words a user would type, derived from a sampled specification."""

from __future__ import annotations

import re

import pytest

from partcraft.images import extract_slots
from partcraft.prompt_checks import extract_expectations
from partcraft.prompting import (
    _BED_TEXT,
    render_change,
    render_request,
    render_requests,
    render_turns,
    slot_id_for,
)
from partcraft.requests import BED_LIMIT_MM, RequestSpec, sample_requests

_NUMBER = re.compile(r"\d+(?:\.\d+)?")


def _specs(count: int = 300, seed: int = 401, *, revision: bool = False) -> list:
    return [spec for spec in sample_requests(count, seed=seed) if spec.revision == revision]


def test_every_specification_renders():
    specs = _specs()

    assert len(render_requests(specs)) == len(specs)


def test_a_revision_is_refused_rather_than_guessed():
    """A revision is two turns, so rendering it as one would invent the conversation's shape."""
    revisions = _specs(revision=True)

    assert revisions
    with pytest.raises(ValueError, match="revision"):
        render_request(revisions[0])


def test_a_full_request_states_its_envelope_and_the_checker_reads_it():
    for spec in _specs():
        if spec.dimensions is None:
            continue
        prompt = render_request(spec)
        triples = [
            expectation
            for expectation in extract_expectations(prompt)
            if expectation.kind == "bbox_triple"
        ]
        assert len(triples) == 1, prompt
        assert sorted(triples[0].values_mm) == sorted(float(v) for v in spec.dimensions)


def test_a_rough_size_states_one_number_the_checker_can_read():
    """A rough size is a claim about the longest side, and a partial request's only claim."""
    for spec in _specs():
        if spec.dimensions is not None or spec.rough_size is None:
            continue
        prompt = render_request(spec)
        assert f"About {spec.rough_size} mm across." in prompt
        expectations = extract_expectations(prompt)
        assert [item.kind for item in expectations] == ["longest_dimension"]
        assert expectations[0].values_mm == (float(spec.rough_size),)


def test_a_bare_request_states_no_size_at_all():
    for spec in _specs():
        if spec.specificity != "bare":
            continue
        prompt = render_request(spec)
        assert "across." not in prompt
        assert "overall." not in prompt


def test_the_prompt_states_nothing_the_specification_did_not():
    """Every number in the words must come from the spec: a derived one is the arithmetic the
    model is supposed to do, already done for it."""
    for spec in _specs():
        prompt = render_request(spec)
        source = " ".join(
            (
                spec.target,
                *spec.constraints,
                spec.requirement or "",
                *(str(value) for value in (spec.dimensions or ())),
                str(spec.rough_size or ""),
                _BED_TEXT,
            )
        )
        allowed = set(_NUMBER.findall(source))
        body = re.sub(r"\{\{image:[^}]+\}\}", " ", prompt)
        assert set(_NUMBER.findall(body)) <= allowed, prompt


def test_the_printer_bed_is_never_written_as_a_part_envelope():
    """'250 x 210 x 210 mm' is a part size to the dimension checker, so every part would fail."""
    for spec in _specs(1000, seed=409):
        prompt = render_request(spec)
        assert "250 x 210 x 210" not in prompt
        if "printer's bed" in prompt:
            assert "250 by 210 by 210 mm" in prompt


def test_a_mechanism_is_named_with_what_it_has_to_survive():
    for spec in _specs():
        prompt = render_request(spec)
        if spec.mechanism == "none":
            assert "It should use" not in prompt
        elif spec.requirement:
            assert spec.requirement in prompt


def test_an_impossible_request_is_impossible_in_its_own_words():
    specs = _specs(1000, seed=419)
    contradictory = [spec for spec in specs if spec.impossible_kind == "contradictory"]
    oversized = [spec for spec in specs if spec.impossible_kind == "exceeds_bed"]

    assert contradictory and oversized
    for spec in contradictory:
        prompt = render_request(spec)
        assert "one part only" in prompt and "must come apart again" in prompt
        assert "impossible" not in prompt.lower()
    for spec in oversized:
        prompt = render_request(spec)
        assert "printer's bed" in prompt
        if spec.dimensions is not None:
            assert spec.dimensions[0] > BED_LIMIT_MM


def test_an_image_slot_survives_into_the_prompt():
    slots = 0
    for spec in _specs():
        prompt = render_request(spec)
        if not spec.slot_kind or spec.slot_kind == "none":
            assert extract_slots(prompt) == ()
            continue
        slots += 1
        assert extract_slots(prompt) == (slot_id_for(spec),)
        assert slot_id_for(spec).endswith(spec.slot_kind)
    assert slots > 50


def test_rendering_is_reproducible():
    spec = _specs()[0]

    assert render_request(spec) == render_request(spec)


def test_the_voice_is_a_person_asking():
    for spec in _specs():
        prompt = render_request(spec)
        assert prompt.startswith(("I need", "{{image:")), prompt
        assert prompt.endswith("."), prompt
        assert "Please" not in prompt
        assert "—" not in prompt
        assert len(prompt) < 700, prompt


def test_a_text_only_run_does_not_claim_an_attachment():
    """A teacher handed no photo and told one is attached invents a picture that does not exist."""
    specs = [spec for spec in _specs() if spec.slot_kind and spec.slot_kind != "none"]

    assert specs
    for spec in specs:
        prompt = render_request(spec, images=False)
        assert "{{image:" not in prompt
        assert "attached" not in prompt
        assert extract_slots(prompt) == ()


def test_a_revision_renders_as_two_turns():
    spec = next(
        spec
        for spec in _specs(2000, seed=977, revision=True)
        if spec.dimensions is not None
    )

    base, change = render_turns(spec)

    assert f"{spec.dimensions[0]} x {spec.dimensions[1]} x {spec.dimensions[2]}" in base
    assert str(spec.change_mm) in change
    assert spec.change in change
    assert "{{image:" not in change
    # The follow-up states the delta, never the arithmetic: the model has to do the subtraction.
    assert str(spec.revised_dimensions[0]) not in change


def test_a_follow_up_says_it_is_the_same_part():
    spec = next(
        spec
        for spec in _specs(2000, seed=983, revision=True)
        if spec.rough_size is not None
    )

    _, change = render_turns(spec)

    assert change.startswith("Same as before")
    assert str(spec.revised_rough_size) in change


def test_a_follow_up_is_audited_like_any_other_prompt():
    spec = {
        "object": "tray",
        "action": "holds",
        "target": "a 30 mm copper pipe",
        "specificity": "full",
        "mechanism": "none",
        "constraints": (),
        "flavour": False,
        "dimensions": (120, 80, 40),
        "revision": True,
        "change": "taller",
        "change_mm": 15,
    }
    spec = RequestSpec.from_dict(spec)

    assert render_change(spec) == "Same as before, but 15 mm taller."


def test_a_change_the_vocabulary_does_not_know_is_refused():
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
        change="purple",
        change_mm=10,
    )

    with pytest.raises(ValueError, match="purple"):
        render_change(spec)


def test_every_revision_states_something_a_gate_can_check():
    """A revision whose follow-up carries no claim is a case with nothing to be right about."""
    revisions = _specs(2000, seed=997, revision=True)

    assert len(revisions) > 100
    for spec in revisions:
        _, change = render_turns(spec)
        checkable = spec.revised_dimensions is not None or extract_expectations(change)
        assert checkable, change


def test_a_rough_size_revision_states_the_new_size_instead_of_a_delta():
    """'158 mm across, make it 25 mm shorter' has no height to subtract from; it is two readings."""
    spec = RequestSpec(
        object="rack",
        action="divides",
        target="a 169 mm parts bin",
        specificity="partial",
        mechanism="none",
        constraints=(),
        flavour=False,
        rough_size=158,
        revision=True,
        change="shorter",
        change_mm=25,
    )

    change = render_change(spec)

    assert change == "Same as before, but 133 mm across."
    assert [check.kind for check in extract_expectations(change)] == ["longest_dimension"]
