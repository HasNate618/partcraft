import hashlib
import json
from pathlib import Path

import pytest

from partcraft.pipeline import run_program, slice_existing_run


@pytest.mark.slow  # slices: needs PrusaSlicer on PATH, which the fast lane does not assume
def test_run_program_persists_complete_evidence(tmp_path):
    result = run_program(
        "import cadquery as cq\nresult = cq.Workplane('XY').box(20, 10, 4)\n",
        prompt="make a small plate",
        results_dir=tmp_path,
        metadata={"arm": "fixture", "family": "plate"},
        model_output=False,
    )
    receipt_path = Path(result["path"])
    receipt = json.loads(receipt_path.read_text())
    assert result["execution"].ok
    assert result["print_verdict"]["print_ready"] is True
    assert receipt["execution"]["render_path"] == str(receipt_path.parent / "part.png")
    assert receipt["execution"]["step_path"] == str(receipt_path.parent / "part.step")
    assert Path(receipt["execution"]["stl_path"]).is_file()
    assert Path(receipt["execution"]["step_path"]).is_file()
    assert Path(receipt["execution"]["render_path"]).is_file()
    assert (receipt_path.parent / "part.gcode").is_file()
    assert receipt["print_verdict"]["slicer"]["profile_sha256"]
    assert receipt["print_verdict"]["gcode_bytes"] > 0


def test_run_program_rejects_model_prose_before_compile(tmp_path):
    output = (
        "Here is your plate:\n"
        "```python\n"
        "import cadquery as cq\n"
        "result = cq.Workplane('XY').box(10, 10, 2)\n"
        "```"
    )
    result = run_program(
        output,
        prompt="make a plate",
        results_dir=tmp_path,
        slice_part=False,
    )
    assert result["execution"].error["code"] == "contract_violation"
    assert result["execution"].error["stage"] == "contract"


def test_run_program_rejects_missing_or_multiple_model_blocks(tmp_path):
    code = "import cadquery as cq\nresult = cq.Workplane('XY').box(10, 10, 2)\n"
    block = f"```python\n{code}```\n"
    for output in (code, block + block, f"```javascript\n{code}```\n"):
        result = run_program(
            output,
            prompt="make a plate",
            results_dir=tmp_path,
            slice_part=False,
        )
        assert result["execution"].error["code"] == "contract_violation"
        assert result["execution"].error["stage"] == "contract"


def test_run_program_accepts_exact_fenced_model_output(tmp_path):
    output = (
        "```python\n"
        "import cadquery as cq\n"
        "result = cq.Workplane('XY').box(10, 10, 2)\n"
        "```\n"
    )
    result = run_program(
        output,
        prompt="make a plate",
        results_dir=tmp_path,
        slice_part=False,
    )
    assert result["execution"].ok, result["execution"].error


def test_run_program_persists_retry_attempts(tmp_path):
    bad = "import cadquery as cq\nresult = cq.Workplane('XY').notARealMethod()\n"
    good = "import cadquery as cq\nresult = cq.Workplane('XY').box(10, 10, 10)\n"

    def generate(prompt, feedback):
        return bad if feedback is None else good

    result = run_program(
        None,
        prompt="make a cube",
        results_dir=tmp_path,
        metadata={"arm": "sft-typed-retry"},
        generate=generate,
        model_output=False,
        slice_part=False,
    )
    receipt = json.loads(Path(result["path"]).read_text())
    assert result["execution"].ok
    assert len(receipt["attempts"]) == 2
    assert receipt["attempts"][0]["error"]["code"] == "api_hallucination"
    assert receipt["attempts"][1]["ok"] is True
    assert receipt["retry"]["mode"] == "typed"
    assert receipt["attempt_transcripts"][0]["program"] == bad
    assert receipt["attempt_transcripts"][0]["feedback"] is None
    assert receipt["attempt_transcripts"][1]["program"] == good
    assert receipt["attempt_transcripts"][1]["feedback"]["line"] == 2


