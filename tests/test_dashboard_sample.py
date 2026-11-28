import hashlib
import json
from pathlib import Path

import cadquery as cq
import pytest

from partcraft.measure import measure_solid

SAMPLES = Path(__file__).parents[1] / "prototypes" / "cad-viewer" / "samples"
ROOT = Path(__file__).parents[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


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
    recorded = receipt["execution"]["measurement"]
    for field in (
        "area_mm2",
        "cylinder_count",
        "face_count",
        "hole_count",
        "solid_count",
        "volume_mm3",
    ):
        assert measurement[field] == pytest.approx(recorded[field]), field
    for field in ("x", "y", "z", "min", "max"):
        assert measurement["bbox_mm"][field] == pytest.approx(recorded["bbox_mm"][field]), field
    for field in ("valid", "watertight"):
        assert measurement[field] is recorded[field], field
    assert measurement["units"] == recorded["units"] == "mm"

    expected_paths = {
        "step_path": "prototypes/cad-viewer/samples/part.step",
        "stl_path": "prototypes/cad-viewer/samples/part.stl",
        "render_path": "prototypes/cad-viewer/samples/part.svg",
    }
    for attempt in [receipt["execution"], *receipt["attempts"]]:
        for field, expected in expected_paths.items():
            assert attempt[field] == expected
            assert not Path(attempt[field]).is_absolute()

    slicer = receipt["print_verdict"]["slicer"]
    assert slicer["stl_sha256"] == sha256(SAMPLES / "part.stl")
    assert slicer["gcode_sha256"] == sha256(SAMPLES / "part.gcode")
    assert receipt["print_verdict"]["gcode_bytes"] == (SAMPLES / "part.gcode").stat().st_size
    assert str(ROOT) not in slicer["stdout"]
    assert str(ROOT) not in slicer["stderr"]
    assert receipt["print_verdict"]["print_ready"] is True
