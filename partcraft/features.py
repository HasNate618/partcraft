"""Kernel predicates for the features a picture cannot prove.

A vision-language judge asked whether a bore is blind and the top is closed answers from whatever
census it was handed, so a wrong solid becomes a confident wrong verdict. These predicates answer
from geometry instead, which leaves the judge with the two questions it is actually good at: form
and intent.

Everything here is measured on the solid. Nothing is read from the program that built it, and no
predicate raises on a shape it cannot judge: a report with ``notes`` says so instead.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, dataclass

import cadquery as cq

from partcraft.measure import measure_solid

# A closed wall fills the section, an open bore leaves an annulus. Anything past this factor is a
# section that changed from one to the other, far beyond the wobble of a chamfer or a knurl.
CLOSED_END_AREA_RATIO = 1.8

# A helical ridge crossing a slice plane swells and shrinks the section. Five percent is above the
# noise of tessellated cutters and below the swing of a real thread.
THREAD_AREA_RATIO = 1.05

# A slice that reads within a few percent of a full section is inside an end wall, not the bore:
# a knurl or a chamfer shaves a little off a wall, it does not halve it.
FULL_SECTION_SHARE = 0.9

SLAB_MM = 0.02
# Sections at these fractions of the height. The ends sit at 5 and 95 percent so a chamfer cannot
# stand in for a wall, and the slices between them are where a thread ridge shows up.
SLICE_FRACTIONS = (0.05, 0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.95)


@dataclass(frozen=True)
class FeatureReport:
    """Measured form features, plus the numbers behind each judgement.

    ``notes`` carries both the reasoning and anything the kernel refused to judge, so a caller can
    tell "this part has no thread" from "this part could not be measured".
    """

    closed_end: str
    blind_bore: bool
    bore_depth_mm: float
    thread_like: bool
    thread_evidence: dict
    hole_count: int
    hole_diameters_mm: list[float]
    surface_census: dict
    cross_section_mm2: list[tuple[float, float]]
    notes: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


def slice_areas(
    shape: cq.Shape,
    heights_mm: Sequence[float],
    slab_mm: float = SLAB_MM,
) -> list[tuple[float, float]]:
    """Section area at each absolute height, as ``(z_mm, area_mm2)``.

    The section is the solid intersected with a slab 2x the bounding box wide and ``slab_mm``
    thick, and the slab's ``Area`` is halved because it counts both cut faces plus a side band
    around the perimeter. Halving is therefore an approximation that overstates the section by
    roughly perimeter times thickness; at 0.02 mm that is a fraction of a percent on a 65 mm cap,
    and it cancels in every ratio these predicates take.

    A slab that meets no material reports 0.0 rather than a missing height, so a caller can probe
    past an end or across a void without branching.
    """
    bounds = shape.BoundingBox()
    xlen = max(float(bounds.xlen), slab_mm)
    ylen = max(float(bounds.ylen), slab_mm)
    areas: list[tuple[float, float]] = []
    for z in heights_mm:
        slab = cq.Solid.makeBox(
            2 * xlen,
            2 * ylen,
            slab_mm,
            cq.Vector(
                float(bounds.xmin) - xlen / 2,
                float(bounds.ymin) - ylen / 2,
                z - slab_mm / 2,
            ),
        )
        piece = shape.intersect(slab)
        area = 0.0 if piece is None or piece.Volume() <= 0.0 else piece.Area() / 2.0
        areas.append((round(z, 3), round(area, 3)))
    return areas


def _unjudged(measurement: dict | None, note: str) -> FeatureReport:
    """A report that refuses to judge, keeping whatever the measurement already knew.

    Booleans are false here not because the features are absent but because they were not looked
    for; the note is what tells the two apart.
    """
    holes = measurement.get("holes", []) if measurement else []
    return FeatureReport(
        closed_end="none",
        blind_bore=False,
        bore_depth_mm=0.0,
        thread_like=False,
        thread_evidence={},
        hole_count=int(measurement.get("hole_count", len(holes))) if measurement else 0,
        hole_diameters_mm=[round(2 * hole["radius"], 3) for hole in holes],
        surface_census=dict(measurement.get("surface_types", {})) if measurement else {},
        cross_section_mm2=[],
        notes=[note],
    )


def _is_blind(hole: dict, tolerance_mm: float = 0.1) -> bool:
    """True when material stopped a drill short of the depth it would have reached.

    ``measure_solid`` reports both the bore's actual ``depth`` and the ``drilled_depth`` of the
    cylinder it found. A through hole reports the same number twice; a bore under a closed wall
    reports a drilled depth longer than the depth, because the drill would have carried on into
    the wall. Comparing those two is the only per-hole evidence that separates a blind bore from
    a through hole, and inferring it from the shape instead is what made an L-bracket's four
    through holes come back as a blind bore.
    """
    depth = hole.get("depth")
    drilled = hole.get("drilled_depth")
    if depth is None or drilled is None:
        return False
    return float(drilled) - float(depth) > tolerance_mm


def _closed_end(cross: list[tuple[float, float]], notes: list[str]) -> str:
    """Which end of the profile carries a wall, from the areas of the two end slices.

    A cap sliced near its closed top shows the full disc and near its open rim the annulus of the
    wall; that factor is the whole test. When the two ends match but the middle is empty, both ends
    are walls. When the two ends match and the middle matches too, nothing separates them: a plate
    with a through hole and a plain box both land there.
    """
    low_area, high_area = cross[0][1], cross[-1][1]
    smallest, largest = min(low_area, high_area), max(low_area, high_area)
    if smallest <= 0.0:
        notes.append("an end slice met no material, so neither end could be called closed")
        return "none"

    ratio = largest / smallest
    notes.append(
        f"end slice areas {low_area:.1f} and {high_area:.1f} mm2 at z={cross[0][0]:g} and "
        f"z={cross[-1][0]:g} give a ratio of {ratio:.2f}"
    )
    if ratio >= CLOSED_END_AREA_RATIO:
        return "+Z" if high_area >= low_area else "-Z"

    interior = [area for _, area in cross[1:-1]]
    if interior and smallest >= CLOSED_END_AREA_RATIO * min(interior):
        notes.append("both ends are full sections over an empty middle, so both carry a wall")
        return "both"
    return "none"


def _closed_wall_mm(
    cross: list[tuple[float, float]],
    closed_end: str,
    box: dict,
    notes: list[str],
) -> float:
    """Thickness of material under the closed end, taken from the section profile.

    The slices are 10 percent of the height apart, so the wall can only be bracketed: the last
    slice that is still full material and the first that is not. The middle of that band is the
    best single number the profile holds, and the band itself goes into ``notes`` so nobody reads
    more precision into it than the slicing supports.
    """
    closed_area = cross[-1][1] if closed_end == "+Z" else cross[0][1]
    interior = [area for _, area in cross[1:-1]]
    smallest_interior = min(interior) if interior else closed_area
    # Halfway between an open section and a full one: far enough from both that a knurl or a bore
    # narrower than half the section still lands on the right side of the line.
    outline = 0.5 * (closed_area + smallest_interior)

    if closed_end == "+Z":
        end = float(box["max"][2])
        walls = [(end - z, area) for z, area in reversed(cross)]
    else:
        end = float(box["min"][2])
        walls = [(z - end, area) for z, area in cross]

    deepest_full = None
    for wall, area in walls:
        if area >= outline:
            deepest_full = wall
            continue
        if deepest_full is None:
            notes.append("the slice nearest the closed end is already open, so no wall is there")
            return 0.0
        notes.append(
            f"closed wall lies between {deepest_full:.2f} and {wall:.2f} mm from the "
            f"{closed_end} end; {0.5 * (deepest_full + wall):.2f} mm is the middle of that band"
        )
        return 0.5 * (deepest_full + wall)

    notes.append("every slice under the closed end is full material, so no wall was bracketed")
    return 0.0


def _thread_like(
    cross: list[tuple[float, float]], census: dict, closed_end: str
) -> tuple[bool, dict]:
    """Whether the profile oscillates the way a swept ridge does, and the numbers behind it.

    Both halves are needed. The census half (spline or cone faces, so something was swept or
    tapered) alone would call any chamfered cylinder threaded, and the area half alone would call
    the knurl of a plain cap threaded, because the flutes change the section too. Together they
    describe a helical ridge: a curved surface that makes the interior sections swell and shrink.

    Slices that landed in a closed end wall are left out of the oscillation. A full section is not
    a ridge, and counting one would read a thick top as a thread.
    """
    interior = [
        (index, area) for index, (_, area) in enumerate(cross) if 0 < index < len(cross) - 1
    ]
    if closed_end != "none":
        full_section = max(cross[0][1], cross[-1][1])
        interior = [
            (index, area) for index, area in interior if area < FULL_SECTION_SHARE * full_section
        ]
    peak = max(interior, key=lambda item: item[1], default=(0, 0.0))
    trough = min(interior, key=lambda item: item[1], default=(0, 0.0))
    ratio = peak[1] / trough[1] if trough[1] > 0.0 else 0.0
    bspline_faces = int(census.get("bspline", 0))
    cone_faces = int(census.get("cone", 0))
    evidence = {
        "bspline_faces": bspline_faces,
        "cone_faces": cone_faces,
        "interior_area_ratio": round(ratio, 4),
        "interior_slice_count": len(interior),
        "interior_peak_slice": peak[0],
        "interior_peak_mm2": peak[1],
        "interior_trough_slice": trough[0],
        "interior_trough_mm2": trough[1],
    }
    swept = bspline_faces + cone_faces > 0
    return swept and ratio > THREAD_AREA_RATIO, evidence


def analyse(shape: cq.Shape, measurement: dict | None = None) -> FeatureReport:
    """Measure the form features of one solid, reusing ``measure_solid`` where it already knows.

    Every predicate is deterministic and every boolean is backed by a number in the report. A shape
    the predicates cannot judge, such as an assembly of several solids, comes back with false
    booleans and a note saying why, so a caller never mistakes "unmeasured" for "featureless".
    """
    solids = len(shape.Solids())
    if measurement is not None:
        solid_count = int(measurement.get("solid_count", solids))
    else:
        solid_count = solids
    if solid_count != 1:
        return _unjudged(
            measurement,
            f"the shape holds {solid_count} solids, not one; the feature predicates need a single "
            "solid, so they were not run and every boolean is false rather than wrong",
        )

    if measurement is None:
        measurement = measure_solid(shape)
    box = measurement["bbox_mm"]
    height = float(box["z"])
    if height <= 0.0:
        return _unjudged(measurement, "the shape has no height to slice, so it has no profile")

    notes: list[str] = []
    # Heights come from the measurement's bounding box, not from shape.BoundingBox() again: the
    # tessellation inside measure_solid leaves the shape reporting a box up to a tolerance wider
    # than the part, which would put the end slices inside the ends instead of at them.
    cross = slice_areas(
        shape,
        [
            round(float(box["min"][2]) + fraction * height, 3)
            for fraction in SLICE_FRACTIONS
        ],
    )
    closed_end = _closed_end(cross, notes)

    holes = measurement.get("holes", [])
    hole_count = int(measurement.get("hole_count", len(holes)))
    thread_like, thread_evidence = _thread_like(
        cross, measurement.get("surface_types", {}), closed_end
    )

    blind_holes = [hole for hole in holes if _is_blind(hole)]
    # A bore is blind when the part encloses a cavity at all: a through hole leaves no enclosed
    # void, and measure_solid already reports has_cavity for exactly that. Per-hole drilled depth
    # is stronger evidence when it exists, because it names the bore that stopped short; has_cavity
    # covers the bores that a plain .hole() call built, which report one depth for both numbers.
    blind_bore = hole_count > 0 and (bool(blind_holes) or bool(measurement.get("has_cavity")))
    bore_depth_mm = 0.0
    if blind_bore and not blind_holes:
        wall = _closed_wall_mm(cross, closed_end, box, notes) if closed_end in {"+Z", "-Z"} else 0.0
        if wall:
            bore_depth_mm = round(max(height - wall, 0.0), 3)
            notes.append(
                f"the part encloses a cavity and no per-hole drilled depth was reported, so the "
                f"bore depth is bracketed by the {wall:.2f} mm wall"
            )
    elif blind_bore:
        # measure_solid already reports how deep each bore runs. The slice profile can only
        # bracket that depth to one slice interval, so the kernel's own number wins.
        bore_depth_mm = round(max(float(hole["depth"]) for hole in blind_holes), 3)
        notes.append(
            f"hole inventory reports a bore {bore_depth_mm:.2f} mm deep where "
            + ", ".join(
                f"a drill would have reached {float(hole['drilled_depth']):.2f} mm"
                for hole in blind_holes
            )
            + ", so material stops it"
        )

    if measurement.get("min_wall_mm") is not None:
        notes.append(
            f"the kernel measured a minimum wall of {float(measurement['min_wall_mm']):.2f} mm"
        )

    return FeatureReport(
        closed_end=closed_end,
        blind_bore=blind_bore,
        bore_depth_mm=bore_depth_mm,
        thread_like=thread_like,
        thread_evidence=thread_evidence,
        hole_count=hole_count,
        hole_diameters_mm=[round(2 * hole["radius"], 3) for hole in holes],
        surface_census=dict(measurement.get("surface_types", {})),
        cross_section_mm2=cross,
        notes=notes,
    )
