"""Typed, offline-only CAD specs and their reference data."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Self

_SUPPORTED_KINDS = ("plate", "block", "l_bracket", "u_bracket")
_SUPPORTED_FACES = ("X+", "X-", "Y+", "Y-", "Z+", "Z-")
_SUPPORTED_CUT_TYPES = ("slot", "rect", "pocket")
_SUPPORTED_DIRECTIONS = ("X", "Y", "Z")


def _positive_finite(value: float, field: str) -> None:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or value <= 0
        or not math.isfinite(value)
    ):
        raise ValueError(f"{field} must be a positive finite number")


def _finite_coordinate(value: float, field: str) -> None:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
    ):
        raise ValueError(f"{field} must be a finite number")


def _require_dict(data: dict, field: str) -> None:
    if not isinstance(data, dict):
        raise ValueError(f"{field} must be a dictionary")


@dataclass(frozen=True)
class Anchor:
    """A face and its two in-plane, part-frame coordinates."""

    face: str
    offset: list[float]

    def __post_init__(self) -> None:
        if self.face not in _SUPPORTED_FACES:
            raise ValueError(f"unsupported anchor face: {self.face!r}")
        if not isinstance(self.offset, list) or len(self.offset) != 2:
            raise ValueError("anchor offset must contain exactly two coordinates")
        for coordinate in self.offset:
            _finite_coordinate(coordinate, "anchor offset")

    @classmethod
    def from_dict(cls, data: dict) -> Self:
        _require_dict(data, "anchor")
        return cls(face=data["face"], offset=data["offset"])


@dataclass(frozen=True)
class HoleSpec:
    """A hole diameter, count, arrangement, and optional position anchor.

    ``direction`` is the in-plane part axis (``X``, ``Y``, or ``Z``) along which
    a line of holes is spaced. It is required for ``line`` arrangements -- even
    when the hole has no anchor -- and must be ``None`` for a single hole. When
    an anchor is present the direction must lie in the anchor face, not along
    its normal.
    """

    d: float
    count: int
    arrangement: str
    anchor: Anchor | None
    spacing: float | None
    direction: str | None

    def __post_init__(self) -> None:
        _positive_finite(self.d, "hole diameter")
        if isinstance(self.count, bool) or not isinstance(self.count, int) or self.count < 1:
            raise ValueError("hole count must be a positive integer")
        if self.arrangement == "line":
            if self.count < 2:
                raise ValueError("line holes require count >= 2")
            if self.spacing is None:
                raise ValueError("line holes require positive spacing")
            _positive_finite(self.spacing, "hole spacing")
            if self.direction not in _SUPPORTED_DIRECTIONS:
                raise ValueError(
                    f"line holes require a direction in {_SUPPORTED_DIRECTIONS}; "
                    f"got {self.direction!r}"
                )
            if self.anchor is not None and self.direction == self.anchor.face[0]:
                raise ValueError(
                    f"hole direction must lie in the {self.anchor.face} anchor face, "
                    "not along its normal"
                )
        elif self.arrangement == "single":
            if self.count != 1:
                raise ValueError("single holes require count == 1")
            if self.spacing is not None:
                raise ValueError("single holes must not have spacing")
            if self.direction is not None:
                raise ValueError("single holes must not have a direction")
        else:
            raise ValueError(f"unsupported hole arrangement: {self.arrangement!r}")

    @classmethod
    def from_dict(cls, data: dict) -> Self:
        _require_dict(data, "hole")
        anchor = data["anchor"]
        return cls(
            d=data["d"],
            count=data["count"],
            arrangement=data["arrangement"],
            anchor=None if anchor is None else Anchor.from_dict(anchor),
            spacing=data["spacing"],
            direction=data["direction"],
        )


@dataclass(frozen=True)
class CutSpec:
    """A rectangular cut with dimensions and an optional position anchor."""

    type: str
    L: float
    W: float
    depth: float
    anchor: Anchor | None

    def __post_init__(self) -> None:
        if self.type not in _SUPPORTED_CUT_TYPES:
            raise ValueError(f"unsupported cut type: {self.type!r}")
        _positive_finite(self.L, "cut L")
        _positive_finite(self.W, "cut W")
        _positive_finite(self.depth, "cut depth")

    @classmethod
    def from_dict(cls, data: dict) -> Self:
        _require_dict(data, "cut")
        anchor = data["anchor"]
        return cls(
            type=data["type"],
            L=data["L"],
            W=data["W"],
            depth=data["depth"],
            anchor=None if anchor is None else Anchor.from_dict(anchor),
        )


@dataclass(frozen=True)
class ArmsSpec:
    """The two arms of a U-bracket, including their clear interior gap."""

    present: bool
    height: float
    thickness: float
    gap: float
    base: str

    def __post_init__(self) -> None:
        if self.present is not True:
            raise ValueError("u_bracket arms must be present")
        _positive_finite(self.height, "arm height")
        _positive_finite(self.thickness, "arm thickness")
        _positive_finite(self.gap, "arm gap")
        if self.base not in ("bottom", "back"):
            raise ValueError(f"unsupported arm base: {self.base!r}")

    @classmethod
    def from_dict(cls, data: dict) -> Self:
        _require_dict(data, "arms")
        return cls(
            present=data["present"],
            height=data["height"],
            thickness=data["thickness"],
            gap=data["gap"],
            base=data["base"],
        )


@dataclass(frozen=True)
class PrintSpec:
    """Offline print intent and the checked-in printer profile details."""

    intent: bool
    printer: str
    material: str
    bed: list[float]
    mating: str | None

    def __post_init__(self) -> None:
        if not isinstance(self.intent, bool):
            raise ValueError("print intent must be a boolean")
        if not isinstance(self.bed, list) or len(self.bed) != 3:
            raise ValueError("print bed must contain exactly three dimensions")
        for dimension in self.bed:
            _positive_finite(dimension, "print bed dimension")

    @classmethod
    def from_dict(cls, data: dict) -> Self:
        _require_dict(data, "print")
        return cls(
            intent=data["intent"],
            printer=data["printer"],
            material=data["material"],
            bed=data["bed"],
            mating=data["mating"],
        )


@dataclass(frozen=True)
class PartSpec:
    """An offline reference spec; never consumed by the runtime pipeline.

    Canonical part frames (dimensions in ``units``):

    - plate, block, l_bracket: ``X=L``, ``Y=W``, ``Z=T``. An L-bracket's upright
      extends the part to an overall ``Z=height``.
    - u_bracket: ``X=W`` overall width, ``Y=L`` base length, ``Z=T + arms.height``.

    Anchor offsets are in-plane coordinates relative to the anchor face:

    - ``Z+``/``Z-``: ``[x, y]`` from the bounding-box centre; the hole axis is
      ``±Z``.
    - ``X+``/``X-``: ``[y, z]``, with ``y`` from the bounding-box centre and ``z``
      from the bottom face; the hole axis is ``±X``.
    - ``Y+``/``Y-``: ``[x, z]``, with ``x`` from the bounding-box centre and ``z``
      from the bottom face; the hole axis is ``±Y``.

    A single anchored hole is centred on the anchor projection. A line hole has
    ``count`` centres equally spaced by ``spacing`` and centred on the anchor
    projection, running along its stored ``direction``. Hole-axis sign is ignored
    because measurements canonicalise coaxial walls.
    """

    kind: str
    use_case: str
    units: str
    L: float
    W: float
    T: float
    height: float | None
    arms: ArmsSpec | None
    holes: list[HoleSpec]
    cuts: list[CutSpec]
    print: PrintSpec
    notes: str
    missing: list[str]

    def __post_init__(self) -> None:
        if self.kind not in _SUPPORTED_KINDS:
            raise ValueError(f"unsupported part kind: {self.kind!r}")
        if self.units != "mm":
            raise ValueError("spec units must be 'mm'")
        _positive_finite(self.L, "L")
        _positive_finite(self.W, "W")
        _positive_finite(self.T, "T")
        if self.kind == "l_bracket":
            if self.height is None:
                raise ValueError("l_bracket requires an overall height")
            _positive_finite(self.height, "height")
        elif self.height is not None:
            raise ValueError("height is only valid for l_bracket")
        if self.kind == "u_bracket":
            if not isinstance(self.arms, ArmsSpec):
                raise ValueError("u_bracket requires arms")
        elif self.arms is not None:
            raise ValueError("arms are only valid for u_bracket")

    @classmethod
    def from_dict(cls, data: dict) -> Self:
        _require_dict(data, "part spec")
        arms = data["arms"]
        return cls(
            kind=data["kind"],
            use_case=data["use_case"],
            units=data["units"],
            L=data["L"],
            W=data["W"],
            T=data["T"],
            height=data["height"],
            arms=None if arms is None else ArmsSpec.from_dict(arms),
            holes=[HoleSpec.from_dict(hole) for hole in data["holes"]],
            cuts=[CutSpec.from_dict(cut) for cut in data["cuts"]],
            print=PrintSpec.from_dict(data["print"]),
            notes=data["notes"],
            missing=data["missing"],
        )

    def to_dict(self) -> dict:
        """Return a JSON-compatible dictionary in schema field order."""
        return asdict(self)
