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


def test_no_committed_interview_record_passes_with_a_contradicted_value():
    """The manifests are evidence. A record that disagrees with its own truth is not evidence."""
    import json
    from pathlib import Path

    from partcraft.evaluation import load_cases
    from partcraft.interview import values_agree

    cases = {case.case_id: case for case in load_cases(Path("data/cases/dev.jsonl"))}
    briefs = {}
    for line in Path("data/briefs/dev_complex.jsonl").read_text().splitlines():
        data = json.loads(line)
        briefs[data["case_id"]] = {i["label"]: float(i["value"]) for i in data["hidden"]}

    def truth(case_id):
        case = cases.get(case_id)
        if case is not None and case.spec is not None:
            values = {
                "length": case.spec.L,
                "width": case.spec.W,
                "thickness": case.spec.T,
            }
            if case.spec.holes:
                values["hole"] = case.spec.holes[0].d
            return values
        return briefs.get(case_id, {})

    def stated(label, numbers):
        if label == "hole":
            holes = [n["value"] for n in numbers if n["label"].startswith("hole")]
            return holes[0] if holes else None
        return next(
            (n["value"] for n in numbers if n["label"] == label and n.get("unit") == "mm"),
            None,
        )

    offenders = []
    for name in ("interviews.jsonl", "interviews-complex.jsonl"):
        path = Path("data/manifests") / name
        for line in path.read_text().splitlines():
            record = json.loads(line)
            if not record.get("passed"):
                continue
            for label, value in truth(record["case_id"]).items():
                got = stated(label, record["numbers"])
                if got is None or not values_agree(got, value):
                    offenders.append((name, record["case_id"], label, got, value))

    assert not offenders, offenders


def test_a_passed_interview_can_be_built_from_what_the_user_stated(tmp_path, monkeypatch):
    """The interview teaches asking; building from its outcome teaches the pair."""
    from types import SimpleNamespace

    import partcraft.curation as curation
    from partcraft.interview import Brief, HiddenDimension, NumberMention, Transcript, Turn
    from scripts.curate_interviews import _build_from_interview

    captured: dict = {}

    def fake_curate(case, teacher, *, results_dir, max_attempts):
        captured["case"] = case
        captured["max_attempts"] = max_attempts
        return SimpleNamespace(
            status="failed",
            stop_reason="attempts_exhausted",
            attempts=[SimpleNamespace(print_verdict={"print_ready": False})],
        )

    monkeypatch.setattr(curation, "curate_case", fake_curate)
    holder = Brief(
        case_id="cx-bare",
        prompt="A rack for my spanners, the longest is 240 mm.",
        hidden=(
            HiddenDimension(label="length", value=240.0, unit="mm"),
            HiddenDimension(label="width", value=60.0, unit="mm"),
        ),
    )
    transcript = Transcript(
        turns=(Turn("user", holder.prompt, loss=False),),
        numbers=(NumberMention(240.0, "mm", "user_typed", "length"),),
        policy="cooperative",
    )
    args = SimpleNamespace(build_dir=tmp_path, build_attempts=2)

    record = _build_from_interview("cx-bare", holder, transcript, 1, args, object())

    case = captured["case"]
    assert "length 240 mm" in case.prompt
    assert "width" not in case.prompt, "a dimension the user never gave must not be invented"
    assert case.print_intent is True
    assert record["print_ready"] is False
    assert record["status"] == "failed"
