"""The interview manifest must append, so a long run can be resumed without losing work."""
import importlib.util
import json
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "curate_interviews.py"


def load():
    spec = importlib.util.spec_from_file_location("curate_interviews", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_existing_runs_reads_case_and_run(tmp_path):
    module = load()
    path = tmp_path / "m.jsonl"
    path.write_text(
        json.dumps({"case_id": "cx-001", "run": 1}) + "\n"
        + json.dumps({"case_id": "cx-001", "run": 2}) + "\n"
        + "not json\n"
    )
    assert module.existing_runs(path) == {("cx-001", 1), ("cx-001", 2)}


def test_missing_manifest_has_no_runs(tmp_path):
    assert load().existing_runs(tmp_path / "absent.jsonl") == set()


def test_an_interview_record_carries_the_truth_it_was_graded_against():
    """Without the expected values a record claiming perfect recall is unfalsifiable."""
    from types import SimpleNamespace

    from partcraft.interview import Brief, HiddenDimension, NumberMention, Transcript, Turn
    from scripts.curate_interviews import _interview_record

    holder = Brief(
        case_id="cx-005",
        prompt="A gearbox cover, 110 mm outer diameter.",
        hidden=(HiddenDimension(label="diameter", value=110.0, unit="mm"),),
    )
    transcript = Transcript(
        turns=(Turn("user", "It's 165 mm.", loss=False),),
        numbers=(NumberMention(165.0, "mm", "user_typed", "diameter"),),
        policy="wrong_dimension",
    )
    client = SimpleNamespace(config=SimpleNamespace(model="m", endpoint="e", temperature=0.0))

    record = _interview_record("cx-005", holder, transcript, client, "wrong_dimension")

    assert record["expected"] == [{"label": "diameter", "value": 110.0, "unit": "mm"}]
    assert record["passed"] is False
    assert record["recall"] == 0.0
