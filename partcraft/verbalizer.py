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


def verbalize(spec: PartSpec, *, noise: bool = False, rng: random.Random | None = None) -> str:
    """Render a spec as a natural request without exposing derived U-bracket width."""
    purpose = f" for {spec.use_case}" if spec.use_case else ""
    if spec.kind in ("plate", "block"):
        article = "a plate" if spec.kind == "plate" else "a solid block"
        prompt = (
            f"Create {article}{purpose} with length {_dimension(spec.L, spec.units)}, "
            f"width {_dimension(spec.W, spec.units)}, and thickness "
            f"{_dimension(spec.T, spec.units)}."
        )
    elif spec.kind == "l_bracket":
        prompt = (
            f"Create an L-bracket{purpose} with length {_dimension(spec.L, spec.units)}, "
            f"width {_dimension(spec.W, spec.units)}, thickness "
            f"{_dimension(spec.T, spec.units)}, and upright height "
            f"{_dimension(spec.height, spec.units)}."
        )
    else:
        prompt = (
            f"Create a U-bracket{purpose} with two arms: gap "
            f"{_dimension(spec.arms.gap, spec.units)}, arm thickness "
            f"{_dimension(spec.arms.thickness, spec.units)}, and arm height "
            f"{_dimension(spec.arms.height, spec.units)}. Use base length "
            f"{_dimension(spec.L, spec.units)} and base thickness "
            f"{_dimension(spec.T, spec.units)}."
        )

    if spec.holes:
        holes = "; ".join(
            _describe_hole(hole, spec.kind, spec.units) for hole in spec.holes
        )
        prompt += f" Hole requirements: {holes}."
    else:
        prompt += " It has no holes."
    if spec.notes:
        prompt += f" {spec.notes}"

    if noise:
        noise_rng = random.Random(0) if rng is None else rng
        prompt = noise_rng.choice(("Please ", "Could you ", "Kindly ")) + prompt
    return prompt
