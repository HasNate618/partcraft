"""Natural-language requests for offline PartSpec instances."""

from __future__ import annotations

import random

from partcraft.specs import Anchor, HoleSpec, PartSpec


def _number(value: float) -> str:
    return f"{value:g}"


def _dimension(value: float, units: str) -> str:
    return f"{_number(value)} {units}"


_AXIS_WORDS = {
    "u_bracket": {"X": "across the width", "Y": "along the base length"},
}
_DEFAULT_AXIS_WORDS = {"X": "along the length", "Y": "across the width"}

_FACE_PHRASES = {
    "X+": "through the far side",
    "X-": "through the near side",
    "Y+": "through the right side",
    "Y-": "through the left side",
    "Z+": "through the top",
    "Z-": "through the bottom",
}


def _centre_offset(value: float, axis: str, units: str) -> str:
    if value == 0:
        return f"centred {axis}"
    return f"{_dimension(value, units)} from the centre {axis}"


def _height_offset(value: float, units: str) -> str:
    if value == 0:
        return "at the bottom"
    if value > 0:
        return f"{_dimension(value, units)} above the bottom"
    return f"{_dimension(-value, units)} below the bottom"


def _anchor_phrase(anchor: Anchor, kind: str, units: str) -> str:
    axis_words = _AXIS_WORDS.get(kind, _DEFAULT_AXIS_WORDS)
    first, second = anchor.offset
    if anchor.face.startswith("Z"):
        first_word = _centre_offset(first, axis_words["X"], units)
        second_word = _centre_offset(second, axis_words["Y"], units)
    elif anchor.face.startswith("X"):
        first_word = _centre_offset(first, axis_words["Y"], units)
        second_word = _height_offset(second, units)
    else:
        first_word = _centre_offset(first, axis_words["X"], units)
        second_word = _height_offset(second, units)
    return f"{_FACE_PHRASES[anchor.face]}, {first_word} and {second_word}"


def _describe_hole(hole: HoleSpec, kind: str, units: str) -> str:
    if hole.arrangement == "single":
        description = f"1 hole with {_dimension(hole.d, units)} diameter"
    else:
        description = (
            f"{hole.count} holes with {_dimension(hole.d, units)} diameter in a line, "
            f"spaced {_dimension(hole.spacing, units)} apart"
        )
    if hole.anchor is not None:
        description += f", {_anchor_phrase(hole.anchor, kind, units)}"
    return description


_DETERMINERS = ("a ", "an ", "the ")

_GENERIC_NOUNS = {
    "plate": "a plate",
    "block": "a solid block",
    "l_bracket": "an L-bracket",
    "u_bracket": "a U-bracket",
}


def _subject(spec: PartSpec) -> tuple[str, bool]:
    """Return the part as a noun phrase, and whether a qualifier was added.

    ``use_case`` arrives in two shapes that cannot share a template: a noun phrase
    ("a flat plate") that replaces the generic noun, and a purpose ("mount a servo under a
    shelf") that has to become a relative clause. Rendering both through ``for {use_case}``
    produced "a plate for a flat plate" and "for mount a servo".
    """
    generic = _GENERIC_NOUNS[spec.kind]
    use_case = (spec.use_case or "").strip().rstrip(".")
    if not use_case:
        return generic, False
    if use_case.lower().startswith(_DETERMINERS):
        return use_case, False
    return f"{generic} that will {use_case}", True


def verbalize(spec: PartSpec, *, noise: bool = False, rng: random.Random | None = None) -> str:
    """Render a spec as a natural request without exposing derived U-bracket width.

    ``noise=True`` only varies the politeness opening. It does not underspecify anything and
    cannot: every number survives, which is the wrong lever for train/serve skew (§8.3).
    Underspecified openings come from the interview generator, not from this flag.
    """
    subject, qualified = _subject(spec)
    if spec.kind in ("plate", "block"):
        prompt = (
            f"Create {subject} with length {_dimension(spec.L, spec.units)}, "
            f"width {_dimension(spec.W, spec.units)}, and thickness "
            f"{_dimension(spec.T, spec.units)}."
        )
    elif spec.kind == "l_bracket":
        prompt = (
            f"Create {subject} with length {_dimension(spec.L, spec.units)}, "
            f"width {_dimension(spec.W, spec.units)}, thickness "
            f"{_dimension(spec.T, spec.units)}, and upright height "
            f"{_dimension(spec.height, spec.units)}."
        )
    else:
        joiner = ", with two arms: gap " if qualified else " with two arms: gap "
        prompt = (
            f"Create {subject}{joiner}"
            f"{_dimension(spec.arms.gap, spec.units)}, arm thickness "
            f"{_dimension(spec.arms.thickness, spec.units)}, and arm height "
            f"{_dimension(spec.arms.height, spec.units)}. Use base length "
            f"{_dimension(spec.L, spec.units)} and base thickness "
            f"{_dimension(spec.T, spec.units)}."
        )

    if spec.holes:
        for hole in spec.holes:
            prompt += f" Add {_describe_hole(hole, spec.kind, spec.units)}."
    else:
        prompt += " It has no holes."
    if spec.notes:
        prompt += f" {spec.notes}"

    if noise:
        noise_rng = random.Random(0) if rng is None else rng
        opening = noise_rng.choice(("Please ", "Could you ", "Kindly "))
        prompt = opening + prompt[0].lower() + prompt[1:]
    return prompt
