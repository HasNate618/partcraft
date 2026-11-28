"""Deterministic, offline assertion of a ``PartSpec`` against measured geometry.

This module is the offline answer key: nothing on the runtime path imports it,
and it never touches CadQuery, the filesystem, or a subprocess. Callers supply
the measurement dictionary produced by ``partcraft.measure.measure_solid``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

from partcraft.specs import Anchor, HoleSpec, PartSpec

Status = Literal["pass", "fail", "unasserted"]

BBOX_ABSOLUTE_TOLERANCE_MM = 0.5
BBOX_RELATIVE_TOLERANCE = 0.01
VOLUME_RELATIVE_TOLERANCE = 0.03
HOLE_DIAMETER_TOLERANCE_MM = 0.1
HOLE_POSITION_TOLERANCE_MM = 0.5

_IN_PLANE_AXES = {"X": ("y", "z"), "Y": ("x", "z"), "Z": ("x", "y")}
_COORDINATE_INDEX = {"x": 0, "y": 1, "z": 2}
_AXIS_VECTORS = {"X": (1.0, 0.0, 0.0), "Y": (0.0, 1.0, 0.0), "Z": (0.0, 0.0, 1.0)}
_AXIS_TOLERANCE = 1e-6


@dataclass(frozen=True)
class Check:
    """One named assertion with the values that produced its status."""

    name: str
    status: Status
    expected: object
    actual: object

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "status": self.status,
            "expected": _plain(self.expected),
            "actual": _plain(self.actual),
        }


@dataclass(frozen=True)
class SpecCheck:
    """The ordered checks for one spec and their aggregate verdict."""

    status: Status
    passed: bool
    checks: tuple[Check, ...]
    unasserted: tuple[str, ...]

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "passed": self.passed,
            "checks": [check.to_dict() for check in self.checks],
            "unasserted": list(self.unasserted),
        }


def _plain(value: object) -> object:
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    return value


def _spec_check(checks: list[Check]) -> SpecCheck:
    unasserted = tuple(sorted({check.name for check in checks if check.status == "unasserted"}))
    if any(check.status == "fail" for check in checks):
        status: Status = "fail"
    elif unasserted:
        status = "unasserted"
    else:
        status = "pass"
    return SpecCheck(
        status=status,
        passed=status == "pass",
        checks=tuple(checks),
        unasserted=unasserted,
    )


def _is_number(value: object) -> bool:
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(value)
    )


def _is_sequence3(value: object) -> bool:
    return (
        isinstance(value, (list, tuple))
        and len(value) == 3
        and all(_is_number(item) for item in value)
    )


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _axis_matches(vector: object, axis: str) -> bool:
    """Match an axis-aligned unit vector, ignoring the canonicalised sign."""
    if not _is_sequence3(vector):
        return False
    return all(
        abs(abs(component) - expected) <= _AXIS_TOLERANCE
        for component, expected in zip(vector, _AXIS_VECTORS[axis], strict=True)
    )


def _axis_is_unit(vector: object) -> bool:
    if not _is_sequence3(vector):
        return False
    norm = math.sqrt(sum(component * component for component in vector))
    return math.isclose(norm, 1.0, abs_tol=_AXIS_TOLERANCE)


def _measurement_error(measurement: dict) -> str | None:
    if measurement.get("units") != "mm":
        return "units must be 'mm'"
    if not _is_int(measurement.get("solid_count")):
        return "solid_count must be an integer"
    if not isinstance(measurement.get("valid"), bool):
        return "valid must be a boolean"
    if not isinstance(measurement.get("watertight"), bool):
        return "watertight must be a boolean"
    if not _is_number(measurement.get("volume_mm3")):
        return "volume_mm3 must be a finite number"
    bbox = measurement.get("bbox_mm")
    if not isinstance(bbox, dict):
        return "bbox_mm must be a dictionary"
    for axis in ("x", "y", "z"):
        if not _is_number(bbox.get(axis)):
            return f"bbox_mm.{axis} must be a finite number"
    for bound in ("min", "max"):
        if not _is_sequence3(bbox.get(bound)):
            return f"bbox_mm.{bound} must be three finite numbers"
    holes = measurement.get("holes")
    if not isinstance(holes, list):
        return "holes must be a list"
    if not _is_int(measurement.get("hole_count")):
        return "hole_count must be an integer"
    if measurement["hole_count"] != len(holes):
        return "hole_count must match the number of measured holes"
    for index, hole in enumerate(holes):
        if not isinstance(hole, dict):
            return f"holes[{index}] must be a dictionary"
        if not _is_sequence3(hole.get("center")):
            return f"holes[{index}].center must be three finite numbers"
        if not _axis_is_unit(hole.get("axis")):
            return f"holes[{index}].axis must be a unit vector"
        if not _is_number(hole.get("radius")) or hole["radius"] <= 0:
            return f"holes[{index}].radius must be a positive finite number"
        if not _is_number(hole.get("depth")) or hole["depth"] < 0:
            return f"holes[{index}].depth must be a non-negative finite number"
        if not _is_number(hole.get("drilled_depth")) or hole["drilled_depth"] < 0:
            return f"holes[{index}].drilled_depth must be a non-negative finite number"
    return None


def _bbox_tolerance(expected: float) -> float:
    return max(BBOX_ABSOLUTE_TOLERANCE_MM, abs(expected) * BBOX_RELATIVE_TOLERANCE)


def _expected_volume(spec: PartSpec) -> float | None:
    """Return the nominal solid volume, or ``None`` when holes/cuts hide it.

    A hole's extent along its axis is not part of the spec, so a holed or cut
    part has no determinate expected volume. The derived ``volume`` check is
    then omitted rather than reported as unasserted.
    """
    if spec.holes or spec.cuts:
        return None
    if spec.kind in ("plate", "block"):
        return spec.L * spec.W * spec.T
    if spec.kind == "l_bracket":
        return spec.L * spec.W * spec.T + spec.T * spec.W * (spec.height - spec.T)
    arms = spec.arms
    return spec.W * spec.L * spec.T + 2 * arms.thickness * spec.L * arms.height


def _volume_check(spec: PartSpec, measured_volume: float) -> Check | None:
    expected = _expected_volume(spec)
    if expected is None:
        return None
    tolerance = abs(expected) * VOLUME_RELATIVE_TOLERANCE
    return Check(
        name="volume",
        status="pass" if abs(measured_volume - expected) <= tolerance else "fail",
        expected=expected,
        actual=measured_volume,
    )


def _bbox_check(spec: PartSpec, bbox: dict) -> Check:
    measured = {"x": bbox["x"], "y": bbox["y"], "z": bbox["z"]}
    if spec.kind == "u_bracket":
        expected_values = sorted([spec.L, spec.W])
        actual_values = sorted([measured["x"], measured["y"]])
        fits = all(
            abs(actual - expected) <= _bbox_tolerance(expected)
            for actual, expected in zip(actual_values, expected_values, strict=True)
        )
        return Check(
            name="bbox_dimensions",
            status="pass" if fits else "fail",
            expected={"horizontal": expected_values},
            actual={"horizontal": actual_values},
        )

    expected = {"x": spec.L, "y": spec.W}
    if spec.kind in ("plate", "block"):
        expected["z"] = spec.T
    fits = all(
        abs(measured[axis] - expected[axis]) <= _bbox_tolerance(expected[axis])
        for axis in expected
    )
    return Check(
        name="bbox_dimensions",
        status="pass" if fits else "fail",
        expected=expected,
        actual={axis: measured[axis] for axis in expected},
    )


def _u_bracket_gap_check(spec: PartSpec, bbox: dict) -> Check:
    """Measure the clear gap across whichever horizontal axis carries the arms."""
    thickness = spec.arms.thickness
    outer = min((bbox["x"], bbox["y"]), key=lambda value: abs(value - spec.W))
    measured_gap = outer - 2 * thickness
    return Check(
        name="u_bracket_gap",
        status="pass" if abs(measured_gap - spec.arms.gap) <= _bbox_tolerance(spec.arms.gap)
        else "fail",
        expected=spec.arms.gap,
        actual=measured_gap,
    )


def _diameter_matches(hole: dict, diameter: float) -> bool:
    return abs(2 * hole["radius"] - diameter) <= HOLE_DIAMETER_TOLERANCE_MM


def _hole_count_check(spec: PartSpec, measurement: dict) -> Check:
    expected = sum(hole.count for hole in spec.holes)
    return Check(
        name="hole_count",
        status="pass" if measurement["hole_count"] == expected else "fail",
        expected=expected,
        actual=measurement["hole_count"],
    )


def _hole_diameter_check(
    index: int, hole: HoleSpec, remaining: list[float]
) -> tuple[Check, list[float]]:
    """Claim up to ``hole.count`` measured diameters, nearest match first."""
    pool = list(remaining)
    claimed: list[float] = []
    while len(claimed) < hole.count:
        matches = [
            diameter
            for diameter in pool
            if abs(diameter - hole.d) <= HOLE_DIAMETER_TOLERANCE_MM
        ]
        if not matches:
            break
        nearest = min(matches, key=lambda diameter: abs(diameter - hole.d))
        pool.remove(nearest)
        claimed.append(nearest)
    return (
        Check(
            name=f"hole_diameter[{index}]",
            status="pass" if len(claimed) == hole.count else "fail",
            expected={"count": hole.count, "diameter": hole.d},
            actual={"count": len(claimed), "claimed": claimed, "remaining": pool},
        ),
        pool,
    )


def _hole_axis_check(index: int, hole: HoleSpec, measurement: dict) -> Check:
    if hole.anchor is None:
        return Check(f"hole_axis[{index}]", "unasserted", None, None)
    axis = hole.anchor.face[0]
    matching = [
        measured
        for measured in measurement["holes"]
        if _diameter_matches(measured, hole.d) and _axis_matches(measured["axis"], axis)
    ]
    expected = {"count": hole.count, "axis": axis}
    actual = {
        "count": len(matching),
        "axes": [
            list(measured["axis"])
            for measured in measurement["holes"]
            if _diameter_matches(measured, hole.d)
        ],
    }
    return Check(
        name=f"hole_axis[{index}]",
        status="pass" if len(matching) >= hole.count else "fail",
        expected=expected,
        actual=actual,
    )


def _line_group(hole: HoleSpec, measurement: dict) -> list[dict] | None:
    """Return the measured holes belonging to one line, or ``None`` if ambiguous.

    An anchor narrows the group to the anchored face's axis. Without an anchor
    only the diameter identifies the group, so a size mismatch is treated as
    ambiguous rather than guessed.
    """
    candidates = [
        measured
        for measured in measurement["holes"]
        if _diameter_matches(measured, hole.d)
    ]
    if hole.anchor is not None:
        axis = hole.anchor.face[0]
        candidates = [
            measured for measured in candidates if _axis_matches(measured["axis"], axis)
        ]
    return candidates if len(candidates) == hole.count else None


def _line_cross_indices(hole: HoleSpec) -> list[int]:
    """Return the anchored line's in-plane axes perpendicular to its direction."""
    in_plane = _IN_PLANE_AXES[hole.anchor.face[0]]
    return [
        _COORDINATE_INDEX[axis] for axis in in_plane if axis != hole.direction.lower()
    ]


