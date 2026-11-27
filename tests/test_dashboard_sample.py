import json
from pathlib import Path

import cadquery as cq
import pytest

from harness.measure import measure_solid

SAMPLES = Path(__file__).parents[1] / "prototypes" / "cad-viewer" / "samples"


def test_dashboard_sample_geometry_and_receipt():
    for name in ("part.step", "part.stl", "part.svg", "part.gcode", "receipt.json"):
        path = SAMPLES / name
        assert path.is_file(), path
        assert path.stat().st_size > 0, path

    imported = cq.importers.importStep(str(SAMPLES / "part.step"))
    measurement = measure_solid(imported.val())
    assert measurement["bbox_mm"]["x"] == pytest.approx(40)
    assert measurement["bbox_mm"]["y"] == pytest.approx(40)
    assert measurement["bbox_mm"]["z"] == pytest.approx(6)
    assert measurement["hole_count"] == 4
    assert measurement["valid"] is True
    assert measurement["watertight"] is True

    receipt = json.loads((SAMPLES / "receipt.json").read_text())
    assert receipt["schema_version"] == 3
    assert receipt["execution"]["measurement"]["bbox_mm"]["x"] == pytest.approx(40)
    assert receipt["execution"]["measurement"]["hole_count"] == 4
    assert receipt["print_verdict"]["print_ready"] is True
