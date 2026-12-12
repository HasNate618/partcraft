"""Compose orthographic CAD views with labels sourced only from measurements."""

from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import cadquery as cq
from cadquery.occ_impl.exporters import getSVG
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)

# getSVG writes its scale and offset into one transform on the group that holds every path, and the
# montage has to read both back to put four independently-fitted views on a single scale.
_VIEW_TRANSFORM = re.compile(
    r"scale\(([-+\d.eE]+),\s*-\s*([-+\d.eE]+)\)\s*translate\(([-+\d.eE]+),\s*([-+\d.eE]+)\)"
)
_NUMBER = re.compile(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?")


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


def _default_sans_family() -> str:
    """Best-effort sans family for resvg when the dev shell did not name one.

    The worker subprocess inherits only a handful of env vars (see executor), so the shell's
    PARTCRAFT_FONT_* may never arrive; without a family resvg maps CSS sans-serif to Arial,
    finds nothing installed under that name, and every label rasterises blank. fc-match names
    whatever this machine actually has; DejaVu Sans is the fallback (dev shell + most desktops).
    """
    fc_match = shutil.which("fc-match")
    if fc_match is not None:
        try:
            completed = subprocess.run(
                [fc_match, "sans-serif", "--format=%{family}"],
                capture_output=True, text=True, timeout=10, check=False,
            )
            family = (completed.stdout or "").split(",")[0].strip()
            if family:
                return family
        except (OSError, subprocess.SubprocessError):
            pass
    return "DejaVu Sans"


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
    font_family = os.environ.get("PARTCRAFT_FONT_FAMILY") or _default_sans_family()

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


# The montage is read by a vision model, so it carries no measurements at all. Every number the
# model acts on is in the tool text, where it is exact; a dimension printed into pixels is the one
# number in a row that cannot be checked, and a model shown one reads it off the picture instead of
# measuring. What the picture is for is form: which face is which, where the cavity is, whether the
# walls line up.
#
# Each entry is (name, projection direction, screen-right, screen-up). The last two are the
# orientation the view must come out in, because CadQuery does not take one: getSVG builds a
# gp_Ax2 from the direction alone and lets OCC choose the in-plane axes, so a box 60 x 20 x 10
# drawn with projectionDir=(0, -1, 0) lands with its 60 mm axis vertical and a hand-built "front"
# cell labels a rotated drawing. The rotation that fixes it is computed from the frame OCC actually
# chose rather than hardcoded, so it stays correct if that choice moves.
MONTAGE_VIEWS: tuple[tuple[str, tuple[float, float, float], tuple[float, float, float],
                           tuple[float, float, float]], ...] = (
    ("Isometric", (1.0, -1.0, 1.0), (1.0, 1.0, 0.0), (-1.0, 1.0, 2.0)),
    ("Front", (0.0, -1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
    ("Right", (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
    ("Top", (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
)

# Clearance inside each cell so a silhouette never touches its neighbour, the stroke width in
# device pixels, and the header line that names each view. The name sits above its own cell rather
# than in one strip under the grid: a reader should not have to map a position to a name, and the
# four views are the whole point of the picture.
# Bumped when the montage's geometry or labels change, so a re-render can tell a current card from
# one drawn by an older renderer. A file timestamp cannot: it only knows when something was written.
MONTAGE_VERSION = 3
MONTAGE_INSET = 14.0
MONTAGE_STROKE_PX = 1.4
MONTAGE_LABEL_PX = 34


def _unit(values: tuple[float, float, float]) -> cq.Vector:
    vector = cq.Vector(*values)
    return vector.multiply(1.0 / vector.Length)


def _projected_diameter(projection: cq.Vector, box) -> float:
    """The largest in-plane distance between two corners of the solid's bounding box.

    One scale serves all four views, and no view may be drawn larger than its cell allows. The
    solid lies inside its bounding box and projection is linear, so the projected extent of the
    solid is bounded by that of the box; the in-plane distance between two corners does not depend
    on which way the projection frame is turned, so this bounds both axes of a view without having
    to know the frame. It is conservative -- an isometric view of a cylinder comes out smaller than
    it needs to be -- and conservative is the point: one scale on every view is what lets a reader
    compare them, and a per-view fit is what stops them being comparable at all.
    """
    corners = [
        cq.Vector(x, y, z)
        for x in (box.xmin, box.xmax)
        for y in (box.ymin, box.ymax)
        for z in (box.zmin, box.zmax)
    ]
    worst = 0.0
    for index, start in enumerate(corners):
        for end in corners[index + 1:]:
            delta = end.sub(start)
            worst = max(worst, delta.sub(projection.multiply(delta.dot(projection))).Length)
    return worst


def _cadquery_frame(projection: tuple[float, float, float]) -> tuple[cq.Vector, cq.Vector]:
    """The screen-right and screen-up directions getSVG's own projection frame will use.

    Read from the same gp_Ax2 call getSVG makes, so the montage cannot drift out of orientation if
    OCC's choice of in-plane axes changes: the rotation is derived from whatever that call returns.
    """
    axis = gp_Ax2(gp_Pnt(), gp_Dir(*projection))
    return (
        cq.Vector(axis.XDirection().X(), axis.XDirection().Y(), axis.XDirection().Z()),
        cq.Vector(axis.YDirection().X(), axis.YDirection().Y(), axis.YDirection().Z()),
    )


def _montage_view(
    shape: cq.Shape,
    name: str,
    projection: tuple[float, float, float],
    right: tuple[float, float, float],
    up: tuple[float, float, float],
    *,
    cell: int,
    scale: float,
    origin: tuple[float, float],
    hidden_edges: bool,
) -> ET.Element:
    """One view, placed in a ``cell`` x ``cell`` box at the montage's shared ``scale``.

    getSVG fits each view to the box it is given, so four calls at the same size return four
    different scales and no two views can be compared. The scale each call chose is read back out
    of its transform and divided out here, and the drawing is centred on its cell before the
    rotation that puts it upright. Without that rotation a front view of a wide plate comes out on
    its side, which is the defect the old card's docstring warned about and never fixed.
    """
    source = getSVG(
        shape,
        {
            "width": cell,
            "height": cell,
            "marginLeft": 0,
            "marginTop": 0,
            "projectionDir": projection,
            "showAxes": False,
            "showHidden": hidden_edges,
            # getSVG's stroke width lives in the projected coordinate system and is multiplied by
            # every scale applied above it, so it is divided by the montage scale to come out at
            # MONTAGE_STROKE_PX on the raster however large or small the part is.
            "strokeWidth": MONTAGE_STROKE_PX / scale,
        },
    )
    root = ET.fromstring(source)
    drawn = root.find(_tag("g"))
    transform = (drawn.attrib.get("transform") or "") if drawn is not None else ""
    match = _VIEW_TRANSFORM.match(transform)
    if match is None:
        raise RuntimeError(f"getSVG returned an unreadable transform: {transform!r}")
    view_scale, _, x_shift, y_shift = (float(value) for value in match.groups())

    horizontal: list[float] = []
    vertical: list[float] = []
    for path in drawn.iter(_tag("path")):
        numbers = [float(value) for value in _NUMBER.findall(path.attrib.get("d") or "")]
        for px, py in zip(numbers[0::2], numbers[1::2], strict=False):
            horizontal.append(view_scale * (px + x_shift))
            vertical.append(-view_scale * (py + y_shift))
    if not horizontal:
        raise RuntimeError(f"the {name} view projected to nothing")
    centre_x = (min(horizontal) + max(horizontal)) / 2
    centre_y = (min(vertical) + max(vertical)) / 2

    frame_right, frame_up = _cadquery_frame(projection)
    angle = math.degrees(
        math.atan2(_unit(right).dot(frame_up), _unit(right).dot(frame_right))
    )
    group = ET.Element(
        _tag("g"),
        {
            "data-view": name,
            "transform": (
                f"translate({origin[0] + cell / 2},{origin[1] + cell / 2}) "
                f"rotate({angle:.6f}) scale({scale / view_scale:.9f}) "
                f"translate({-centre_x},{-centre_y})"
            ),
        },
    )
    for child in root:
        group.append(copy.deepcopy(child))
    return group



def render_views_png(
    shape: cq.Shape,
    measurement: dict,
    output_path: Path,
    *,
    cell: int = 512,
    hidden_edges: bool = False,
    views: tuple | None = None,
) -> dict:
    """Write the PNG the loop shows the model: four views on one scale, and no numbers.

    This is the artefact the agent loop attaches to its observation and the judge grades, and the
    only thing either is given besides the prompt. The program and any reasoning trace stay out of
    the image, so a plausible-looking program cannot earn marks for a part that is not there.

    The layout is a 2x2 grid in ``views`` order (MONTAGE_VIEWS by default: isometric,
    front, right, top) filling the canvas at ``cell``
    pixels a view, with one thin caption strip naming them and no measured-dimension card. The card
    that used to sit below the views took half the canvas to restate numbers the tool text already
    gives exactly, and a model shown a number in pixels treats it as a measurement rather than as a
    label. :func:`render_labelled_svg` is untouched: it is the human-facing evidence and still
    carries its panel.

    Hidden edges are off by default here, unlike on the human-facing card. On a threaded or
    knurled part the dashed interior turns three of the four views into hatching, and a blind
    bore's rim then reads as a hole through the part. A reader shown that rejects correct geometry.

    ``measurement`` is no longer drawn, but it is still taken and still hashed into the returned
    metadata: the render has to stay traceable to the measurement it was made from, or a re-render
    cannot be told from a stale one.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if views is None:
        views = MONTAGE_VIEWS

    box = shape.BoundingBox()
    scale = min(
        (cell - 2 * MONTAGE_INSET) / _projected_diameter(_unit(projection), box)
        for _, projection, _, _ in views
    )
    canvas_width = 2 * cell
    canvas_height = 2 * (cell + MONTAGE_LABEL_PX)

    root = ET.Element(
        _tag("svg"),
        {
            "width": str(canvas_width),
            "height": str(canvas_height),
            "viewBox": f"0 0 {canvas_width} {canvas_height}",
        },
    )
    ET.SubElement(
        root,
        _tag("rect"),
        {
            "width": str(canvas_width),
            "height": str(canvas_height),
            "fill": "white",
        },
    )
    style = ET.SubElement(root, _tag("style"))
    style.text = "text { font-family: sans-serif; fill: #172033; }"

    for index, (name, projection, right, up) in enumerate(views):
        root.append(
            _montage_view(
                shape,
                name,
                projection,
                right,
                up,
                cell=cell,
                scale=scale,
                origin=(
                    (index % 2) * cell,
                    (index // 2) * (cell + MONTAGE_LABEL_PX) + MONTAGE_LABEL_PX,
                ),
                hidden_edges=hidden_edges,
            )
        )

    for index, (name, *_) in enumerate(views):
        _text(
            root,
            (index % 2) * cell + MONTAGE_INSET,
            (index // 2) * (cell + MONTAGE_LABEL_PX) + MONTAGE_LABEL_PX - 10,
            name,
            size=22,
        )
    ET.SubElement(
        root,
        _tag("line"),
        {
            "x1": "0",
            "y1": str(cell + MONTAGE_LABEL_PX),
            "x2": str(canvas_width),
            "y2": str(cell + MONTAGE_LABEL_PX),
            "stroke": "#c8d2e3",
            "stroke-width": "1",
        },
    )
    canonical = json.dumps(measurement, sort_keys=True, separators=(",", ":"), allow_nan=False)
    digest = hashlib.sha256(canonical.encode()).hexdigest()

    svg_path = output_path.with_suffix(".svg")
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix=f".{svg_path.name}.", suffix=".tmp", dir=output_path.parent, delete=False
        ) as temporary:
            temporary_path = Path(temporary.name)
        ET.ElementTree(root).write(temporary_path, encoding="utf-8", xml_declaration=True)
        os.replace(temporary_path, svg_path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    tool = rasterise_svg(svg_path, output_path, width=canvas_width)
    return {
        "path": str(output_path),
        "svg_path": str(svg_path),
        "views": [name for name, *_ in views],
        "measurement_sha256": digest,
        "rasteriser": tool,
    }