def _seed_sliced_run(tmp_path):
    run_id = "a" * 32
    run_dir = tmp_path / "runs" / run_id
    run_dir.mkdir(parents=True)
    stl_path = run_dir / "part.stl"
    stl_path.write_bytes(b"solid fixture\nendsolid fixture\n")
    gcode_path = run_dir / "part.gcode"
    old_gcode = b"; last good G-code\nG1 X10 Y10 E1\n"
    gcode_path.write_bytes(old_gcode)
    old_verdict = {
        "print_ready": True,
        "hard_warnings": [],
        "gcode_bytes": len(old_gcode),
        "slicer": {"gcode_sha256": hashlib.sha256(old_gcode).hexdigest()},
    }
    receipt_path = run_dir / "receipt.json"
    receipt_path.write_text(
        json.dumps(
            {
                "run_id": run_id,
                "execution": {
                    "ok": True,
                    "stl_path": str(stl_path),
                    "dfam": {"dfam_pass": True, "hard_warnings": []},
                },
                "print_verdict": old_verdict,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return run_dir, receipt_path, gcode_path


def test_slice_existing_run_replaces_gcode_after_usable_verdict(tmp_path, monkeypatch):
    run_dir, receipt_path, gcode_path = _seed_sliced_run(tmp_path)
    old_gcode = gcode_path.read_bytes()
    old_receipt = receipt_path.read_bytes()
    new_gcode = b"; replacement G-code\nG1 X20 Y20 E2\n"
    verdict = {"print_ready": True, "hard_warnings": [], "gcode_bytes": len(new_gcode)}

    def fake_judge(stl_path, dfam, output_gcode):
        assert output_gcode.parent == run_dir
        assert output_gcode != gcode_path
        assert gcode_path.read_bytes() == old_gcode
        assert receipt_path.read_bytes() == old_receipt
        output_gcode.write_bytes(new_gcode)
        return verdict

    monkeypatch.setattr("partcraft.pipeline.judge_print", fake_judge)

    receipt = slice_existing_run(tmp_path, "a" * 32)

    assert receipt["print_verdict"] == verdict
    assert gcode_path.read_bytes() == new_gcode
    assert json.loads(receipt_path.read_text())["print_verdict"] == verdict
    assert not list(run_dir.glob(".part-*.gcode"))


@pytest.mark.parametrize("failure", ["raise", "empty", "missing", "verdict"])
def test_failed_reslice_preserves_previous_gcode_and_receipt(tmp_path, monkeypatch, failure):
    run_dir, receipt_path, gcode_path = _seed_sliced_run(tmp_path)
    before = {path.name: path.read_bytes() for path in run_dir.iterdir()}
    old_gcode = before["part.gcode"]
    old_receipt = json.loads(before["receipt.json"])

    def fake_judge(stl_path, dfam, output_gcode):
        assert output_gcode.parent == run_dir
        assert output_gcode != gcode_path
        if failure == "raise":
            output_gcode.write_bytes(b"truncated")
            raise RuntimeError("slicer failed after writing output")
        if failure == "empty":
            output_gcode.write_bytes(b"")
        if failure == "verdict":
            output_gcode.write_bytes(b"replacement without a verdict\n")
            return {}
        return {"print_ready": True}

    monkeypatch.setattr("partcraft.pipeline.judge_print", fake_judge)
    expected_error = RuntimeError if failure == "raise" else ValueError

    with pytest.raises(expected_error):
        slice_existing_run(tmp_path, "a" * 32)

    after = {path.name: path.read_bytes() for path in run_dir.iterdir()}
    assert after == before
    assert gcode_path.read_bytes() == old_gcode
    receipt = json.loads(receipt_path.read_text())
    assert receipt == old_receipt
    assert receipt["print_verdict"]["print_ready"] is True
    assert receipt["print_verdict"]["gcode_bytes"] == len(old_gcode)
    assert receipt["print_verdict"]["slicer"]["gcode_sha256"] == hashlib.sha256(
        old_gcode
    ).hexdigest()


@pytest.mark.parametrize("missing", ["stl", "dfam"])
def test_slice_existing_run_requires_persisted_stl_and_dfam(tmp_path, monkeypatch, missing):
    run_dir, receipt_path, _ = _seed_sliced_run(tmp_path)
    receipt = json.loads(receipt_path.read_text())
    if missing == "stl":
        receipt["execution"]["stl_path"] = str(run_dir / "missing.stl")
    else:
        receipt["execution"]["dfam"] = None
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")

    def unexpected_judge(*args):
        pytest.fail("slicing started without persisted STL and DfAM evidence")

    monkeypatch.setattr("partcraft.pipeline.judge_print", unexpected_judge)

    with pytest.raises(ValueError, match="STL or DfAM"):
        slice_existing_run(tmp_path, "a" * 32)
