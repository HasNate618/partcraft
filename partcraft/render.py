"""Compose orthographic CAD views with labels sourced only from measurements."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import cadquery as cq
from cadquery.occ_impl.exporters import getSVG

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)


def _tag(name: str) -> str:
    return f"{{{SVG_NS}}}{name}"


def _fmt(value: float) -> str:
    return f"{float(value):.2f}"


def _vector(values) -> str:
    return "(" + ", ".join(_fmt(value) for value in values) + ")"


def _view_group(
    shape: cq.Shape, projection: tuple[float, float, float], *, show_hidden: bool = True
) -> ET.Element:
    source = getSVG(
        shape,
        {
            "width": 360,
            "height": 280,
            "marginLeft": 24,
            "marginTop": 24,
            "projectionDir": projection,
            "showAxes": False,
            "showHidden": show_hidden,
            "strokeWidth": 0.25,
        },
    )
    group = ET.Element(_tag("g"))
    for child in ET.fromstring(source):
        group.append(copy.deepcopy(child))
    return group


def _text(
    parent: ET.Element,
    x: int,
    y: int,
    value: str,
    *,
    size: int = 18,
    weight: str = "normal",
) -> None:
    element = ET.SubElement(
        parent,
        _tag("text"),
        {"x": str(x), "y": str(y), "font-size": str(size), "font-weight": weight},
    )
    element.text = value


def _section_shape(shape: cq.Shape) -> cq.Shape:
    """Cut away the near half so a cavity reads as a cavity, not as a bore.

    A top view of a cup and a top view of a ring are the same drawing; only a cut distinguishes
    them, which is why a holder whose floor exists was read as a hole in this corpus's first pass.
    """
    box = shape.BoundingBox()
    cutter = cq.Solid.makeBox(
        box.xlen * 3,
        box.ylen * 1.5,
        box.zlen * 3,
        cq.Vector(box.xmin - box.xlen, box.ymin - box.ylen, box.zmin - box.zlen),
    )
    cut = shape.cut(cutter)
    return shape if cut.Volume() <= 0 else cut


def render_labelled_svg(
    shape: cq.Shape, measurement: dict, output_path: Path, *, labelled: bool = True
) -> dict:
    """Write top/front/iso views and a measurement panel.

    Geometry comes from the solid; every part number in the panel comes from
    ``measurement``. The function never reads names or values from the model's
    program namespace.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    holes = measurement.get("holes", [])
    hole_count = int(measurement.get("hole_count", len(holes)))
    panel_height = max(270, 190 + hole_count * 30)
    height = 450 + panel_height + 30
    root = ET.Element(
        _tag("svg"),
        {"width": "1200", "height": str(height), "viewBox": f"0 0 1200 {height}"},
    )
    ET.SubElement(root, _tag("rect"), {"width": "1200", "height": str(height), "fill": "white"})
    style = ET.SubElement(root, _tag("style"))
    style.text = "text { font-family: sans-serif; fill: #172033; }"

    view_width = 285
    views = [
        ("Top", shape, (0.0, 0.0, 1.0), 20),
        ("Front", shape, (0.0, -1.0, 0.0), 315),
        ("Isometric", shape, (1.0, -1.0, 1.0), 610),
        ("Section", _section_shape(shape), (1.0, -1.0, 1.0), 905),
    ]
    for title, view_shape, projection, x in views:
        _text(root, x + view_width // 2 - 20, 55, title, size=22, weight="bold")
        viewport = ET.SubElement(
            root,
            _tag("svg"),
            {
                "x": str(x),
                "y": "80",
                "width": str(view_width),
                "height": "230",
                "viewBox": "0 0 360 280",
            },
        )
        viewport.append(_view_group(view_shape, projection))

    if not labelled:
        output_path.write_text(ET.tostring(root, encoding="unicode"))
        return {
            "path": str(output_path),
            "label_source": "none",
            "views": [title for title, *_ in views],
        }

    ET.SubElement(
        root,
        _tag("rect"),
        {
            "x": "30",
            "y": "430",
            "width": "1140",
            "height": str(panel_height),
            "rx": "12",
            "fill": "#f3f6fb",
            "stroke": "#c8d2e3",
        },
    )
    _text(root, 55, 475, "Measured dimensions", size=24, weight="bold")
    bbox = measurement["bbox_mm"]
    _text(
        root,
        55,
        515,
        f"Bounding box: X {_fmt(bbox['x'])} × Y {_fmt(bbox['y'])} × Z {_fmt(bbox['z'])} mm",
    )
    _text(root, 55, 550, f"Volume: {_fmt(measurement['volume_mm3'])} mm³")
    _text(
        root,
        55,
        585,
        f"Valid: {measurement['valid']}    Watertight: {measurement['watertight']}    "
        f"Logical holes: {hole_count}",
    )
    y = 625
    for index, hole in enumerate(holes, start=1):
        _text(
            root,
            55,
            y,
            f"Hole {index}: diameter {_fmt(hole['radius'] * 2)} mm    "
            f"center {_vector(hole['center'])}    axis {_vector(hole['axis'])}",
            size=16,
        )
        y += 30

    canonical = json.dumps(measurement, sort_keys=True, separators=(",", ":"), allow_nan=False)
    digest = hashlib.sha256(canonical.encode()).hexdigest()
    _text(
        root,
        55,
        450 + panel_height - 15,
        f"Label source: measurement JSON    SHA-256: {digest}",
        size=13,
    )

    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix=f".{output_path.name}.", suffix=".tmp", dir=output_path.parent, delete=False
        ) as temporary:
            temporary_path = Path(temporary.name)
        ET.ElementTree(root).write(temporary_path, encoding="utf-8", xml_declaration=True)
        os.replace(temporary_path, output_path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
    return {
        "path": str(output_path),
        "label_source": "measurement_json",
        "measurement_sha256": digest,
    }