def _line_direction_check(index: int, hole: HoleSpec, measurement: dict) -> Check:
    group = _line_group(hole, measurement)
    if group is None:
        return Check(f"hole_line_direction[{index}]", "unasserted", hole.direction, None)
    centres = [measured["center"] for measured in group]
    spreads = [
        max(point[coordinate] for point in centres)
        - min(point[coordinate] for point in centres)
        for coordinate in range(3)
    ]
    if hole.anchor is None:
        # Hole depth is not in the spec, so the axial coordinate may differ
        # between centres. A 3D line therefore varies along at most one axis;
        # at least two of the three spreads must agree.
        collinear = sum(
            spread <= HOLE_POSITION_TOLERANCE_MM for spread in spreads
        ) >= 2
    else:
        collinear = all(
            spreads[coordinate] <= HOLE_POSITION_TOLERANCE_MM
            for coordinate in _line_cross_indices(hole)
        )
    return Check(
        name=f"hole_line_direction[{index}]",
        status="pass" if collinear else "fail",
        expected=hole.direction,
        actual={"spreads_mm": spreads},
    )


def _line_spacing_check(index: int, hole: HoleSpec, measurement: dict) -> Check:
    group = _line_group(hole, measurement)
    if group is None:
        return Check(f"hole_spacing[{index}]", "unasserted", hole.spacing, None)
    direction_index = "XYZ".index(hole.direction)
    ordered = sorted(group, key=lambda measured: measured["center"][direction_index])
    spacings = [
        ordered[position + 1]["center"][direction_index]
        - ordered[position]["center"][direction_index]
        for position in range(len(ordered) - 1)
    ]
    fits = len(spacings) == hole.count - 1 and all(
        abs(spacing - hole.spacing) <= HOLE_POSITION_TOLERANCE_MM for spacing in spacings
    )
    return Check(
        name=f"hole_spacing[{index}]",
        status="pass" if fits else "fail",
        expected=hole.spacing,
        actual=spacings,
    )


