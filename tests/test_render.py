import xml.etree.ElementTree as ET
from pathlib import Path

import cadquery as cq

from partcraft.executor import execute
from partcraft.measure import measure_solid
from partcraft.render import render_labelled_svg

SVG_NS = {"svg": "http://www.w3.org/2000/svg"}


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
