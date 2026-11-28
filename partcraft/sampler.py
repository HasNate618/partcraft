"""Deterministic, offline-only PartSpec sampling."""

from __future__ import annotations

import math
import random

from partcraft.specs import PartSpec

_KINDS = ("plate", "block", "l_bracket", "u_bracket")
_HOLE_DIAMETERS = (2.5, 3.0, 3.4, 4.0, 5.0, 6.0)
_DEFAULT_USE_CASES = {
    "plate": "a flat plate",
    "block": "a solid block",
    "l_bracket": "an L-bracket",
    "u_bracket": "a U-bracket",
}

SERVO_SPEC_DICT = {
    "kind": "u_bracket",
    "use_case": "mount a servo under a shelf",
    "units": "mm",
    "L": 60.0,
    "W": 48.0,
    "T": 4.0,
    "height": None,
    "arms": {
        "present": True,
        "height": 30.0,
        "thickness": 4.0,
        "gap": 40.0,
        "base": "bottom",
    },
    "holes": [
        {
            "d": 3.4,
            "count": 2,
            "arrangement": "line",
            "anchor": {"face": "Z+", "offset": [0.0, 0.0]},
            "spacing": 50.0,
            "direction": "Y",
        },
        {
            "d": 3.4,
            "count": 1,
            "arrangement": "single",
            "anchor": {"face": "X+", "offset": [0.0, 20.0]},
            "spacing": None,
            "direction": None,
        },
    ],
    "cuts": [],
    "print": {
        "intent": True,
        "printer": "prusa_mk4_checked-in-profile",
        "material": "PLA",
        "bed": [250.0, 210.0, 210.0],
        "mating": None,
    },
    "notes": "base mounting holes are 50 mm apart; one cross-arm hole through both arms",
    "missing": [],
}


def _sample_holes(rng: random.Random, length: int, direction: str) -> list[dict]:
    arrangement = rng.choice(("none", "single", "line"))
    if arrangement == "none":
        return []

    diameter = rng.choice(_HOLE_DIAMETERS)
    anchor = rng.choice((None, {"face": "Z+", "offset": [0.0, 0.0]}))
    if arrangement == "single":
        return [
            {
                "d": diameter,
                "count": 1,
                "arrangement": "single",
                "anchor": anchor,
                "spacing": None,
                "direction": None,
            }
        ]

    # Leave a 1 mm margin at each end and keep adjacent hole edges disjoint.
    max_count = min(4, int((length - 2.0) // diameter))
    count = rng.randint(2, max_count)
    min_spacing = math.ceil(diameter)
    max_spacing = int((length - diameter - 2.0) // (count - 1))
    spacing = rng.randint(min_spacing, max_spacing)
    return [
        {
            "d": diameter,
            "count": count,
            "arrangement": "line",
            "anchor": anchor,
            "spacing": spacing,
            "direction": direction,
        }
    ]


def _sample_part(rng: random.Random, kind: str, use_case: str) -> PartSpec:
    if kind in ("plate", "block"):
        length = rng.randint(20, 100)
        width = rng.randint(15, 80)
        thickness = rng.randint(2, 8)
        height = None
        direction = "X"
        arms = None
    elif kind == "l_bracket":
        length = rng.randint(25, 100)
        width = rng.randint(20, 80)
        thickness = rng.randint(3, 8)
        height = rng.randint(20, 80)
        direction = "X"
        arms = None
    else:
        gap = rng.randint(20, 60)
        arm_thickness = rng.randint(3, 6)
        arm_height = rng.randint(20, 60)
        length = rng.randint(40, 120)
        thickness = rng.randint(3, 8)
        width = gap + 2 * arm_thickness
        height = None
        direction = "Y"
        arms = {
            "present": True,
            "height": arm_height,
            "thickness": arm_thickness,
            "gap": gap,
            "base": "bottom",
        }

    return PartSpec.from_dict(
        {
            "kind": kind,
            "use_case": use_case,
            "units": "mm",
            "L": length,
            "W": width,
            "T": thickness,
            "height": height,
            "arms": arms,
            "holes": _sample_holes(rng, length, direction),
            "cuts": [],
            "print": {
                "intent": True,
                "printer": "prusa_mk4_checked-in-profile",
                "material": "PLA",
                "bed": [250.0, 210.0, 210.0],
                "mating": None,
            },
            "notes": "",
            "missing": [],
        }
    )


def sample_spec(
    rng: random.Random,
    *,
    kind: str | None = None,
    use_case: str | None = None,
) -> PartSpec:
    """Sample one valid spec using only the supplied random generator."""
    selected_kind = rng.choice(_KINDS) if kind is None else kind
    if selected_kind not in _KINDS:
        raise ValueError(f"unsupported part kind: {selected_kind!r}")
    selected_use_case = (
        _DEFAULT_USE_CASES[selected_kind] if use_case is None else use_case
    )
    return _sample_part(rng, selected_kind, selected_use_case)


def sample_specs(
    count: int,
    *,
    seed: int,
    kind: str | None = None,
) -> list[PartSpec]:
    """Sample a reproducible sequence, cycling families unless kind is fixed."""
    if count < 0:
        raise ValueError("sample count must be non-negative")
    if kind is not None and kind not in _KINDS:
        raise ValueError(f"unsupported part kind: {kind!r}")

    rng = random.Random(seed)
    return [
        sample_spec(rng, kind=_KINDS[index % len(_KINDS)] if kind is None else kind)
        for index in range(count)
    ]


def servo_mount_spec() -> PartSpec:
    """Return a fresh parse of the canonical servo-mount reference spec."""
    return PartSpec.from_dict(SERVO_SPEC_DICT)
