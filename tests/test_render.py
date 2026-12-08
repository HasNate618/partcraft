import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import cadquery as cq
import pytest

from partcraft.executor import execute
from partcraft.measure import measure_solid
from partcraft.render import render_labelled_svg, render_views_png

SVG_NS = {"svg": "http://www.w3.org/2000/svg"}
_PATH_TAG = "{http://www.w3.org/2000/svg}path"
_NUMBER = re.compile(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?")
_STEP = re.compile(r"(translate|rotate|scale)\(([^)]*)\)")
_SCALE = re.compile(r"scale\(([-+\d.eE]+)")


def _apply(transform: str, x: float, y: float) -> tuple[float, float]:
    """One SVG transform list applied to a point.

    ``transform="A B C"`` maps a local point as A.B.C.p, so C touches the point first. Reading the
    list left to right is the mistake that leaves every view in the wrong cell while still looking
    plausible on the page.
    """
    for kind, arguments in reversed(_STEP.findall(transform)):
        values = [float(value) for value in _NUMBER.findall(arguments)]
        if kind == "translate":
            x, y = x + values[0], y + (values[1] if len(values) > 1 else 0.0)
        elif kind == "scale":
            x, y = x * values[0], y * (values[1] if len(values) > 1 else values[0])
        else:
            angle = math.radians(values[0])
            centre = (values[1], values[2]) if len(values) > 2 else (0.0, 0.0)
            offset_x, offset_y = x - centre[0], y - centre[1]
            x, y = (
                centre[0] + offset_x * math.cos(angle) - offset_y * math.sin(angle),
                centre[1] + offset_x * math.sin(angle) + offset_y * math.cos(angle),
            )
    return x, y


def _view_geometry(svg_path: Path) -> tuple[dict, dict]:
    """Each named view's drawn extent in canvas pixels, and the pixels-per-millimetre it used.

    The montage nests getSVG's own scaled group inside a placed group, so a view's size on the
    canvas is the product of every ``scale()`` in the chain. Reading only the outer one reports the
    rescaling and misses the fit getSVG already applied.
    """
    root = ET.parse(svg_path).getroot()
    extents: dict[str, tuple[float, float, float, float]] = {}
    scales: dict[str, float] = {}
    for group in root.findall("svg:g", SVG_NS):
        chain: list[str] = []
        node: ET.Element | None = group
        while node is not None:
            transform = node.attrib.get("transform")
            if transform:
                chain.append(transform)
            node = next((child for child in node if child.attrib.get("transform")), None)
        horizontal: list[float] = []
        vertical: list[float] = []
        for path in group.iter(_PATH_TAG):
            numbers = [float(value) for value in _NUMBER.findall(path.attrib.get("d") or "")]
            for px, py in zip(numbers[0::2], numbers[1::2], strict=False):
                # The chain was collected from the outside in, but a point is mapped from the
                # inside out: getSVG's own fit first, then the placement this module added.
                for transform in reversed(chain):
                    px, py = _apply(transform, px, py)
                horizontal.append(px)
                vertical.append(py)
        name = group.attrib["data-view"]
        extents[name] = (min(horizontal), max(horizontal), min(vertical), max(vertical))
        scales[name] = math.prod(
            float(match.group(1)) for transform in chain for match in _SCALE.finditer(transform)
        )
    return extents, scales


def test_render_uses_measurement_json_for_labels(tmp_path):
    shape = cq.Workplane("XY").box(40, 25, 4, centered=(True, True, False)).val()
    measurement = measure_solid(shape)
    measurement["bbox_mm"]["x"] = 99.0
    output = tmp_path / "plate.svg"

    metadata = render_labelled_svg(shape, measurement, output)

    assert output.is_file()
    root = ET.parse(output).getroot()
    text = " ".join(root.itertext())
    assert "Measured dimensions" in text
    assert "99.00" in text
    assert "25.00" in text
    assert "4.00" in text
    assert "Top" in text and "Front" in text and "Isometric" in text
    assert metadata["label_source"] == "measurement_json"
    assert metadata["path"] == str(output)


def test_render_lists_logical_holes(tmp_path):
    fixture = Path(__file__).parent / "fixtures" / "good" / "servo_mount.py"
    execution = execute(fixture.read_text())
    assert execution.ok, execution.error
    # Rebuild the fixture shape only for rendering; labels still come from the
    # executor's independent measurement receipt.
    namespace = {}
    exec(compile(fixture.read_text(), str(fixture), "exec"), namespace)
    output = tmp_path / "servo.svg"
    render_labelled_svg(namespace["result"].val(), execution.measurement, output)
    text = " ".join(ET.parse(output).getroot().itertext())
    assert "Logical holes: 3" in text
    assert "3.40" in text
    assert "center (0.00, 0.00, 20.00)" in text


def test_render_footer_does_not_overlap_holes(tmp_path):
    fixture = Path(__file__).parent / "fixtures" / "good" / "servo_mount.py"
    execution = execute(fixture.read_text())
    namespace = {}
    exec(compile(fixture.read_text(), str(fixture), "exec"), namespace)
    output = tmp_path / "servo.svg"
    render_labelled_svg(namespace["result"].val(), execution.measurement, output)
    root = ET.parse(output).getroot()
    texts = root.findall("svg:text", SVG_NS)
    hole_y = [float(node.attrib["y"]) for node in texts if node.text.startswith("Hole ")]
    footer_y = next(
        float(node.attrib["y"]) for node in texts if node.text.startswith("Label source:")
    )
    assert footer_y > max(hole_y) + 20


def test_executor_persists_render(tmp_path):
    fixture = Path(__file__).parent / "fixtures" / "good" / "plate.py"
    destination = tmp_path / "plate.svg"
    outcome = execute(fixture.read_text(), render_path=destination)
    assert outcome.ok, outcome.error
    assert outcome.render_path == str(destination)
    assert destination.is_file()
    assert "Measured dimensions" in " ".join(ET.parse(destination).getroot().itertext())


def test_view_png_rasterises_the_montage_the_loop_attaches(tmp_path):
    """The artefact the loop attaches to its observation is the four-view montage."""
    shape = cq.Workplane("XY").box(40, 25, 4, centered=(True, True, False)).val()
    measurement = measure_solid(shape)
    measurement["bbox_mm"]["x"] = 99.0
    output = tmp_path / "montage.png"

    try:
        metadata = render_views_png(shape, measurement, output)
    except RuntimeError as error:  # no resvg / rsvg-convert / cairosvg on this machine
        pytest.skip(f"no SVG rasteriser available: {error}")

    assert output.is_file() and output.stat().st_size > 0
    assert output.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert metadata["path"] == str(output)
    assert metadata["views"] == ["Front", "Right", "Top", "Isometric"]

    svg_text = " ".join(ET.parse(metadata["svg_path"]).getroot().itertext())
    assert "Measured dimensions" not in svg_text
    assert "99.00" not in svg_text


def test_the_montage_is_four_named_views_and_carries_no_measurements(tmp_path):
    """A8: the picture carries form, the tool text carries numbers.

    The card this replaced spent half its canvas restating the census in pixels, and a model shown a
    number inside an image reads it as a measurement rather than as a label. So the grid fills the
    canvas, one thin strip names the views, and not one measured digit is drawn.
    """
    shape = cq.Workplane("XY").box(60, 20, 10, centered=(True, True, False)).val()
    measurement = measure_solid(shape)
    measurement["bbox_mm"]["x"] = 99.0

    metadata = render_views_png(shape, measurement, tmp_path / "montage.png")
    root = ET.parse(metadata["svg_path"]).getroot()

    assert root.attrib["width"] == "1024"
    assert root.attrib["height"] == "1092"
    assert [group.attrib["data-view"] for group in root.findall("svg:g", SVG_NS)] == [
        "Front", "Right", "Top", "Isometric",
    ]

    text = " ".join(root.itertext())
    assert "Measured dimensions" not in text
    assert "99.00" not in text
    assert "60.00" not in text and "20.00" not in text and "10.00" not in text
    # The strip that replaces the card still says which view is which.
    # Each view is named on its own header line, so the labels are the view names as written.
    assert "Front" in text and "Right" in text and "Top" in text and "Isometric" in text


def test_every_montage_view_is_drawn_at_the_same_scale(tmp_path):
    """One scale across the four views is the only thing that makes them comparable.

    getSVG fits each view to the box it is given, so four calls at the same size return four
    different scales. Left alone, a front view of a wide plate and a top view of that same plate
    disagree about how long the plate is, and a model comparing them measures neither.
    """
    shape = cq.Workplane("XY").box(60, 20, 10, centered=(True, True, False)).val()

    metadata = render_views_png(shape, measure_solid(shape), tmp_path / "montage.png")
    _, scales = _view_geometry(Path(metadata["svg_path"]))

    assert len(scales) == 4
    assert len({round(scale, 6) for scale in scales.values()}) == 1


def test_the_montage_orients_each_view_the_way_its_name_says(tmp_path):
    """CadQuery chooses its own projection frame, so a view has to be turned upright afterwards.

    A box 60 x 20 x 10 drawn with ``projectionDir=(0, -1, 0)`` comes out with its 60 mm axis
    vertical, which is the defect the old card's docstring warned about and never fixed: a
    hand-built front cell labels a rotated drawing. The ratios asserted here are the part's own --
    6:1 seen from the front, 2:1 from the right, 3:1 from above.
    """
    shape = cq.Workplane("XY").box(60, 20, 10, centered=(True, True, False)).val()

    metadata = render_views_png(shape, measure_solid(shape), tmp_path / "montage.png")
    extents, _ = _view_geometry(Path(metadata["svg_path"]))

    for name, (width_mm, height_mm) in (("Front", (60, 10)), ("Right", (20, 10)),
                                        ("Top", (60, 20))):
        x0, x1, y0, y1 = extents[name]
        assert (x1 - x0) / (y1 - y0) == pytest.approx(width_mm / height_mm, rel=0.02)


def test_every_montage_view_sits_centred_in_its_own_cell(tmp_path):
    """A view that drifts out of its cell is read as a different part's view."""
    shape = cq.Workplane("XY").box(60, 20, 10, centered=(True, True, False)).val()

    metadata = render_views_png(shape, measure_solid(shape), tmp_path / "montage.png")
    extents, _ = _view_geometry(Path(metadata["svg_path"]))

    for index, name in enumerate(("Front", "Right", "Top", "Isometric")):
        x0, x1, y0, y1 = extents[name]
        assert (x0 + x1) / 2 == pytest.approx((index % 2) * 512 + 256, abs=1.0), name
        assert (y0 + y1) / 2 == pytest.approx(
            (index // 2) * (512 + 34) + 34 + 256, abs=1.0
        ), name


def _pen_holder_shape() -> cq.Shape:
    return (
        cq.Workplane("XY")
        .circle(27.5)
        .extrude(95.0)
        .faces(">Z")
        .workplane(centerOption="CenterOfBoundBox")
        .hole(49.0, depth=90.0)
    ).val()


def test_render_draws_hidden_edges_and_a_section_view(tmp_path):
    """A cavity the outer silhouette hides must still be visible: dashed edges plus a cut."""
    shape = _pen_holder_shape()
    measurement = measure_solid(shape)
    output = tmp_path / "pen.svg"
    render_labelled_svg(shape, measurement, output)
    text = " ".join(ET.parse(output).getroot().itertext())
    assert "Section" in text
    root = ET.parse(output).getroot()
    dashed = [
        element
        for element in root.iter()
        if "dash" in json.dumps(element.attrib).lower()
    ]
    assert dashed, "hidden edges should be drawn dashed, not omitted"


def test_unlabelled_render_omits_measured_dimensions(tmp_path):
    output = tmp_path / "plain.svg"
    render_labelled_svg(
        _pen_holder_shape(), {"bbox_mm": {"x": 55.0, "y": 55.0, "z": 95.0}}, output, labelled=False
    )
    text = " ".join(ET.parse(output).getroot().itertext())
    assert "Measured dimensions" not in text
    assert "55.00" not in text
    assert "Isometric" in text
