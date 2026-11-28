"""Measure an OpenCascade solid using geometry, not program variables."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder


@dataclass(frozen=True)
class Cylinder:
    """One cylindrical face; ``center`` is the midpoint of its axis segment."""

    center: tuple[float, float, float]
    axis: tuple[float, float, float]
    radius: float
    depth: float
    area: float
    concave: bool
    full_circle: bool

    def to_dict(self) -> dict:
        return asdict(self)


def _vector_tuple(vector) -> tuple[float, float, float]:
    if isinstance(vector, cq.Vector):
        return (float(vector.x), float(vector.y), float(vector.z))
    return (float(vector.X()), float(vector.Y()), float(vector.Z()))


def _canonical_axis(vector) -> tuple[float, float, float]:
    direction = _vector_tuple(vector)
    first_nonzero = next((value for value in direction if abs(value) > 1e-9), 1.0)
    sign = 1.0 if first_nonzero > 0 else -1.0
    return tuple(sign * value for value in direction)


def _axis_line_point(
    center: tuple[float, float, float], axis: tuple[float, float, float]
) -> tuple[float, float, float]:
    """Canonical point nearest the origin on an infinite axis line."""
    projection = sum(value * direction for value, direction in zip(center, axis, strict=True))
    return tuple(
        value - projection * direction
        for value, direction in zip(center, axis, strict=True)
    )


def cylinder_inventory(shape: cq.Shape) -> list[dict]:
    """Return measured cylindrical faces, including convex/external cylinders.

    A hole crossing two arms produces two face entries but one logical hole.
    ``hole_inventory`` groups coaxial concave full-circle walls; raw face counts
    remain available here for diagnostics.
    """
    cylinders: list[dict] = []
    for face in shape.Faces():
        surface = BRepAdaptor_Surface(face.wrapped)
        if surface.GetType() != GeomAbs_Cylinder:
            continue
        cylinder = surface.Cylinder()
        axis = _canonical_axis(cylinder.Axis().Direction())
        location = _vector_tuple(cylinder.Axis().Location())
        u0, u1 = surface.FirstUParameter(), surface.LastUParameter()
        v0, v1 = surface.FirstVParameter(), surface.LastVParameter()
        midpoint_v = (v0 + v1) / 2
        # Cylinder V is distance along the underlying (possibly reversed) axis.
        direction = _vector_tuple(cylinder.Axis().Direction())
        center = tuple(
            coordinate + midpoint_v * component
            for coordinate, component in zip(location, direction, strict=True)
        )

        midpoint_u = (u0 + u1) / 2
        normal, position = face.normalAt(midpoint_u, midpoint_v)
        point = _vector_tuple(position)
        projection = sum(
            (value - origin) * component
            for value, origin, component in zip(point, location, direction, strict=True)
        )
        radial = tuple(
            value - origin - projection * component
            for value, origin, component in zip(point, location, direction, strict=True)
        )
        normal_vector = _vector_tuple(normal)
        concave = sum(a * b for a, b in zip(radial, normal_vector, strict=True)) < -1e-7
        full_circle = math.isclose(u1 - u0, math.tau, abs_tol=1e-5)
        cylinders.append(
            Cylinder(
                center=center,
                axis=axis,
                radius=float(cylinder.Radius()),
                depth=float(abs(v1 - v0)),
                area=float(face.Area()),
                concave=concave,
                full_circle=full_circle,
            ).to_dict()
        )
    return cylinders


def hole_inventory(cylinders: list[dict]) -> list[dict]:
    """Group coaxial concave full-circle walls into logical cylindrical holes.

    This deliberately does not classify slots, partial cylinders, or convex
    pins as holes. Within the four prismatic families, a circular hole may be
    split into several walls by intervening material; those walls share an axis
    line and radius and are one hole.
    """
    groups: dict[tuple, list[dict]] = {}
    for cylinder in cylinders:
        if not cylinder["concave"] or not cylinder["full_circle"]:
            continue
        anchor = _axis_line_point(cylinder["center"], cylinder["axis"])
        key = (
            tuple(round(value, 6) for value in anchor),
            tuple(round(value, 6) for value in cylinder["axis"]),
            round(cylinder["radius"], 6),
        )
        groups.setdefault(key, []).append(cylinder)

    holes: list[dict] = []
    for walls in groups.values():
        axis = walls[0]["axis"]
        anchor = _axis_line_point(walls[0]["center"], axis)
        intervals = [
            (
                sum(
                    value * component
                    for value, component in zip(wall["center"], axis, strict=True)
                )
                - wall["depth"] / 2,
                sum(
                    value * component
                    for value, component in zip(wall["center"], axis, strict=True)
                )
                + wall["depth"] / 2,
            )
            for wall in walls
        ]
        low = min(interval[0] for interval in intervals)
        high = max(interval[1] for interval in intervals)
        midpoint = (low + high) / 2
        center = tuple(
            origin + midpoint * component
            for origin, component in zip(anchor, axis, strict=True)
        )
        holes.append(
            {
                "center": center,
                "axis": axis,
                "radius": walls[0]["radius"],
                "depth": high - low,
                "drilled_depth": sum(wall["depth"] for wall in walls),
                "wall_face_count": len(walls),
            }
        )
    return sorted(
        holes,
        key=lambda hole: (hole["center"], hole["axis"], hole["radius"]),
    )


def measure_solid(shape: cq.Shape) -> dict:
    """Return deterministic, JSON-serializable measurements in millimetres."""
    solids = shape.Solids()
    if len(solids) != 1:
        raise ValueError(f"expected exactly one solid, found {len(solids)}")

    solid = solids[0]
    bounds = solid.BoundingBox()
    cylinders = cylinder_inventory(solid)
    holes = hole_inventory(cylinders)
    return {
        "units": "mm",
        "solid_count": len(solids),
        "valid": bool(solid.isValid()),
        "watertight": bool(solid.Shells()) and all(shell.Closed() for shell in solid.Shells()),
        "bbox_mm": {
            "x": float(bounds.xlen),
            "y": float(bounds.ylen),
            "z": float(bounds.zlen),
            "min": [float(bounds.xmin), float(bounds.ymin), float(bounds.zmin)],
            "max": [float(bounds.xmax), float(bounds.ymax), float(bounds.zmax)],
        },
        "volume_mm3": float(solid.Volume()),
        "area_mm2": float(solid.Area()),
        "face_count": len(solid.Faces()),
        "cylinder_count": len(cylinders),
        "cylinders": cylinders,
        "hole_count": len(holes),
        "holes": holes,
    }


def result_shape(result) -> cq.Shape:
    """Normalize a CadQuery Workplane or Shape."""
    if isinstance(result, cq.Workplane):
        values = result.vals()
        if len(values) != 1:
            raise ValueError(f"result workplane must contain one object, found {len(values)}")
        result = values[0]
    if not isinstance(result, cq.Shape):
        raise TypeError(
            "result must be a CadQuery Workplane or Shape; "
            f"found {type(result).__name__}"
        )
    return result
