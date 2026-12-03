"""Route a request to the pipeline that can actually verify it.

Two pipelines exist and they were not connected. The build path assumes the request says what it
wants, so it hands a vague prompt to the teacher and the teacher invents every missing dimension;
the harness can then only report ``execution_only``, because there is nothing to check the part
against. The interview path exists precisely for vague requests, and until now only the interview
corpus used it.

Routing by stated specificity puts each request where it can be held to something: a request that
states its geometry is built and measured against those numbers, and a request that does not is
interviewed first, then built from what the user actually said.
"""

from __future__ import annotations

from partcraft.evaluation import Case
from partcraft.interview import Holder, Transcript, required_numbers

# Specificity levels from docs/request-taxonomy.md.
STATED = frozenset({"full"})
UNDERSTATED = frozenset({"partial", "bare"})

BUILD = "build"
INTERVIEW = "interview"


def route_for(specificity: str) -> str:
    """Which pipeline a request of this specificity belongs in."""
    if specificity in STATED:
        return BUILD
    if specificity in UNDERSTATED:
        return INTERVIEW
    raise ValueError(f"unknown specificity: {specificity!r}")


def confirmed_sentence(transcript: Transcript, holder: Holder) -> str:
    """"Confirmed: length 90 mm, width 60 mm" — the numbers the user actually gave.

    Only dimensions the user stated correctly appear. A dimension left contradictory is omitted
    rather than filled in, so a part built from this brief can never claim a number the user did
    not say.
    """
    stated = {
        mention.label: mention.value
        for mention in transcript.numbers
        if mention.origin == "user_typed" and mention.unit == "mm"
    }
    parts = [
        f"{number.label} {_format(stated[number.label])} mm"
        for number in required_numbers(holder)
        if number.label in stated
    ]
    if not parts:
        return ""
    return "Confirmed: " + ", ".join(parts) + "."


def _format(value: float) -> str:
    return f"{value:g}"


def prompt_for_build(opening: str, transcript: Transcript, holder: Holder) -> str:
    """The request plus the dimensions the interview established."""
    sentence = confirmed_sentence(transcript, holder)
    if not sentence:
        return opening
    return f"{opening}\n\n{sentence}"


def build_case_from_transcript(
    *,
    case_id: str,
    opening: str,
    transcript: Transcript,
    holder: Holder,
    split: str = "dev",
    tier: int = 1,
) -> Case:
    """A build case whose prompt is the interview's outcome.

    No ``spec``: the user's numbers are not a full reference geometry, so the result is a
    prompt-checked sample, not a spec-checked one. It still declares print intent, because a
    part nobody can print is not an answer.
    """
    return Case(
        case_id=case_id,
        split=split,
        tier=tier,
        family="interview",
        assertable=False,
        spec=None,
        prompt=prompt_for_build(opening, transcript, holder),
        print_intent=True,
    )
