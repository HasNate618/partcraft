"""Compose orthographic CAD views with labels sourced only from measurements."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import shutil
import subprocess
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
    shape: cq.Shape,
    measurement: dict,
    output_path: Path,
    *,
    labelled: bool = True,
    hidden_edges: bool = True,
) -> dict:
    """Write top/front/iso views and a measurement panel.

    Geometry comes from the solid; every part number in the panel comes from
    ``measurement``. The function never reads names or values from the model's
    program namespace.

    ``hidden_edges`` is for parts whose hidden lines are noise rather than information. A
    knurled cap carries 52 grooves; drawn with hidden edges every one of them prints twice and
    the view becomes a solid band of hatching, so a reader cannot tell a thick wall from a
    knurl. Silhouette-only views stay legible there, at the cost of the dashed interior that
    makes a cavity read as a cavity.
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
        viewport.append(_view_group(view_shape, projection, show_hidden=hidden_edges))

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


class RasteriserMissingError(RuntimeError):
    """No SVG-to-PNG converter is installed, so a PNG montage cannot be produced."""


def rasterise_svg(svg_path: Path, png_path: Path, *, width: int = 1400) -> str:
    """Rasterise ``svg_path`` to ``png_path`` and return the name of the tool used.

    None of these converters is a Python dependency, so the choice is whatever the machine has:
    ``resvg`` (also available as ``nix run nixpkgs#resvg``), then ``rsvg-convert``, then
    ``cairosvg`` when it happens to be importable. A missing converter is an error rather than a
    silent fallback to SVG, because a vision judge that is fed an SVG gets nothing at all and
    would score the part on its absence.

    ``PARTCRAFT_FONT_DIR`` is passed to ``resvg`` as an explicit font directory when set. resvg
    carries its own text shaper and ignores fontconfig, so a headless machine with no system
    fonts turns every label into a blank rectangle -- an image that looks like a part with no
    measurements on it. The dev shell exports the directory; other environments may leave it
    unset and take whatever the converter finds.
    """
    svg_path = Path(svg_path)
    png_path = Path(png_path)
    png_path.parent.mkdir(parents=True, exist_ok=True)
    font_dir = os.environ.get("PARTCRAFT_FONT_DIR")
    font_family = os.environ.get("PARTCRAFT_FONT_FAMILY")

    resvg = shutil.which("resvg")
    if resvg is not None:
        flags: list[str] = []
        if font_dir:
            flags += ["--use-fonts-dir", font_dir]
        if font_family:
            # resvg maps CSS `sans-serif` to Arial by default, which is not installed on a
            # headless machine: the labels then rasterise as nothing at all.
            flags += ["--sans-serif-family", font_family]
        _run([resvg, *flags, str(svg_path), str(png_path), "--width", str(width)])
        return "resvg"

    rsvg_convert = shutil.which("rsvg-convert")
    if rsvg_convert is not None:
        _run([rsvg_convert, "-w", str(width), "-o", str(png_path), str(svg_path)])
        return "rsvg-convert"

    try:
        import cairosvg
    except ImportError:
        cairosvg = None
    if cairosvg is not None:
        cairosvg.svg2png(url=str(svg_path), write_to=str(png_path), output_width=width)
        return "cairosvg"

    raise RasteriserMissingError(
        "no SVG-to-PNG converter found: install resvg, rsvg-convert, or cairosvg"
    )


def _run(command: list[str]) -> None:
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        raise RuntimeError(
            f"{Path(command[0]).name} failed with exit {completed.returncode}: "
            f"{(completed.stderr or completed.stdout).strip()[:400]}"
        )


def render_views_png(
    shape: cq.Shape,
    measurement: dict,
    output_path: Path,
    *,
    width: int = 1400,
    hidden_edges: bool = False,
) -> dict:
    """Write the PNG a vision judge is shown: four views, plus measured dimensions.

    This is the artefact a judge grades, and the only thing it is given besides the prompt: the
    geometry and the numbers the kernel measured. The program and any reasoning trace stay out of
    the image, so a plausible-looking program cannot earn marks for a part that is not there.

    The view layout is :func:`render_labelled_svg`'s, not a second one invented here. That card's
    four views (top, front, isometric, and a section cut) and its dashed hidden edges are already
    the project's accepted evidence, and a quarter-turn of CadQuery's SVG frame is easy to get
    backwards: a 60 x 30 x 10 plate drawn with ``projectionDir=(0, -1, 0)`` comes out taller than
    it is wide, so a hand-built "front" cell can label a rotated drawing.

    Hidden edges are off by default here, unlike on the human-facing card. On a threaded or
    knurled part the dashed interior turns three of the four views into hatching, and a blind
    bore's rim then reads as a hole through the part. A judge shown that rejects correct geometry.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    card = render_labelled_svg(
        shape, measurement, output_path.with_suffix(".svg"), hidden_edges=hidden_edges
    )
    tool = rasterise_svg(Path(card["path"]), output_path, width=width)
    return {
        "path": str(output_path),
        "svg_path": card["path"],
        "views": ["Top", "Front", "Isometric", "Section"],
        "measurement_sha256": card["measurement_sha256"],
        "rasteriser": tool,
    }
