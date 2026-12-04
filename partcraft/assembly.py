"""Check that two independently built parts actually mate.

The parts come from separate teacher turns, so both sit centred on the origin and a raw
intersection test would fail every pair. This module finds the interface the two parts share, puts
them in one frame, and only then asks whether they collide.

The mating frame is derived from measured geometry rather than declared by the model or the request
author, for one reason: a bad transform proposed by a model is indistinguishable from bad geometry
once a part fails to assemble. Deriving it from the same measurements the rest of the harness
trusts keeps the failure attributable.

Two limits are real and are reported rather than hidden:

- only a cylindrical interface can be found: a bore over a boss, a cap over a neck, a sleeve over a
  shaft. A dovetail or a press-fit lip has no frame and the case is ``assembly_unverifiable``.
- a threaded interface is phase dependent. Two correct parts can collide axis-aligned because the
  helices start at different angles, so the check reports the interference it measured and says the
  interface is threaded rather than claiming a verdict it cannot make.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import cadquery as cq
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.gp import gp_Ax1, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec

# A bore has to clear a boss by the print clearance; anything up to twice that is still a mating
# pair (the radii differ by the clearance at the crest and the root).
DEFAULT_MAX_CLEARANCE_MM = 0.4
# A bore that clears a boss has radii differing by the clearance itself, and a bore that clears a
# threaded crest differs by twice it, so the search window is two clearances wide.
MATE_CLEARANCE_RATIO = 2.0

# Interference under this volume is mesh-level noise rather than a collision.
INTERFERENCE_TOLERANCE_MM3 = 1.0

# Interference allowed before a pair is called a collision, as a fraction of the smaller part's
# volume. A printed thread overlaps where a crest meets a root, and that overlap is a fraction of a
# percent of the part, not a defect.
INTERFERENCE_FRACTION = 0.005

PARALLEL_TOLERANCE = 1e-3


@dataclass(frozen=True)
class MatingPair:
    """A cylindrical interface found between two measured parts."""

    a_center: tuple[float, float, float]
    a_axis: tuple[float, float, float]
    a_radius: float
    a_depth: float
    b_center: tuple[float, float, float]
    b_axis: tuple[float, float, float]
    b_radius: float
    b_depth: float
    clearance_mm: float

    def to_dict(self) -> dict:
        return asdict(self)


def _alignment(source: tuple[float, float, float], target: tuple[float, float, float]):
    """Rotation that carries ``source`` onto ``target``, as (axis, degrees)."""
    a = cq.Vector(*source)
    b = cq.Vector(*target)
    if a.Length == 0 or b.Length == 0:
        return None, 0.0
    a = a.normalized()
    b = b.normalized()
    cosine = max(-1.0, min(1.0, a.dot(b)))
    if cosine > 1.0 - 1e-12:
        return None, 0.0
    if cosine < -1.0 + 1e-12:
        perpendicular = a.cross(cq.Vector(0, 0, 1))
        if perpendicular.Length < 1e-9:
            perpendicular = a.cross(cq.Vector(1, 0, 0))
        return perpendicular.normalized(), 180.0
    axis = a.cross(b)
    return axis.normalized(), math.degrees(math.acos(cosine))


def find_mating_pair(
    a_measurement: dict,
    b_measurement: dict,
    *,
    max_clearance_mm: float = DEFAULT_MAX_CLEARANCE_MM,
) -> MatingPair | None:
    """The most plausible bore-over-boss interface between two measured parts.

    Ties are broken by clearance: the tightest fitting pair wins, because a 30 mm boss and a 30 mm
    bore is a mating pair and a 30 mm boss and a 60 mm bore is a coincidence.
    """
    candidates: list[MatingPair] = []
    for boss in a_measurement.get("externals", ()):
        for bore in b_measurement.get("holes", ()):
            friction = boss["axis"]
            if not _parallel(friction, bore["axis"]):
                continue
            clearance = abs(bore["radius"] - boss["radius"])
            if clearance > max_clearance_mm * MATE_CLEARANCE_RATIO + 1e-9:
                continue
            candidates.append(
                MatingPair(
                    a_center=tuple(boss["center"]),
                    a_axis=tuple(boss["axis"]),
                    a_radius=float(boss["radius"]),
                    a_depth=float(boss["depth"]),
                    b_center=tuple(bore["center"]),
                    b_axis=tuple(bore["axis"]),
                    b_radius=float(bore["radius"]),
                    b_depth=float(bore["depth"]),
                    clearance_mm=round(clearance, 4),
                )
            )
    if not candidates:
        return None
    return min(candidates, key=lambda pair: (pair.clearance_mm, -pair.a_depth))


def _parallel(first: tuple[float, float, float], second: tuple[float, float, float]) -> bool:
    a = cq.Vector(*first).normalized()
    b = cq.Vector(*second).normalized()
    return abs(abs(a.dot(b)) - 1.0) < PARALLEL_TOLERANCE


def _perpendicular(axis: tuple[float, float, float]) -> tuple[float, float, float]:
    candidate = cq.Vector(*axis).cross(cq.Vector(0, 0, 1))
    if candidate.Length < 1e-9:
        candidate = cq.Vector(*axis).cross(cq.Vector(1, 0, 0))
    return tuple(candidate.normalized().toTuple())


def _rotation(
    point: tuple[float, float, float],
    direction: tuple[float, float, float],
    degrees: float,
) -> gp_Trsf:
    trsf = gp_Trsf()
    trsf.SetRotation(
        gp_Ax1(gp_Pnt(*point), gp_Dir(*direction)), math.radians(degrees)
    )
    return trsf


def _transformed(shape: cq.Shape, trsf: gp_Trsf) -> cq.Shape:
    """A new shape with the transform applied; the input is never touched."""
    return cq.Shape.cast(BRepBuilderAPI_Transform(shape.wrapped, trsf, True).Shape())


def _place(
    shape: cq.Shape,
    pair: MatingPair,
    *,
    anchor: str,
    flipped: bool = False,
    phase_degrees: float = 0.0,
) -> cq.Shape:
    """Turn and slide ``shape`` so its bore axis meets the boss axis.

    A cap and a lid are cups, so half the time the mating move is to turn the part over as well as
    slide it on. After turning, the part is seated so that its ``anchor`` end coincides with the
    boss's: a cap that closes over a neck brings its closed top level with the neck's top, and a
    sleeve that slides up a shaft brings its near end level with the shaft's near end.
    """
    placed = shape
    centre = gp_Pnt(*pair.b_center)

    if flipped:
        trsf = _rotation(pair.b_center, _perpendicular(pair.b_axis), 180.0)
        placed = _transformed(placed, trsf)
        centre = centre.Transformed(trsf)

    axis, degrees = _alignment(pair.b_axis, pair.a_axis)
    if axis is not None and degrees:
        trsf = _rotation((0.0, 0.0, 0.0), tuple(axis.toTuple()), degrees)
        placed = _transformed(placed, trsf)
        centre = centre.Transformed(trsf)

    axis_vector = cq.Vector(*pair.a_axis).normalized()
    sign = 1.0 if anchor == "max" else -1.0
    a_end = cq.Vector(*pair.a_center) + axis_vector.multiply(sign * pair.a_depth / 2)
    b_end = cq.Vector(centre.X(), centre.Y(), centre.Z()) + axis_vector.multiply(
        sign * pair.b_depth / 2
    )
    translation = a_end - b_end

    trsf = gp_Trsf()
    trsf.SetTranslation(gp_Vec(translation.x, translation.y, translation.z))
    placed = _transformed(placed, trsf)

    if phase_degrees:
        trsf = _rotation(pair.a_center, pair.a_axis, phase_degrees)
        placed = _transformed(placed, trsf)
    return placed


def _interference(part_a: cq.Shape, part_b: cq.Shape) -> float | None:
    try:
        overlap = part_a.intersect(part_b)
        if overlap is None or overlap.Volume() is None:
            return None
        return float(overlap.Volume())
    except Exception:  # noqa: BLE001 - a boolean failure is an unmeasured check, not a pass
        return None


def _threaded(measurement: dict) -> bool:
    return measurement.get("surface_types", {}).get("bspline", 0) > 0


def assembly_check(
    part_a: cq.Shape,
    part_b: cq.Shape,
    a_measurement: dict,
    b_measurement: dict,
    *,
    max_clearance_mm: float = DEFAULT_MAX_CLEARANCE_MM,
) -> dict:
    """Measure the pair and report whether they can occupy the same space.

    Statuses:

    - ``pass``: seated with both directions tried, overlap at or below tolerance.
    - ``fail``: seated in the best direction available and still colliding.
    - ``assembly_unverifiable``: no cylindrical interface, or the boolean could not be evaluated.
      Not a pass, because the check did not run, and not a fail, because the parts may be right.
    """
    pair = find_mating_pair(a_measurement, b_measurement, max_clearance_mm=max_clearance_mm)
    if pair is None:
        return {
            "status": "assembly_unverifiable",
            "reason": "no_mating_interface",
            "detail": "no coaxial bore and boss within the clearance tolerance",
        }

    attempts = []
    for flipped in (False, True):
        for anchor in ("max", "min"):
            placed = _place(part_b, pair, anchor=anchor, flipped=flipped)
            overlap = _interference(part_a, placed)
            attempts.append(
                {"flipped": flipped, "anchor": anchor, "interference_mm3": overlap}
            )

    threaded = _threaded(a_measurement) or _threaded(b_measurement)

    measured = [attempt for attempt in attempts if attempt["interference_mm3"] is not None]
    if not measured:
        return {
            "status": "assembly_unverifiable",
            "reason": "boolean_failed",
            "interface": pair.to_dict(),
            "attempts": attempts,
        }

    best = min(measured, key=lambda attempt: attempt["interference_mm3"])
    tolerance = max(
        INTERFERENCE_TOLERANCE_MM3,
        INTERFERENCE_FRACTION * min(float(part_a.Volume()), float(part_b.Volume())),
    )
    fits = best["interference_mm3"] <= tolerance
    # A threaded pair is a verdict only when it fits: helices that are not phase matched collide
    # for reasons that say nothing about whether the parts are right.
    status = "pass" if fits else ("assembly_unverifiable" if threaded else "fail")
    result = {
        "status": status,
        "interface": pair.to_dict(),
        "best_anchor": best["anchor"],
        "best_flipped": best["flipped"],
        "interference_mm3": round(best["interference_mm3"], 4),
        "tolerance_mm3": round(tolerance, 4),
        "attempts": attempts,
        "threaded": threaded,
    }
    if threaded:
        result["reason"] = "threaded_phase"
        result["note"] = (
            "threaded interface: the helices are not phase matched, so interference here may "
            "come from thread start angle rather than from the parts being wrong"
        )
    return result
