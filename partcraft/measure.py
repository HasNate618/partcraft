"""Measure an OpenCascade solid using geometry, not program variables."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.gp import gp_Dir, gp_Pln, gp_Pnt
from OCP.ShapeAnalysis import ShapeAnalysis_FreeBounds
from OCP.TopTools import TopTools_HSequenceOfShape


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


# Sections are taken at these fractions along the longest axis. Three is enough to catch a
# cylinder dressed up as a bottle and cheap enough to run on every solid.
SECTION_FRACTIONS = (0.25, 0.5, 0.75)
_SECTION_TOLERANCE = 1e-6


def _plane_face(axis: str, position: float) -> object:
    normal = {"x": (1.0, 0.0, 0.0), "y": (0.0, 1.0, 0.0), "z": (0.0, 0.0, 1.0)}[axis]
    origin = tuple(component * position for component in normal)
    plane = gp_Pln(gp_Pnt(*origin), gp_Dir(*normal))
    return BRepBuilderAPI_MakeFace(plane, -1e4, 1e4, -1e4, 1e4).Face()


def section_wires(solid: cq.Shape, axis: str, position: float) -> list[cq.Wire]:
    """Closed planar wires where a plane crosses the solid, as CadQuery wires."""
    algo = BRepAlgoAPI_Section(solid.wrapped, _plane_face(axis, position), False)
    algo.Build()
    if not algo.IsDone():
        return []
    edges = TopTools_HSequenceOfShape()
    for edge in algo.SectionEdges():
        edges.Append(edge)
    wires = TopTools_HSequenceOfShape()
    ShapeAnalysis_FreeBounds.ConnectEdgesToWires_s(edges, _SECTION_TOLERANCE, False, wires)
    return [
        cq.Shape.cast(wires.Value(index)) for index in range(1, wires.Length() + 1)
    ]


def _wire_area(wire: cq.Wire) -> float:
    try:
        return float(cq.Face.makeFromWires(wire).Area())
    except Exception:  # noqa: BLE001 - an open wire has no face and no area
        return 0.0


def _wire_gap(outer: cq.Wire, inner: cq.Wire) -> float | None:
    """Shortest distance between two section wires, or ``None`` if it cannot be measured."""
    try:
        extrema = BRepExtrema_DistShapeShape(outer.wrapped, inner.wrapped)
        extrema.Perform()
        return float(extrema.Value()) if extrema.IsDone() else None
    except Exception:  # noqa: BLE001 - a meshing failure must not lose the section
        return None


def section_probe(solid: cq.Shape, axis: str, position: float) -> dict:
    """Loops and wall thickness at one cross-section.

    The largest closed loop is the outer boundary; every other loop is a cavity at that height.
    A solid brick therefore reports one loop and no cavity, and a bottle reports two.
    """
    wires = [wire for wire in section_wires(solid, axis, position) if wire.IsClosed()]
    areas = [(_wire_area(wire), wire) for wire in wires]
    areas.sort(key=lambda item: item[0], reverse=True)
    outer_area, outer_wire = areas[0] if areas else (0.0, None)
    inner = areas[1:]
    gaps = [
        gap
        for _, wire in inner
        for gap in [_wire_gap(outer_wire, wire) if outer_wire is not None else None]
        if gap is not None
    ]
    return {
        "axis": axis,
        "at_mm": round(position, 3),
        "outer_area_mm2": round(outer_area, 3),
        "inner_loop_count": len(inner),
        "inner_area_mm2": round(sum(area for area, _ in inner), 3),
        "min_wall_mm": None if not gaps else round(min(gaps), 3),
    }


def cavity_probe(solid: cq.Shape) -> dict:
    """Hollowness measured on geometry: fill ratio plus cross-sections along the longest axis.

    This is what separates a bottle from a solid cylinder without a reference spec: the cylinder
    fills its bounding box and has no inner loop at any height.
    """
    bounds = solid.BoundingBox()
    lengths = {"x": float(bounds.xlen), "y": float(bounds.ylen), "z": float(bounds.zlen)}
    axis = max(lengths, key=lambda key: lengths[key])
    low = {"x": bounds.xmin, "y": bounds.ymin, "z": bounds.zmin}[axis]
    length = lengths[axis]
    sections = [
        section_probe(solid, axis, float(low) + fraction * length)
        for fraction in SECTION_FRACTIONS
    ]
    box_volume = lengths["x"] * lengths["y"] * lengths["z"]
    volume = float(solid.Volume())
    walls = [section["min_wall_mm"] for section in sections if section["min_wall_mm"]]
    return {
        "axis": axis,
        "fill_ratio": round(volume / box_volume, 4) if box_volume > 0 else None,
        "sections": sections,
        "max_inner_loops": max((section["inner_loop_count"] for section in sections), default=0),
        "has_cavity": any(section["inner_loop_count"] > 0 for section in sections),
        "min_wall_mm": None if not walls else round(min(walls), 3),
    }


def external_inventory(cylinders: list[dict]) -> list[dict]:
    """Group coaxial convex full-circle cylinders into logical bosses, necks and shafts.

    The concave equivalent is ``hole_inventory``; both are needed before a bottle neck or a pin
    can be measured on the geometry alone.
    """
    groups: dict[tuple, list[dict]] = {}
    for cylinder in cylinders:
        if cylinder["concave"] or not cylinder["full_circle"]:
            continue
        anchor = _axis_line_point(cylinder["center"], cylinder["axis"])
        key = (
            tuple(round(value, 6) for value in anchor),
            tuple(round(value, 6) for value in cylinder["axis"]),
            round(cylinder["radius"], 6),
        )
        groups.setdefault(key, []).append(cylinder)

    externals: list[dict] = []
    for groups_walls in groups.values():
        axis = groups_walls[0]["axis"]
        anchor = _axis_line_point(groups_walls[0]["center"], axis)
        intervals = [
            (
                sum(value * c for value, c in zip(wall["center"], axis, strict=True))
                - wall["depth"] / 2,
                sum(value * c for value, c in zip(wall["center"], axis, strict=True))
                + wall["depth"] / 2,
            )
            for wall in groups_walls
        ]
        low = min(interval[0] for interval in intervals)
        high = max(interval[1] for interval in intervals)
        midpoint = (low + high) / 2
        externals.append(
            {
                "center": tuple(
                    origin + midpoint * c for origin, c in zip(anchor, axis, strict=True)
                ),
                "axis": axis,
                "radius": groups_walls[0]["radius"],
                "diameter": round(2 * groups_walls[0]["radius"], 3),
                "depth": round(high - low, 3),
            }
        )
    return sorted(externals, key=lambda item: (item["center"], item["axis"], item["radius"]))


def measure_solid(shape: cq.Shape) -> dict:
    """Return deterministic, JSON-serializable measurements in millimetres."""
    solids = shape.Solids()
    if len(solids) != 1:
        raise ValueError(f"expected exactly one solid, found {len(solids)}")

    solid = solids[0]
    bounds = solid.BoundingBox()
    cylinders = cylinder_inventory(solid)
    holes = hole_inventory(cylinders)
    externals = external_inventory(cylinders)
    cavity = cavity_probe(solid)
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
        "external_count": len(externals),
        "externals": externals,
        "fill_ratio": cavity["fill_ratio"],
        "has_cavity": cavity["has_cavity"],
        "max_inner_loops": cavity["max_inner_loops"],
        "min_wall_mm": cavity["min_wall_mm"],
        "sections": cavity["sections"],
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
