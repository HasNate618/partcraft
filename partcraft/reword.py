"""Reword a request into a different voice without changing what it asks for.

The bank's prompts were assembled from slots, and they read like it: the same six sentences in the
same order, every time. A model trained on one template learns the template, and a benchmark made of
one template measures the template. Rewording fixes that only if it is provably a rewording.

So the gate is mechanical, not editorial. A rewrite is accepted only when it states the same
quantities, provokes the same dimensional expectations, and names the same mechanism, material and
constraints. Prose that reads better and asks for a different part is worse than the original.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

from partcraft.prompt_checks import extract_expectations

# Quantities, with their unit attached. The unit is part of the quantity: 40 mm and 40 are not the
# same claim, and 1/4 inch is neither 1 nor 4.
_QUANTITY = re.compile(
    r"(?<![\w.])(\d+\s*/\s*\d+|\d+(?:\.\d+)?)\s*(mm|cm|m|kg|g|inch|in|%|deg|°)?" , re.IGNORECASE
)

_MATERIALS = ("pla", "petg", "tpu", "abs", "asa", "nylon", "resin")
_MECHANISMS = (
    "snap",
    "press fit",
    "living hinge",
    "thread",
    "dovetail",
    "compliant",
    "nut trap",
    "zip-tied",
    "magnet",
    "screw",
    "countersunk",
    "dowel",
    "sliding",
    "pivot",
)
_FINISHERS = (
    "no supports",
    "supports",
    "food contact",
    "prints in place",
    "must come apart",
    "flush",
    "clearance",
    "tolerance",
    "wall",
    "infill",
)

# Enclosure is the one relation that changes what can be built: "a sleeve that aligns a board" and
# "a sleeve for a board" are the same alignment, while "a sleeve that covers a board" is larger than
# the board. Only the enclosing verbs are compared, because requiring every verb to survive would
# reject honest paraphrases ("holds a pipe" -> "for a pipe").
_ACTIONS = ("covers", "seals", "houses", "encloses")

_REFUSAL = re.compile(
    r"\b(?:cannot|can't|impossible|not possible|unable|sorry|afraid)\b", re.IGNORECASE
)
_CODE = re.compile(r"```|\b(?:import|def|return|lambda)\b")


@dataclass(frozen=True)
class Verdict:
    """Whether a rewrite may replace the original, and why not when it may not."""

    ok: bool
    reasons: tuple[str, ...]


def quantities(text: str) -> Counter:
    """Every number in the text, paired with the unit it was stated in."""
    found: Counter = Counter()
    for match in _QUANTITY.finditer(text):
        value = match.group(1).replace(" ", "")
        unit = (match.group(2) or "").lower()
        found[(value, unit)] += 1
    return found


def _vocabulary(text: str, words: tuple[str, ...]) -> set[str]:
    lowered = text.lower()
    return {word for word in words if re.search(rf"\b{re.escape(word)}", lowered)}


def _expectation_keys(text: str) -> Counter:
    return Counter(
        (expectation.kind, expectation.values_mm) for expectation in extract_expectations(text)
    )


def check(original: str, rewrite: str) -> Verdict:
    """Whether ``rewrite`` asks for exactly the same part as ``original``."""
    problems: list[str] = []
    if not rewrite.strip():
        return Verdict(False, ("empty",))
    if _CODE.search(rewrite):
        problems.append("contains code")
    if _REFUSAL.search(rewrite) and not _REFUSAL.search(original):
        problems.append("turns a request into a refusal")
    if quantities(original) != quantities(rewrite):
        problems.append(f"quantities changed: {quantities(original)} -> {quantities(rewrite)}")
    if _expectation_keys(original) != _expectation_keys(rewrite):
        problems.append(
            f"stated sizes changed: {_expectation_keys(original)} -> {_expectation_keys(rewrite)}"
        )
    for label, words in (
        ("material", _MATERIALS),
        ("mechanism", _MECHANISMS),
        ("constraint", _FINISHERS),
        ("relation", _ACTIONS),
    ):
        before, after = _vocabulary(original, words), _vocabulary(rewrite, words)
        if before != after:
            problems.append(f"{label} changed: {sorted(before)} -> {sorted(after)}")
    shortest = max(20, int(len(original) * 0.4))
    if len(rewrite) < shortest:
        problems.append("too short to be the same request")
    if len(rewrite) > max(400, len(original) * 3):
        problems.append("too long to be the same request")
    return Verdict(not problems, tuple(problems))
