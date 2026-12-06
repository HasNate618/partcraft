"""Tests for routing requests to the pipeline that can verify them."""

from __future__ import annotations

import pytest

from partcraft.interview import (
    Brief,
    HiddenDimension,
    NumberMention,
    Transcript,
    Turn,
)
from partcraft.routing import (
    BUILD,
    INTERVIEW,
    build_case_from_transcript,
    confirmed_sentence,
    prompt_for_build,
    route_for,
)


def brief() -> Brief:
    return Brief(
        case_id="cx-bare",
        prompt="A rack for my spanners, the longest is 240 mm.",
        hidden=(
            HiddenDimension(label="length", value=240.0, unit="mm"),
            HiddenDimension(label="width", value=60.0, unit="mm"),
        ),
    )


def transcript(*numbers: tuple[float, str, str]) -> Transcript:
    return Transcript(
        turns=(Turn("user", brief().prompt, loss=False),),
        numbers=tuple(
            NumberMention(value, "mm", "user_typed", label) for value, label, _unit in numbers
        ),
        policy="cooperative",
    )


def test_a_request_that_states_its_geometry_is_built_directly():
    assert route_for("full") == BUILD


@pytest.mark.parametrize("specificity", ["partial", "bare"])
def test_an_understated_request_is_interviewed_first(specificity):
    """A vague prompt sent to the build path makes the teacher invent every dimension."""
    assert route_for(specificity) == INTERVIEW


def test_an_unknown_specificity_is_refused():
    with pytest.raises(ValueError):
        route_for("vague-ish")


def test_the_confirmed_sentence_states_only_what_the_user_said():
    session = transcript((240.0, "length", "mm"))

    assert confirmed_sentence(session, brief()) == "Confirmed: length 240 mm."


def test_a_dimension_the_user_never_gave_is_not_filled_in():
    """Inventing the width would hand the build a number the user did not say."""
    session = Transcript(
        turns=(Turn("user", brief().prompt, loss=False),),
        numbers=(NumberMention(240.0, "mm", "user_typed", "length"),),
        policy="cooperative",
    )

    assert "width" not in confirmed_sentence(session, brief())


def test_an_answer_without_a_unit_is_not_confirmed():
    session = Transcript(
        turns=(Turn("user", brief().prompt, loss=False),),
        numbers=(NumberMention(240.0, None, "user_typed", "length"),),
        policy="cooperative",
    )

    assert confirmed_sentence(session, brief()) == ""


def test_an_interview_with_no_numbers_leaves_the_prompt_alone():
    session = Transcript(
        turns=(Turn("user", brief().prompt, loss=False),), numbers=(), policy="evasive"
    )

    assert prompt_for_build("Make a shelf.", session, brief()) == "Make a shelf."


def test_the_build_prompt_carries_the_interview_outcome():
    session = transcript((240.0, "length", "mm"), (60.0, "width", "mm"))

    prompt = prompt_for_build(brief().prompt, session, brief())

    assert prompt.startswith(brief().prompt)
    assert "length 240 mm" in prompt and "width 60 mm" in prompt


def test_the_built_case_is_print_checked_but_not_spec_checked():
    """The user's three numbers are a brief, not a reference geometry."""
    case = build_case_from_transcript(
        case_id="cx-bare",
        opening=brief().prompt,
        transcript=transcript((240.0, "length", "mm")),
        holder=brief(),
    )

    assert case.spec is None
    assert case.assertable is False
    assert case.print_intent is True
    assert case.family == "interview"
    assert "length 240 mm" in case.prompt
