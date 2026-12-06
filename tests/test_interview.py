"""Tests for interview transcripts: a simulated user, the interviewer, and the recall gate."""

from __future__ import annotations

import random

from partcraft.interview import (
    CLARIFICATION_PREFIX,
    Brief,
    HiddenDimension,
    NumberMention,
    Transcript,
    Turn,
    build_transcript,
    required_field_recall,
    required_numbers,
    simulate_user,
)
from partcraft.specs import PartSpec


def _print_spec() -> dict:
    return {
        "intent": False,
        "printer": "partcraft-default-0.4mm-PLA",
        "material": "PLA",
        "bed": [250.0, 210.0, 210.0],
        "mating": None,
    }


def plate_spec() -> PartSpec:
    return PartSpec.from_dict(
        {
            "kind": "plate",
            "use_case": "drill guide",
            "units": "mm",
            "L": 40.0,
            "W": 25.0,
            "T": 4.0,
            "height": None,
            "arms": None,
            "holes": [],
            "cuts": [],
            "print": _print_spec(),
            "notes": "",
            "missing": [],
        }
    )


def u_bracket_spec() -> PartSpec:
    return PartSpec.from_dict(
        {
            "kind": "u_bracket",
            "use_case": "cable guide",
            "units": "mm",
            "L": 60.0,
            "W": 50.0,
            "T": 4.0,
            "height": None,
            "arms": {
                "present": True,
                "height": 30.0,
                "thickness": 4.0,
                "gap": 42.0,
                "base": "bottom",
            },
            "holes": [],
            "cuts": [],
            "print": _print_spec(),
            "notes": "",
            "missing": [],
        }
    )


def test_required_numbers_hold_stored_dimensions_not_derived_ones():
    numbers = required_numbers(u_bracket_spec())
    labels = {number.label: number.value for number in numbers}

    assert labels["gap"] == 42.0
    assert labels["arm height"] == 30.0
    assert "width" not in labels


def test_evasive_user_says_nothing_until_asked_again():
    user = simulate_user(plate_spec(), "evasive", random.Random(0))

    first = user.answer("What is the length?")
    second = user.answer("Sorry, what length?", reask=True)

    assert "40" not in first
    assert "40" in second


def test_wrong_dimension_user_states_a_value_that_contradicts_the_spec_then_corrects():
    user = simulate_user(plate_spec(), "wrong_dimension", random.Random(0))

    first = user.answer("What is the length?")
    second = user.answer("Just to confirm, what length?", reask=True)

    assert "60" in first
    assert "40" in second


def test_vague_units_user_omits_the_unit_until_asked_again():
    user = simulate_user(plate_spec(), "vague_units", random.Random(0))

    first = user.answer("What is the length?")
    second = user.answer("In what unit?", reask=True)

    assert "mm" not in first
    assert "mm" in second


def test_a_question_that_names_no_dimension_gets_a_clarification_not_a_number():
    """A compliant user cannot answer "how big?" -- inventing a dimension would fake recall."""
    user = simulate_user(plate_spec(), "cooperative", random.Random(0))

    answer = user.answer("How big should it be?")

    assert not any(character.isdigit() for character in answer)
    assert "which" in answer.lower()


def four_hole_plate_spec() -> PartSpec:
    spec = plate_spec().to_dict()
    spec["holes"] = [
        {
            "d": d,
            "count": 1,
            "arrangement": "single",
            "anchor": None,
            "spacing": None,
            "direction": None,
        }
        for d in (3.0, 4.0, 5.0, 6.0)
    ]
    return PartSpec.from_dict(spec)


def test_a_numbered_hole_question_reaches_that_hole():
    user = simulate_user(four_hole_plate_spec(), "cooperative", random.Random(0))

    answer = user.answer("What is the diameter of the first hole?")

    assert "3 mm" in answer