def _anchor_origin(anchor: Anchor, bbox: dict) -> tuple[float, float, float]:
    """Resolve an anchor to the part frame documented in ``partcraft.specs``."""
    first, second = anchor.offset
    min_x, min_y, min_z = bbox["min"]
    max_x, max_y, _ = bbox["max"]
    centre_x = (min_x + max_x) / 2
    centre_y = (min_y + max_y) / 2
    if anchor.face.startswith("Z"):
        return (centre_x + first, centre_y + second, 0.0)
    if anchor.face.startswith("X"):
        return (0.0, centre_y + first, min_z + second)
    return (centre_x + first, 0.0, min_z + second)


def _expected_centres(hole: HoleSpec, bbox: dict) -> list[tuple[float, float, float]]:
    origin = list(_anchor_origin(hole.anchor, bbox))
    if hole.arrangement == "single":
        return [tuple(origin)]
    direction_index = "XYZ".index(hole.direction)
    centres = []
    for position in range(hole.count):
        centre = list(origin)
        centre[direction_index] += (position - (hole.count - 1) / 2) * hole.spacing
        centres.append(tuple(centre))
    return centres


def _hole_position_checks(
    first_index: int, hole: HoleSpec, measurement: dict
) -> list[Check]:
    """Compare each expected centre's anchor-plane coordinates.

    The coordinate along the hole axis is the midpoint of the measured extent;
    the spec records no hole depth, so asserting it would invent information.
    Each physical hole gets its own index so a line's positions cannot collapse
    into a single name-keyed fact.
    """
    if hole.anchor is None:
        return [
            Check(f"hole_position[{first_index + position}]", "unasserted", None, None)
            for position in range(hole.count)
        ]
    in_plane = _IN_PLANE_AXES[hole.anchor.face[0]]
    coordinate_indices = [_COORDINATE_INDEX[axis] for axis in in_plane]
    expected = [
        [centre[coordinate_index] for coordinate_index in coordinate_indices]
        for centre in _expected_centres(hole, measurement["bbox_mm"])
    ]
    candidates = [
        measured
        for measured in measurement["holes"]
        if _diameter_matches(measured, hole.d)
        and _axis_matches(measured["axis"], hole.anchor.face[0])
    ]
    used: set[int] = set()
    checks: list[Check] = []
    for offset, wanted in enumerate(expected):
        actual: list[float] | None = None
        for candidate_index, measured in enumerate(candidates):
            if candidate_index in used:
                continue
            candidate = [
                measured["center"][coordinate_index]
                for coordinate_index in coordinate_indices
            ]
            if all(
                abs(value - want) <= HOLE_POSITION_TOLERANCE_MM
                for value, want in zip(candidate, wanted, strict=True)
            ):
                used.add(candidate_index)
                actual = candidate
                break
        checks.append(
            Check(
                name=f"hole_position[{first_index + offset}]",
                status="pass" if actual is not None else "fail",
                expected=[wanted],
                actual=[] if actual is None else [actual],
            )
        )
    return checks


