"""Natural-language requests for offline PartSpec instances."""

from __future__ import annotations

import random

from partcraft.specs import HoleSpec, PartSpec


def _number(value: float) -> str:
    return f"{value:g}"


def _dimension(value: float, units: str) -> str:
    return f"{_number(value)} {units}"


def _describe_hole(hole: HoleSpec, units: str) -> str:
    if hole.arrangement == "single":
        description = f"1 hole with {_dimension(hole.d, units)} diameter"
    else:
        description = (
            f"{hole.count} holes with {_dimension(hole.d, units)} diameter in a line, "
            f"spaced {_dimension(hole.spacing, units)} apart"
        )
    if hole.anchor is not None:
        first, second = hole.anchor.offset
        description += (
            f", anchored on the {hole.anchor.face} face at in-plane offsets "
            f"{_dimension(first, units)} and {_dimension(second, units)}"
        )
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
            f"width {_dimension(spec.W, spec.units)}, and thickness "
            f"{_dimension(spec.T, spec.units)}."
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
        holes = "; ".join(_describe_hole(hole, spec.units) for hole in spec.holes)
        prompt += f" Hole requirements: {holes}."
    else:
        prompt += " It has no holes."
    if spec.notes:
        prompt += f" {spec.notes}"

    if noise:
        noise_rng = random.Random(0) if rng is None else rng
        prompt = noise_rng.choice(("Please ", "Could you ", "Kindly ")) + prompt
    return prompt