def test_a_clarification_does_not_get_mined_for_numbers():
    """The clarification lists the dimensions it can answer, and those ordinals are not values."""
    user = simulate_user(four_hole_plate_spec(), "cooperative", random.Random(0))
    questions = ["How big should it be?", "What is the diameter of the first hole?"]

    transcript = build_transcript(
        four_hole_plate_spec(), "cooperative", ask=_scripted_interviewer(questions), user=user
    )

    assert [mention.value for mention in transcript.numbers] == [3.0]


def test_a_rephrased_reask_counts_as_asking_again():
    """Withholding policies must react to being asked again, not to identical wording."""
    user = simulate_user(plate_spec(), "evasive", random.Random(0))
    questions = ["What is the length?", "Sorry, just the length please."]

    transcript = build_transcript(
        plate_spec(), "evasive", ask=_scripted_interviewer(questions), user=user
    )

    typed = [mention for mention in transcript.numbers if mention.label == "length"]
    assert typed and typed[-1].unit == "mm"


def enclosure_brief() -> Brief:
    return Brief(
        case_id="cx-001",
        prompt="Make a snap-fit enclosure for a 90 x 60 x 25 mm board.",
        hidden=(
            HiddenDimension(label="length", value=90.0),
            HiddenDimension(label="width", value=60.0),
            HiddenDimension(label="thickness", value=25.0),
        ),
    )


def test_a_brief_states_the_dimensions_a_user_holds_without_a_spec():
    labels = {number.label: number.value for number in required_numbers(enclosure_brief())}

    assert labels == {"length": 90.0, "width": 60.0, "thickness": 25.0}


def test_a_brief_can_be_interviewed_like_a_spec():
    user = simulate_user(enclosure_brief(), "cooperative", random.Random(0))
    questions = ["What is the length of the board?", "What is the width?", "What thick?"]

    transcript = build_transcript(
        enclosure_brief(), "cooperative", ask=_scripted_interviewer(questions), user=user
    )

    assert required_field_recall(transcript, enclosure_brief()) == 1.0


def test_the_interview_ends_when_the_interviewer_says_done():
    user = simulate_user(plate_spec(), "cooperative", random.Random(0))
    questions = ["What length?", "What width?", "What thickness?", "DONE"]

    transcript = build_transcript(
        plate_spec(), "cooperative", ask=_scripted_interviewer(questions), user=user
    )

    assert transcript.turns[-1].role == "user"
    assert all(turn.content != "DONE" for turn in transcript.turns)


def test_done_is_refused_while_dimensions_are_still_missing():
    """A premature DONE ends the interview with a transcript that cannot pass the gate."""
    seen: list[list[dict]] = []
    questions = ["What length?", "DONE", "What width?", "What thickness?"]

    def ask(messages: list[dict]) -> str:
        seen.append(list(messages))
        return questions.pop(0) if questions else "DONE"

    user = simulate_user(plate_spec(), "cooperative", random.Random(0))
    transcript = build_transcript(plate_spec(), "cooperative", ask=ask, user=user)

    assert required_field_recall(transcript, plate_spec()) == 1.0
    assert any(
        message.get("role") == "system" and "DONE" in message.get("content", "")
        for message in seen[-1]
    )


def test_a_stalled_interview_is_told_which_dimensions_are_still_unknown():
    """An interviewer that keeps asking about a derived dimension never learns the real ones."""
    seen: list[list[dict]] = []
    questions = ["How thick is the divider?"] * 3

    def ask(messages: list[dict]) -> str:
        seen.append(list(messages))
        return questions.pop(0) if questions else "DONE"

    user = simulate_user(plate_spec(), "cooperative", random.Random(0))
    build_transcript(plate_spec(), "cooperative", ask=ask, user=user)

    nudges = [
        message for message in seen[-1] if message.get("role") == "system"
    ]
    assert any("Not yet confirmed" in nudge["content"] for nudge in nudges)


