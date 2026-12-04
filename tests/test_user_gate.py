"""Tests for the gate that keeps a language-model user from inventing a dimension."""

from __future__ import annotations

import pytest

from partcraft.interview import Brief, HiddenDimension
from partcraft.user_gate import (
    FabricatedNumber,
    GuardedUser,
    check_user_turn,
    parse_measurements,
)


def brief(*pairs: tuple[str, float]) -> Brief:
    return Brief(
        case_id="brief-test",
        prompt="A straw 3/8 inch across",
        hidden=tuple(HiddenDimension(label=label, value=value) for label, value in pairs),
    )


def test_a_plain_millimetre_answer_matches_the_card():
    verdict = check_user_turn("It's 40 mm.", brief(("length", 40.0)))

    assert verdict["ok"] is True
    assert verdict["matched"][0]["value_mm"] == 40.0


def test_an_inch_answer_converts_before_it_is_judged():
    """0.375 against 9.525 is only a contradiction if nobody converts."""
    verdict = check_user_turn("It's 3/8 inch.", brief(("outside diameter", 9.525)))

    assert verdict["ok"] is True
    assert verdict["matched"][0]["value_mm"] == pytest.approx(9.525)


def test_a_decimal_inch_answer_converts_too():
    verdict = check_user_turn("About 1.57 inches.", brief(("length", 40.0)))

    assert verdict["ok"] is True
    assert verdict["matched"][0]["value_mm"] == pytest.approx(39.878, abs=0.01)


def test_a_number_the_user_was_never_given_is_a_violation():
    verdict = check_user_turn("It's 60 mm.", brief(("length", 40.0)))

    assert verdict["ok"] is False
    assert verdict["violations"][0]["value_mm"] == 60.0
    assert verdict["card_values_mm"] == [40.0]


def test_rounding_is_tolerated_but_a_different_size_is_not():
    assert check_user_turn("About 40.5 mm.", brief(("length", 40.0)))["ok"] is True
    assert check_user_turn("About 42 mm.", brief(("length", 40.0)))["ok"] is False


def test_a_thread_callout_is_not_mistaken_for_a_dimension():
    """An M3 screw mentions 3, and the user was never asked for a 3 mm anything."""
    verdict = check_user_turn("The M3 screw goes through it, 40 mm long.", brief(("length", 40.0)))

    assert verdict["ok"] is True
    assert [item["value_mm"] for item in verdict["matched"]] == [40.0]


def test_two_numbers_where_one_is_wrong_still_fails():
    verdict = check_user_turn(
        "It's 40 mm long and 25 mm wide.", brief(("length", 40.0), ("width", 30.0))
    )

    assert verdict["ok"] is False
    assert [item["value_mm"] for item in verdict["violations"]] == [25.0]


def test_a_unitless_number_cannot_be_reinterpreted_later():
    """The gate reads a bare number as millimetres; it never rescues a mismatch as inches."""
    verdict = check_user_turn("About 1.57.", brief(("length", 40.0)))

    assert verdict["ok"] is False


def test_centimetres_are_converted():
    verdict = check_user_turn("4 centimetres.", brief(("length", 40.0)))

    assert verdict["ok"] is True
    assert verdict["matched"][0]["value_mm"] == pytest.approx(40.0)


def test_a_spelled_out_number_is_still_checked():
    """A fabrication typed in words must not sail through the parser."""
    assert check_user_turn("Four centimetres.", brief(("length", 40.0)))["ok"] is True
    assert check_user_turn("Sixty millimetres.", brief(("length", 40.0)))["ok"] is False
    assert check_user_turn("Twenty five millimetres.", brief(("width", 30.0)))["ok"] is False


def test_a_number_word_without_a_unit_stays_a_pronoun():
    verdict = check_user_turn(
        "One of the holes is 6 mm across.", brief(("hole diameter", 6.0))
    )

    assert verdict["ok"] is True
    assert [item["value_mm"] for item in verdict["matched"]] == [6.0]


def test_parsing_returns_nothing_for_a_clarifying_question():
    assert parse_measurements("Which dimension do you mean by thickness?") == ()


def test_a_guarded_user_raises_on_a_fabricated_answer():
    user = GuardedUser(holder=brief(("length", 40.0)), complete=lambda question: "It's 60 mm.")

    with pytest.raises(FabricatedNumber) as raised:
        user.answer("How long is it?")

    assert raised.value.verdict["violations"][0]["value_mm"] == 60.0
    assert user.turns[0]["question"] == "How long is it?"


def test_a_guarded_user_passes_an_honest_answer_through_unchanged():
    user = GuardedUser(holder=brief(("length", 40.0)), complete=lambda question: "It's 40 mm.")

    reply = user.answer("How long is it?")

    assert reply == "It's 40 mm."
    assert user.turns[-1]["verdict"]["ok"] is True


def test_a_guarded_user_can_decline_to_answer():
    """Saying nothing checkable is allowed; inventing something is not."""
    user = GuardedUser(
        holder=brief(("length", 40.0)),
        complete=lambda question: "Not sure, sorry — you know this stuff better than I do.",
    )

    assert "Not sure" in user.answer("How long is it?")


def test_a_guarded_user_drives_a_whole_interview(tmp_path):
    """The gate has to work through the real transcript builder, not just on one turn."""
    from partcraft.interview import build_transcript, required_field_recall

    holder = brief(("length", 40.0), ("width", 25.0), ("thickness", 4.0))
    scripted = {
        "long": "It's 40 mm.",
        "wide": "One inch, so 25 mm.",
        "thick": "It's 4 mm.",
    }

    def complete(question: str) -> str:
        for word, answer in scripted.items():
            if word in question.lower():
                return answer
        return "Not sure, sorry."

    user = GuardedUser(holder=holder, complete=complete)
    questions = ["How long is it?", "How wide is it?", "How thick is it?"]

    def ask(messages: list[dict]) -> str:
        return questions.pop(0) if questions else "DONE"
    transcript = build_transcript(holder, "responsive", ask=ask, user=user)

    assert required_field_recall(transcript, holder) == 1.0
    assert {number.label for number in transcript.numbers} == {"length", "width", "thickness"}


def test_an_inch_answer_is_recorded_as_millimetres():
    from partcraft.interview import _mentions_from_answer

    mentions = _mentions_from_answer("It's 3/8 inch.", "outside diameter")

    assert mentions[0].value == pytest.approx(9.525)
    assert mentions[0].unit == "mm"
    assert mentions[0].label == "outside diameter"


def test_a_fabricating_user_aborts_the_interview():
    from partcraft.interview import build_transcript

    holder = brief(("length", 40.0))
    user = GuardedUser(holder=holder, complete=lambda question: "It's 60 mm.")
    questions = iter(["How long is it?", "DONE"])

    with pytest.raises(FabricatedNumber):
        build_transcript(holder, "responsive", ask=lambda messages: next(questions), user=user)
