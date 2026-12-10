"""Tests for the rewording gate: a rewrite must ask for the same part, in different words."""

from __future__ import annotations

from partcraft.reword import check, quantities

ORIGINAL = (
    "I need a bracket that holds a 30 mm copper pipe. It should be about 45 x 38 x 20 mm overall. "
    "It should use a press fit: presses in by hand and does not pull out. "
    "Keep in mind: no supports. I'll print it in PETG."
)


def test_a_faithful_rewording_is_accepted():
    rewrite = (
        "Could you make me a PETG bracket for a 30 mm copper pipe, "
        "roughly 45 x 38 x 20 mm overall? "
        "I want it to press fit by hand and stay put, and it has to print with no supports."
    )

    assert check(ORIGINAL, rewrite).ok, check(ORIGINAL, rewrite).reasons


def test_a_rewording_that_changes_a_number_is_rejected():
    rewrite = (
        "Could you make me a PETG bracket for a 32 mm copper pipe, "
        "roughly 45 x 38 x 20 mm overall? "
        "It should press fit by hand and print with no supports."
    )

    verdict = check(ORIGINAL, rewrite)

    assert not verdict.ok
    assert any("quantities" in problem for problem in verdict.reasons)


def test_a_rewording_that_drops_a_constraint_is_rejected():
    """Dropping "no supports" makes the request easier: laundering, not rewording."""
    rewrite = (
        "Could you make me a PETG bracket for a 30 mm copper pipe, "
        "roughly 45 x 38 x 20 mm overall? "
        "It should press fit by hand."
    )

    verdict = check(ORIGINAL, rewrite)

    assert not verdict.ok
    assert any("constraint" in problem for problem in verdict.reasons)


def test_a_rewording_that_invents_a_mechanism_is_rejected():
    rewrite = (
        "Could you make me a PETG bracket for a 30 mm copper pipe, "
        "roughly 45 x 38 x 20 mm overall? "
        "Use a snap fit and a living hinge, and print with no supports."
    )

    verdict = check(ORIGINAL, rewrite)

    assert not verdict.ok
    assert any("mechanism" in problem for problem in verdict.reasons)


def test_a_rewording_that_turns_the_request_into_a_refusal_is_rejected():
    rewrite = (
        "A 30 mm copper pipe cannot be held by a PETG bracket that is 45 x 38 x 20 mm overall "
        "with a press fit and no supports."
    )

    assert not check(ORIGINAL, rewrite).ok


def test_a_rewording_that_leaks_code_is_rejected():
    rewrite = ORIGINAL + " import cadquery as cq"

    assert not check(ORIGINAL, rewrite).ok


def test_quantities_keep_the_unit_and_treat_inch_fractions_as_one_quantity():
    found = quantities("A 1/4 inch shaft in a 6.35 mm bore, 40 mm long, holding 5 kg.")

    assert found[(("1/4"), "inch")] == 1
    assert found[("6.35", "mm")] == 1
    assert found[("40", "mm")] == 1
    assert found[("5", "kg")] == 1


def test_the_same_geometry_stated_in_a_different_order_is_accepted():
    rewrite = (
        "No supports please, and PETG. I need a bracket about 45 x 38 x 20 mm overall that holds a "
        "30 mm copper pipe with a hand press fit."
    )

    assert check(ORIGINAL, rewrite).ok, check(ORIGINAL, rewrite).reasons
