import json
import re
from pathlib import Path

import pytest

from partcraft.executor import execute
from partcraft.receipt import carryover_prompt, dump_evidence, load_measurement, save_receipt


def _plate_execution():
    return execute(
        "import cadquery as cq\n"
        "result = cq.Workplane('XY').box(20, 20, 4).faces('>Z').workplane().hole(3.4)\n"
    )


def test_receipt_round_trip_and_measurement_carryover(tmp_path):
    execution = _plate_execution()
    assert execution.ok, execution.error
    saved = save_receipt(
        tmp_path,
        prompt="make a leaf",
        execution=execution,
        metadata={"family": "plate", "arm": "fixture"},
    )
    receipt = json.loads(Path(saved["path"]).read_text())
    assert receipt["schema_version"] == 3
    assert receipt["execution"]["measurement"]["hole_count"] == 1
    assert receipt["metadata"] == {"family": "plate", "arm": "fixture"}

    measurement = load_measurement(tmp_path, saved["run_id"])
    assert measurement["holes"][0]["radius"] == pytest.approx(1.7)


def test_unknown_run_has_no_carryover(tmp_path):
    with pytest.raises(KeyError, match="unknown run"):
        load_measurement(tmp_path, "does-not-exist")


def test_followup_pin_uses_measured_bore(tmp_path):
    leaf = _plate_execution()
    saved = save_receipt(tmp_path, prompt="make a leaf", execution=leaf)
    measurement = load_measurement(tmp_path, saved["run_id"])
    bore_diameter = measurement["holes"][0]["radius"] * 2
    clearance = 0.2
    pin_diameter = bore_diameter - clearance
    pin = execute(
        "import cadquery as cq\n"
        f"result = cq.Workplane('XY').circle({pin_diameter / 2}).extrude(10)\n"
    )
    assert pin.ok, pin.error
    assert pin.measurement["bbox_mm"]["x"] == pytest.approx(pin_diameter)
    prompt = carryover_prompt(tmp_path, saved["run_id"], "make a pin to fit the bore")
    assert "Measurements from the previous part" in prompt
    assert '"radius": 1.7' in prompt


def test_corrupt_receipt_fails_evidence_dump_clearly(tmp_path):
    corrupt = tmp_path / "runs" / "broken" / "receipt.json"
    corrupt.parent.mkdir(parents=True)
    corrupt.write_text("{not json")
    with pytest.raises(ValueError, match="corrupt receipt"):
        dump_evidence(tmp_path)


def test_structurally_corrupt_receipt_names_path(tmp_path):
    corrupt = tmp_path / "runs" / "broken" / "receipt.json"
    corrupt.parent.mkdir(parents=True)
    corrupt.write_text('{"schema_version": 2}')
    with pytest.raises(ValueError, match=rf"corrupt receipt: {re.escape(str(corrupt))}"):
        dump_evidence(tmp_path)


def test_evidence_dump_is_deterministic(tmp_path):
    execution = _plate_execution()
    save_receipt(tmp_path, prompt="first", execution=execution, metadata={"arm": "base"})
    save_receipt(
        tmp_path,
        prompt="second",
        execution=execution,
        print_verdict={"print_ready": True, "hard_warnings": []},
        metadata={"arm": "sft"},
    )

    first = dump_evidence(tmp_path)
    first_bytes = {path.name: path.read_bytes() for path in first}
    second = dump_evidence(tmp_path)
    second_bytes = {path.name: path.read_bytes() for path in second}
    assert first_bytes == second_bytes

    summary = json.loads((tmp_path / "summary.json").read_text())
    assert summary["runs"] == 2
    assert summary["exec_rate"] == 1.0
    assert summary["print_ready_rate"] == 1.0
    assert "base" in (tmp_path / "summary.md").read_text()
