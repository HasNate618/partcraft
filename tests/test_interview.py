"""Tests for interview transcripts: a simulated user, the interviewer, and the recall gate."""

from __future__ import annotations

import random

from partcraft.interview import (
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