def _scripted_interviewer(questions: list[str]):
    remaining = list(questions)

    def ask(messages: list[dict]) -> str:
        return remaining.pop(0) if remaining else "No more questions."

    return ask


def test_transcript_missing_a_required_field_fails_recall():
    transcript = Transcript(
        turns=(Turn("user", "Make me a plate.", loss=False),), numbers=(), policy="cooperative"
    )

    assert required_field_recall(transcript, plate_spec()) < 1.0


def test_evasive_user_still_yields_every_required_number():
    questions = ["What length?", "What width?", "What thickness?"]
    user = simulate_user(plate_spec(), "evasive", random.Random(0))

    transcript = build_transcript(
        plate_spec(), "evasive", ask=_scripted_interviewer(questions * 2), user=user
    )

    assert required_field_recall(transcript, plate_spec()) == 1.0


def test_recall_ignores_a_number_the_user_did_not_type():
    transcript = Transcript(
        turns=(Turn("user", "Make it 40 by 25 by 4 mm.", loss=False),),
        numbers=(
            NumberMention(value=40.0, unit="mm", origin="model_default", label="length"),
            NumberMention(value=25.0, unit="mm", origin="user_typed", label="width"),
            NumberMention(value=4.0, unit="mm", origin="user_typed", label="thickness"),
        ),
        policy="cooperative",
    )

    assert required_field_recall(transcript, plate_spec()) == 2 / 3


def test_a_wrong_value_does_not_count_as_stating_the_dimension():
    """A user who misremembers must not pass the gate by stating a contradiction."""
    spec = plate_spec()
    transcript = Transcript(
        turns=(Turn("user", spec.use_case, loss=False),),
        numbers=(
            NumberMention(105.0, "mm", "user_typed", "length"),
            NumberMention(45.0, "mm", "user_typed", "width"),
            NumberMention(6.0, "mm", "user_typed", "thickness"),
            NumberMention(6.0, "mm", "user_typed", "hole diameter"),
        ),
        policy="wrong_dimension",
    )

    assert required_field_recall(transcript, spec) < 1.0


def test_a_wrong_value_is_corrected_when_the_interviewer_asks_again():
    """The policy states 1.5x, then gives the truth once pressed; the record keeps the truth."""
    spec = plate_spec()
    # Every dimension is asked twice: the first answer is the 1.5x one, the second the truth.
    questions = [
        "How long is it?",
        "How long is it?",
        "How wide is it?",
        "How wide is it?",
        "How thick is it?",
        "How thick is it?",
    ]
    user = simulate_user(spec, "wrong_dimension", random.Random(0))

    transcript = build_transcript(
        spec, "wrong_dimension", ask=_scripted_interviewer(questions), user=user
    )

    lengths = [number.value for number in transcript.numbers if number.label == "length"]

    # The 1.5x answer (60 mm) was replaced by the correction, not kept as the first mention.
    assert lengths == [spec.L]
    assert required_field_recall(transcript, spec) == 1.0


def test_a_question_about_a_feature_the_user_cannot_answer_gets_a_clarification():
    """cx-005: the user answered a gasket-groove question with the outer diameter."""
    brief = Brief(
        case_id="cx-005",
        prompt="A gearbox cover, 110 mm outer diameter, with a 2 mm gasket groove.",
        hidden=(HiddenDimension(label="diameter", value=110.0, unit="mm"),),
    )
    user = simulate_user(brief, "cooperative", random.Random(0))

    answer = user.answer("What is the diameter of the gasket groove?")

    assert answer.startswith(CLARIFICATION_PREFIX)


def test_a_question_about_the_dimension_the_user_holds_is_answered():
    brief = Brief(
        case_id="cx-005",
        prompt="A gearbox cover, 110 mm outer diameter.",
        hidden=(HiddenDimension(label="diameter", value=110.0, unit="mm"),),
    )
    user = simulate_user(brief, "cooperative", random.Random(0))

    assert user.answer("What is the outer diameter?") == "It's 110 mm."
