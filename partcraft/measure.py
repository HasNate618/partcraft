"""Measure an OpenCascade solid using geometry, not program variables."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import (
    GeomAbs_BezierSurface,
    GeomAbs_BSplineSurface,
    GeomAbs_Cone,
    GeomAbs_Cylinder,
    GeomAbs_OtherSurface,
    GeomAbs_Plane,
    GeomAbs_Sphere,
    GeomAbs_SurfaceOfExtrusion,
    GeomAbs_SurfaceOfRevolution,
    GeomAbs_Torus,
)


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


SURFACE_TYPES = {
    GeomAbs_Plane: "plane",
    GeomAbs_Cylinder: "cylinder",
    GeomAbs_Cone: "cone",
    GeomAbs_Sphere: "sphere",
    GeomAbs_Torus: "torus",
    GeomAbs_BezierSurface: "bezier",
    GeomAbs_BSplineSurface: "bspline",
    GeomAbs_SurfaceOfRevolution: "revolution",
    GeomAbs_SurfaceOfExtrusion: "extrusion",
    GeomAbs_OtherSurface: "other",
}


def surface_census(shape: cq.Shape) -> dict[str, int]:
    """How many faces of each surface type.

    A swept thread or a lofted fillet is a spline surface, not a cylinder, so this is how swept
    geometry becomes visible to a deterministic check.
    """
    census: dict[str, int] = {}
    for face in shape.Faces():
        name = SURFACE_TYPES.get(BRepAdaptor_Surface(face.wrapped).GetType(), "other")
        census[name] = census.get(name, 0) + 1
    return dict(sorted(census.items()))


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
_TESSELLATION_TOLERANCE = 0.1
_ANGULAR_TOLERANCE = 0.2
_KEY_QUANTUM = 1e-4


def _mesh(solid: cq.Shape) -> tuple[list[tuple[float, float, float]], list[tuple[int, ...]]]:
    vertices, triangles = solid.tessellate(_TESSELLATION_TOLERANCE, _ANGULAR_TOLERANCE)
    points = [(float(vertex.x), float(vertex.y), float(vertex.z)) for vertex in vertices]
    return points, [tuple(int(index) for index in triangle) for triangle in triangles]


def _section_segments(
    points: list[tuple[float, float, float]],
    triangles: list[tuple[int, ...]],
    axis: int,
    position: float,
) -> list[tuple[tuple[float, float, float], tuple[float, float, float]]]:
    """Chords where the mesh crosses a plane, one per triangle that straddles it."""
    segments = []
    for triangle in triangles:
        corners = [points[index] for index in triangle]
        distances = [corner[axis] - position for corner in corners]
        if all(value >= 0 for value in distances) or all(value <= 0 for value in distances):
            continue
        crossings = []
        for offset in range(3):
            first, second = corners[offset], corners[(offset + 1) % 3]
            d_first, d_second = distances[offset], distances[(offset + 1) % 3]
            if (d_first < 0) == (d_second < 0):
                continue
            weight = d_first / (d_first - d_second)
            crossings.append(
                tuple(
                    first[index] + weight * (second[index] - first[index]) for index in range(3)
                )
            )
        if len(crossings) == 2:
            segments.append((crossings[0], crossings[1]))
    return segments


def _loop_area(loop: list[tuple[float, float]], axis: int) -> float:
    """Absolute polygon area of a loop projected onto the plane perpendicular to ``axis``."""
    axes = [index for index in range(3) if index != axis]
    total = 0.0
    for index, point in enumerate(loop):
        following = loop[(index + 1) % len(loop)]
        total += point[axes[0]] * following[axes[1]] - following[axes[0]] * point[axes[1]]
    return abs(total) / 2


def _point_to_segment(
    point: tuple[float, float], a: tuple[float, float], b: tuple[float, float]
) -> float:
    ax, ay = a
    bx, by = b
    px, py = point
    dx, dy = bx - ax, by - ay
    length_squared = dx * dx + dy * dy
    if length_squared == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length_squared))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _point_in_polygon(point: tuple[float, float], polygon: list[tuple[float, float]]) -> bool:
    """Ray casting; true when a point lies inside a closed polygon."""
    x, y = point
    inside = False
    for index, (ax, ay) in enumerate(polygon):
        bx, by = polygon[(index + 1) % len(polygon)]
        if (ay > y) != (by > y):
            crossing = ax + (y - ay) * (bx - ax) / (by - ay)
            if crossing > x:
                inside = not inside
    return inside


def _loop_gap(first: list[tuple[float, float]], second: list[tuple[float, float]]) -> float:
    """Shortest distance between two closed polylines in projected coordinates."""
    best = math.inf
    for outer, inner in ((first, second), (second, first)):
        for index, point in enumerate(outer):
            following = outer[(index + 1) % len(outer)]
            for other in inner:
                best = min(best, _point_to_segment(other, point, following))
    return best


def mesh_section(
    points: list[tuple[float, float, float]],
    triangles: list[tuple[int, ...]],
    axis: int,
    position: float,
) -> list[list[tuple[float, float, float]]]:
    """Closed loops where a plane crosses the mesh, largest first.

    Mesh sections rather than kernel sections: OCCT's boolean section takes over a minute on a
    threaded solid and would surface as a program timeout, blaming the model for a harness cost.
    """
    adjacency: dict[tuple[int, int, int], list[tuple[int, int, int]]] = {}
    for first, second in _section_segments(points, triangles, axis, position):
        key_first = tuple(round(value / _KEY_QUANTUM) for value in first)
        key_second = tuple(round(value / _KEY_QUANTUM) for value in second)
        if key_first == key_second:
            continue
        adjacency.setdefault(key_first, []).append(key_second)
        adjacency.setdefault(key_second, []).append(key_first)

    seen: set[tuple[int, int, int]] = set()
    loops: list[list[tuple[float, float, float]]] = []
    for start in adjacency:
        if start in seen:
            continue
        chain = [start]
        seen.add(start)
        previous, current = None, start
        while True:
            following = [node for node in adjacency[current] if node != previous]
            if not following or following[0] == start or following[0] in seen:
                break
            previous, current = current, following[0]
            chain.append(current)
            seen.add(current)
        if len(chain) >= 3:
            loops.append([tuple(value * _KEY_QUANTUM for value in node) for node in chain])
    return loops


def section_probe(solid: cq.Shape, axis: str, position: float, mesh=None) -> dict:
    """Loops and wall thickness at one cross-section.

    The largest closed loop is the outer boundary; every other loop is a cavity at that height.
    A solid brick therefore reports one loop and no cavity, and a bottle reports two.
    """
    points, triangles = mesh if mesh is not None else _mesh(solid)
    index = {"x": 0, "y": 1, "z": 2}[axis]
    loops = mesh_section(points, triangles, index, position)
    areas = sorted(
        ((_loop_area(loop, index), loop) for loop in loops),
        key=lambda item: item[0],
        reverse=True,
    )
    outer_area, outer_loop = areas[0] if areas else (0.0, [])
    inner = areas[1:]
    axes = [axis_index for axis_index in range(3) if axis_index != index]
    outer_flat = [(point[axes[0]], point[axes[1]]) for point in outer_loop]
    # Only a nested loop is a cavity. A plane cutting a hollow part lengthwise produces loops
    # side by side, and treating those as a cavity would report the plate thickness as a wall gap
    # of hundredths of a millimetre.
    #
    # A void also has to be substantial: a plane through a thread catches rib cross-sections and
    # mesh slivers of a few square millimetres, none of which is the part's inside.
    substantial = max(0.05 * outer_area, 1.0)
    nested = [
        loop
        for area, loop in inner
        if len(loop) >= 3
        and area >= substantial
        and _point_in_polygon(
            (
                sum(point[axes[0]] for point in loop) / len(loop),
                sum(point[axes[1]] for point in loop) / len(loop),
            ),
            outer_flat,
        )
    ]
    gaps = [
        _loop_gap(outer_flat, [(point[axes[0]], point[axes[1]]) for point in loop])
        for loop in nested
    ]
    return {
        "axis": axis,
        "at_mm": round(position, 3),
        "outer_area_mm2": round(outer_area, 3),
        "inner_loop_count": len(nested),
        "inner_area_mm2": round(
            sum(_loop_area(loop, index) for loop in nested), 3
        ),
        "min_wall_mm": None if not gaps else round(min(gaps), 3),
    }


def cavity_probe(solid: cq.Shape) -> dict:
    """Hollowness measured on geometry: fill ratio plus cross-sections along the revealing axis.

    The axis is chosen by which one shows interior structure, not by length. An upright cup is
    wider than it is tall, and sections across its width cut through the walls and report a
    meaningless wall; sections up its height show the bore.
    """
    bounds = solid.BoundingBox()
    lengths = {"x": float(bounds.xlen), "y": float(bounds.ylen), "z": float(bounds.zlen)}
    lows = {"x": float(bounds.xmin), "y": float(bounds.ymin), "z": float(bounds.zmin)}
    mesh = _mesh(solid)
    # Probe the longest axis first and stop as soon as it shows structure: an upright cylinder or
    # a bracket resolves in three sections, and only a part whose length hides its cavity pays for
    # all nine.
    order = sorted(lengths, key=lambda key: lengths[key], reverse=True)
    axis = order[0]
    sections: list[dict] = []
    for candidate in order:
        sections = [
            section_probe(
                solid,
                candidate,
                lows[candidate] + fraction * lengths[candidate],
                mesh=mesh,
            )
            for fraction in SECTION_FRACTIONS
        ]
        if any(section["inner_loop_count"] for section in sections):
            axis = candidate
            break
        axis = candidate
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
        # Name each solid's extent: a bare count leaves the repair blind to which piece
        # floats apart from the rest (the common case is a rotated/translated part that
        # never volumetrically meets the main body).
        lines = [f"expected exactly one solid, found {len(solids)}"]
        for index, solid in enumerate(
            sorted(solids, key=lambda item: item.Volume(), reverse=True), 1
        ):
            bounds = solid.BoundingBox()
            lines.append(
                f"solid {index}: volume={solid.Volume():.1f}mm3 "
                f"bbox x[{bounds.xmin:.1f},{bounds.xmax:.1f}] "
                f"y[{bounds.ymin:.1f},{bounds.ymax:.1f}] "
                f"z[{bounds.zmin:.1f},{bounds.zmax:.1f}]"
            )
        raise ValueError("\n".join(lines))

    solid = solids[0]
    bounds = solid.BoundingBox()
    cylinders = cylinder_inventory(solid)
    holes = hole_inventory(cylinders)
    surfaces = surface_census(solid)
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
        "surface_types": surfaces,
        "cylinder_count": len(cylinders),
        "cylinders": cylinders,
        "hole_count": len(holes),
        "holes": holes,
        "external_count": len(externals),
        "externals": externals,
        "fill_ratio": cavity["fill_ratio"],
        "section_axis": cavity["axis"],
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
