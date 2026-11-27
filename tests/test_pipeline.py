import json
from pathlib import Path

from harness.pipeline import run_program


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
    assert receipt["execution"]["render_path"] == str(receipt_path.parent / "part.svg")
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
