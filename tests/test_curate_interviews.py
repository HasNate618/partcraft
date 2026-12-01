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