def check_spec(spec: PartSpec, measurement: dict | None) -> SpecCheck:
    """Compare ``spec`` with a measured-solid dictionary in a fixed order.

    A missing measurement fails closed. A malformed measurement fails the
    ``measurement_malformed`` check and stops: no later assertion is allowed to
    pass by omission.
    """
    checks: list[Check] = []
    if measurement is None:
        checks.append(Check("measurement_present", "fail", "measurement dictionary", None))
        return _spec_check(checks)
    if not isinstance(measurement, dict):
        checks.append(
            Check(
                "measurement_present",
                "pass",
                "measurement dictionary",
                type(measurement).__name__,
            )
        )
        checks.append(
            Check("measurement_malformed", "fail", "valid measurement dictionary", None)
        )
        return _spec_check(checks)

    checks.append(
        Check("measurement_present", "pass", "measurement dictionary", type(measurement).__name__)
    )
    error = _measurement_error(measurement)
    checks.append(
        Check(
            "measurement_malformed",
            "pass" if error is None else "fail",
            "valid measurement dictionary",
            error,
        )
    )
    if error is not None:
        return _spec_check(checks)

    bbox = measurement["bbox_mm"]
    checks.append(
        Check(
            name="solid_count",
            status="pass" if measurement["solid_count"] == 1 else "fail",
            expected=1,
            actual=measurement["solid_count"],
        )
    )
    checks.append(
        Check("valid", "pass" if measurement["valid"] else "fail", True, measurement["valid"])
    )
    checks.append(
        Check(
            "watertight",
            "pass" if measurement["watertight"] else "fail",
            True,
            measurement["watertight"],
        )
    )
    checks.append(
        Check(
            "positive_volume",
            "pass" if measurement["volume_mm3"] > 0 else "fail",
            "> 0 mm^3",
            measurement["volume_mm3"],
        )
    )
    volume_check = _volume_check(spec, measurement["volume_mm3"])
    if volume_check is not None:
        checks.append(volume_check)
    for axis in ("x", "y", "z"):
        checks.append(
            Check(
                f"bbox_{axis}",
                "pass" if bbox[axis] > 0 else "fail",
                "> 0 mm",
                bbox[axis],
            )
        )
    checks.append(_bbox_check(spec, bbox))
    if spec.kind == "l_bracket":
        checks.append(
            Check(
                "l_bracket_height",
                "pass"
                if abs(bbox["z"] - spec.height) <= _bbox_tolerance(spec.height)
                else "fail",
                spec.height,
                bbox["z"],
            )
        )
    if spec.kind == "u_bracket":
        checks.append(_u_bracket_gap_check(spec, bbox))
        expected_height = spec.T + spec.arms.height
        checks.append(
            Check(
                "u_bracket_height",
                "pass"
                if abs(bbox["z"] - expected_height) <= _bbox_tolerance(expected_height)
                else "fail",
                expected_height,
                bbox["z"],
            )
        )
    checks.append(_hole_count_check(spec, measurement))
    remaining_diameters = sorted(2 * item["radius"] for item in measurement["holes"])
    for index, hole in enumerate(spec.holes):
        diameter_check, remaining_diameters = _hole_diameter_check(
            index, hole, remaining_diameters
        )
        checks.append(diameter_check)
    for index, hole in enumerate(spec.holes):
        checks.append(_hole_axis_check(index, hole, measurement))
    for index, hole in enumerate(spec.holes):
        if hole.arrangement == "line":
            checks.append(_line_direction_check(index, hole, measurement))
    for index, hole in enumerate(spec.holes):
        if hole.arrangement == "line":
            checks.append(_line_spacing_check(index, hole, measurement))
    position_index = 0
    for hole in spec.holes:
        checks.extend(_hole_position_checks(position_index, hole, measurement))
        position_index += hole.count
    return _spec_check(checks)
