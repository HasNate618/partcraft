"""Deterministic design-for-additive-manufacturing checks."""

from __future__ import annotations

import math

import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepClass import BRepClass_FaceClassifier
from OCP.gp import gp_Dir, gp_Lin, gp_Pnt, gp_Pnt2d
from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
from OCP.TopAbs import TopAbs_IN, TopAbs_ON

from partcraft.measure import cylinder_inventory, hole_inventory


def _inside_uv(face: cq.Face, u: float, v: float, tolerance: float = 1e-7) -> bool:
    classifier = BRepClass_FaceClassifier(face.wrapped, gp_Pnt2d(u, v), tolerance)
    return classifier.State() in {TopAbs_IN, TopAbs_ON}


def _ray_thickness(
    intersector: IntCurvesFace_ShapeIntersector,
    point: cq.Vector,
    inward: cq.Vector,
    maximum: float,
) -> float | None:
    direction = gp_Dir(inward.x, inward.y, inward.z)
    line = gp_Lin(gp_Pnt(point.x, point.y, point.z), direction)
    intersector.Perform(line, 1e-5, maximum)
    if not intersector.IsDone():
        return None
    # Parameters on gp_Lin are distances because gp_Dir is unit length.
    for index in range(1, intersector.NbPnt() + 1):
        parameter = float(intersector.WParameter(index))
        if parameter > 1e-5:
            return parameter
    return None


def minimum_wall(shape: cq.Shape, *, samples_per_face: int = 5) -> float | None:
    """Estimate local wall thickness by inward face-normal ray intersections.

    This is a sampled measurement, not a proof for every freeform surface. It is
    deterministic for the prismatic families and reports None rather than an
    invented value when no interior sample can be measured.
    """
    intersector = IntCurvesFace_ShapeIntersector()
    intersector.Load(shape.wrapped, 1e-7)
    bounds = shape.BoundingBox()
    maximum = math.sqrt(bounds.xlen**2 + bounds.ylen**2 + bounds.zlen**2) * 2
    measurements: list[float] = []
    for face in shape.Faces():
        surface = BRepAdaptor_Surface(face.wrapped)
        u0, u1 = surface.FirstUParameter(), surface.LastUParameter()
        v0, v1 = surface.FirstVParameter(), surface.LastVParameter()
        if not all(math.isfinite(value) for value in (u0, u1, v0, v1)):
            continue
        for u_index in range(samples_per_face):
            u = u0 + (u1 - u0) * (u_index + 0.5) / samples_per_face
            for v_index in range(samples_per_face):
                v = v0 + (v1 - v0) * (v_index + 0.5) / samples_per_face
                if not _inside_uv(face, u, v):
                    continue
                normal, position = face.normalAt(u, v)
                thickness = _ray_thickness(intersector, position, normal * -1, maximum)
                if thickness is not None and thickness > 1e-5:
                    measurements.append(thickness)
    return min(measurements) if measurements else None


def check_dfam(
    shape: cq.Shape,
    *,
    bed_mm: tuple[float, float, float] = (250, 210, 210),
    min_wall_mm: float = 0.8,
    min_hole_diameter_mm: float = 2.0,
) -> dict:
    """Check measured bed fit and minimum feature sizes for the fixed profile."""
    bounds = shape.BoundingBox()
    dimensions = (bounds.xlen, bounds.ylen, bounds.zlen)
    fits_bed = all(
        actual <= allowed + 1e-6
        for actual, allowed in zip(dimensions, bed_mm, strict=True)
    )
    wall = minimum_wall(shape)
    cylinders = cylinder_inventory(shape)
    holes = hole_inventory(cylinders)
    hole_diameter = min((hole["radius"] * 2 for hole in holes), default=None)

    warnings: list[str] = []
    if not fits_bed:
        warnings.append(
            f"part does not fit the {bed_mm[0]:g} x {bed_mm[1]:g} x {bed_mm[2]:g} mm bed"
        )
    if wall is None:
        warnings.append("wall thickness could not be measured")
    elif wall < min_wall_mm:
        warnings.append(f"minimum measured wall {wall:.2f} mm is below {min_wall_mm:g} mm")
    if hole_diameter is not None and hole_diameter < min_hole_diameter_mm:
        warnings.append(
            f"minimum hole diameter {hole_diameter:.2f} mm is below "
            f"{min_hole_diameter_mm:g} mm"
        )
    return {
        "profile": "partcraft-default-0.4mm-PLA",
        "bed_mm": list(bed_mm),
        "bbox_mm": list(dimensions),
        "fits_bed": fits_bed,
        "min_wall_mm": wall,
        "minimum_wall_threshold_mm": min_wall_mm,
        "min_hole_diameter_mm": hole_diameter,
        "minimum_hole_threshold_mm": min_hole_diameter_mm,
        "hard_warnings": warnings,
        "dfam_pass": not warnings,
    }
