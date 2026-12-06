"""Offline tests for pilot reporting, pilot planning, and the pilot CLI."""

from __future__ import annotations

import hashlib
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from partcraft import curation
from partcraft.evaluation import (
    PILOT_GATE_EXEC_RATE,
    PILOT_GATE_TIER1_SPEC_PASS,
    PILOT_SEED,
    Case,
    build_pilot_plan,
    case_from_spec,
    load_pilot_records,
    sample_pilot_specs,
    summarize_pilot,
    write_pilot_report,
)
from partcraft.verbalizer import verbalize

# Slow lane: this test pays a fixed external-process price for a worker or the slicer.
pytestmark = pytest.mark.slow



@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def deny(*args, **kwargs):
        raise AssertionError("network access during pilot reporting tests")

    monkeypatch.setattr(socket.socket, "connect", deny)
    monkeypatch.setattr(socket.socket, "connect_ex", deny)
    monkeypatch.setattr(socket, "create_connection", deny)


def test_socket_fixture_denies_a_real_connection_attempt():
    with pytest.raises(AssertionError, match="network access during pilot reporting tests"):
        socket.create_connection(("127.0.0.1", 9))


def record(**changes) -> dict:
    base = {
        "case_id": "pilot-plate-001",
        "tier": 1,
        "family": "plate",
        "exec": True,
        "error_code": None,
        "spec_pass": True,
        "unasserted_count": 0,
        "print_ready": True,
        "attempt_count": 1,
        "first_exec": True,
        "first_spec_pass": True,
        "final_exec": True,
        "final_spec_pass": True,
        "repair_used": False,
        "receipt_complete": True,
        "usage": {"prompt_tokens": 100, "completion_tokens": 20},
        "latency_s": 1.0,
        "transport_failure": False,
    }
    base.update(changes)
    return base


def gate_records(
    *,
    tier1_pass: int = 7,
    tier1_total: int = 10,
    total: int = 20,
    exec_pass: int = 20,
    unasserted: int = 0,
    receipt_complete: bool = True,
) -> list[dict]:
    records = []
    for index in range(total):
        tier = 1 if index < tier1_total else 2
        final_pass = index < tier1_pass if tier == 1 else True
        records.append(
            record(
                case_id=f"pilot-{index:03d}",
                tier=tier,
                family="plate" if tier == 1 else "l_bracket",
                exec=index < exec_pass,
                first_spec_pass=final_pass,
                final_spec_pass=final_pass,
                unasserted_count=unasserted if index == 0 else 0,
                receipt_complete=receipt_complete,
            )
        )
    return records


def test_report_separates_first_attempt_final_and_repair_rates():
    report = summarize_pilot(
        [
            {"first_spec_pass": True, "final_spec_pass": True, "repair_used": False},
            {"first_spec_pass": False, "final_spec_pass": True, "repair_used": True},
            {"first_spec_pass": False, "final_spec_pass": False, "repair_used": True},
        ]
    )

    assert report["first_spec_pass_rate"] == pytest.approx(1 / 3)
    assert report["final_spec_pass_rate"] == pytest.approx(2 / 3)
    assert report["repair_success_rate"] == pytest.approx(1 / 2)


def test_repaired_case_counts_once_in_first_and_final_columns():
    report = summarize_pilot(
        [
            {
                "first_spec_pass": True,
                "final_spec_pass": True,
                "repair_used": False,
                "exec": True,
            },
            {
                "first_spec_pass": False,
                "final_spec_pass": True,
                "repair_used": True,
                "exec": True,
            },
        ]
    )

    assert report["cases"] == 2
    assert report["first_spec_pass_rate"] == pytest.approx(1 / 2)
    assert report["final_spec_pass_rate"] == pytest.approx(1.0)
    assert report["repair_used_rate"] == pytest.approx(1 / 2)
    assert report["repair_success_rate"] == pytest.approx(1.0)


def test_repair_usage_falls_back_to_attempt_count_and_absent_keys_stay_absent():
    report = summarize_pilot(
        [
            {"exec": True, "attempt_count": 1, "final_spec_pass": True},
            {"exec": True, "attempt_count": 3, "final_spec_pass": False},
        ]
    )

    assert report["repair_used_rate"] == pytest.approx(1 / 2)
    assert report["repair_success_rate"] == pytest.approx(0.0)
    assert report["first_spec_pass_rate"] is None


def test_empty_input_yields_none_rates_not_zero():
    report = summarize_pilot([])

    assert report["cases"] == 0
    for key in (
        "exec_rate_evidence_weighted",
        "first_spec_pass_rate",
        "final_spec_pass_rate",
        "repair_used_rate",
        "repair_success_rate",
        "print_ready_rate",
        "unasserted_total",
        "unasserted_mean",
        "prompt_tokens",
        "completion_tokens",
        "latency_p50_s",
        "latency_p95_s",
        "tier1_final_spec_pass_rate_evidence_weighted",
        "gate_exec_rate",
        "gate_tier1_final_spec_pass_rate",
    ):
        assert report[key] is None, key
    assert report["error_classes"] == {}
    assert report["transport_failures"] == 0
    assert report["gate_passed"] is False


def test_reports_per_family_and_per_tier():
    report = summarize_pilot(
        [
            record(case_id="a", family="plate", tier=1, exec=True, final_spec_pass=True),
            record(case_id="b", family="plate", tier=1, exec=False, final_spec_pass=False),
            record(
                case_id="c",
                family="u_bracket",
                tier=2,
                exec=True,
                final_spec_pass=False,
                error_code="spec_mismatch",
            ),
        ]
    )

    assert report["families"]["plate"]["cases"] == 2
    assert report["families"]["plate"]["exec_rate_evidence_weighted"] == pytest.approx(1 / 2)
    assert report["families"]["u_bracket"]["final_spec_pass_rate"] == pytest.approx(0.0)
    assert report["tiers"][1]["exec_rate_evidence_weighted"] == pytest.approx(1 / 2)
    assert report["tiers"][2]["error_classes"] == {"spec_mismatch": 1}


def test_report_reports_percentiles_tokens_errors_and_unasserted_counts():
    report = summarize_pilot(
        [
            record(case_id="a", latency_s=1.0, error_code="api_hallucination", unasserted_count=0),
            record(case_id="b", latency_s=2.0, unasserted_count=1, transport_failure=True),
            record(case_id="c", latency_s=3.0, error_code="api_hallucination", unasserted_count=0),
            record(case_id="d", latency_s=4.0, unasserted_count=2),
        ]
    )

    assert report["latency_p50_s"] == pytest.approx(2.0)
    assert report["latency_p95_s"] == pytest.approx(4.0)
    assert report["prompt_tokens"] == 400
    assert report["completion_tokens"] == 80
    assert report["error_classes"] == {"api_hallucination": 2}
    assert report["unasserted_total"] == 3
    assert report["unasserted_mean"] == pytest.approx(3 / 4)
    assert report["transport_failures"] == 1


def test_gate_requires_all_four_conditions():
    passed = summarize_pilot(gate_records())
    assert passed["gate_passed"] is True
    assert passed["gate_exec_rate"] == passed["exec_rate_evidence_weighted"]
    assert (
        passed["gate_tier1_final_spec_pass_rate"]
        == passed["tier1_final_spec_pass_rate_evidence_weighted"]
    )

    assert summarize_pilot(gate_records(tier1_pass=6))["gate_passed"] is False
    assert summarize_pilot(gate_records(exec_pass=17))["gate_passed"] is False
    assert summarize_pilot(gate_records(unasserted=1))["gate_passed"] is False
    assert summarize_pilot(gate_records(receipt_complete=False))["gate_passed"] is False


def test_gate_counts_absent_evidence_as_not_passed():
    records = []
    for index in range(40):
        if index < 26:
            exec_ok = True
            final_pass = True
        elif index < 30:
            exec_ok = False
            final_pass = None
        else:
            exec_ok = True
            final_pass = False
        records.append(
            record(
                case_id=f"pilot-{index:03d}",
                tier=1,
                family="plate",
                exec=exec_ok,
                first_spec_pass=final_pass,
                final_spec_pass=final_pass,
                receipt_complete=True,
                unasserted_count=0,
            )
        )

    report = summarize_pilot(records)

    assert report["tier1_final_spec_pass_rate_evidence_weighted"] == pytest.approx(26 / 36)
    assert report["gate_tier1_final_spec_pass_rate"] == pytest.approx(26 / 40)
    assert report["gate_exec_rate"] == pytest.approx(36 / 40)
    assert report["gate_passed"] is False


def test_gate_uses_final_spec_pass_not_first_attempt():
    records = [
        record(
            case_id=f"pilot-{index:03d}",
            tier=1,
            family="plate",
            first_spec_pass=index < 3,
            final_spec_pass=True,
            receipt_complete=True,
            unasserted_count=0,
        )
        for index in range(10)
    ]

    report = summarize_pilot(records)

    assert report["first_spec_pass_rate"] == pytest.approx(3 / 10)
    assert report["final_spec_pass_rate"] == pytest.approx(1.0)
    assert report["gate_passed"] is True


def test_pilot_plan_is_deterministic_and_stratified():
    first = build_pilot_plan()
    second = build_pilot_plan()

    assert json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)
    assert first["seed"] == PILOT_SEED
    assert first["prompt_policy"] == "verbatim|noise=False"
    assert first["spec_count"] == 100
    assert first["candidate_count"] == len(first["candidates"])
    assert first["estimated_max_generations"] == first["candidate_count"] * 3
    assert {
        family: strata["sampled"] for family, strata in first["family_strata"].items()
    } == {"plate": 25, "block": 25, "l_bracket": 25, "u_bracket": 25}
    assert {
        family: strata["tier"] for family, strata in first["family_strata"].items()
    } == {"plate": 1, "block": 1, "l_bracket": 2, "u_bracket": 2}


def test_pilot_plan_cli_output_is_byte_identical_across_invocations(capsys):
    assert curation.main(["--pilot-plan"]) == 0
    first = capsys.readouterr().out
    assert curation.main(["--pilot-plan"]) == 0
    second = capsys.readouterr().out

    assert first == second
    assert json.loads(first)["seed"] == PILOT_SEED


def test_plan_excludes_a_spec_whose_prompt_collides_with_dev_or_eval(tmp_path):
    family, spec = sample_pilot_specs(seed=PILOT_SEED, per_family=1)[0]
    prompt = verbalize(spec, noise=False)
    case = case_from_spec(
        spec,
        case_id=f"dev-{family}-collision",
        split="dev",
        tier=1,
        prompt=prompt,
    )
    reference = tmp_path / "dev.jsonl"
    reference.write_text(
        json.dumps(
            {
                "case_id": case.case_id,
                "split": case.split,
                "tier": case.tier,
                "family": case.family,
                "assertable": case.assertable,
                "spec": spec.to_dict(),
                "prompt": case.prompt,
            }
        )
        + "\n",
        encoding="utf-8",
    )

    plan = build_pilot_plan(case_files=[reference])

    assert plan["spec_count"] == 100
    assert plan["candidate_count"] == 100 - len(plan["excluded_hashes"])
    assert len(plan["excluded_hashes"]) > 1
    assert [entry["case_id"] for entry in plan["excluded_hashes"]][0] == "pilot-plate-001"
    excluded = plan["excluded_hashes"][0]
    assert excluded["prompt_hash"] == hashlib.sha256(prompt.encode()).hexdigest()
    assert excluded["reason"].startswith("prompt hash matches")


def test_plan_mode_denies_network_and_writes_no_results(tmp_path):
    repository = Path(__file__).resolve().parents[1]
    script = (
        "import socket\n"
        "def deny(*args, **kwargs):\n"
        "    raise AssertionError('network access during pilot planning')\n"
        "socket.socket.connect = deny\n"
        "socket.socket.connect_ex = deny\n"
        "socket.create_connection = deny\n"
        "from partcraft.curation import main\n"
        "raise SystemExit(main(['--pilot-plan']))\n"
    )
    environment = {**os.environ, "PYTHONPATH": str(repository)}

    completed = subprocess.run(
        [sys.executable, "-c", script],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=120,
        env=environment,
    )

    assert completed.returncode == 0, completed.stderr
    plan = json.loads(completed.stdout)
    assert plan["seed"] == PILOT_SEED
    assert not (tmp_path / "results").exists()
    assert not (tmp_path / "data").exists()


def test_dry_run_prints_plan_without_constructing_a_teacher(monkeypatch, capsys):
    def forbidden(config):
        raise AssertionError("dry-run must not construct a teacher client")

    monkeypatch.setattr(curation, "TeacherClient", forbidden)

    assert curation.main(["--dry-run"]) == 0

    plan = json.loads(capsys.readouterr().out)
    assert plan["seed"] == PILOT_SEED
    assert plan["candidate_count"] > 0


def test_load_pilot_records_scores_completed_pilot_results(tmp_path):
    case = Case("pilot-open-001", "dev", 2, "open_ended", False, None, "Build a phone stand.")
    case_dir = tmp_path / "runs" / case.case_id
    receipt_dir = case_dir / "runs" / "harness-attempt-1"
    receipt_dir.mkdir(parents=True)
    (receipt_dir / "receipt.json").write_text(
        json.dumps({"run_id": "harness-attempt-1"}), encoding="utf-8"
    )
    attempts = [
        {
            "attempt": 1,
            "run_id": "harness-attempt-1",
            "execution": {"ok": True, "measurement": None, "error": None},
            "print_verdict": {"print_ready": True},
            "usage": {"prompt_tokens": 10, "completion_tokens": 2},
            "latency_s": 0.5,
        }
    ]
    (case_dir / "attempts.jsonl").write_text(
        "".join(json.dumps(attempt) + "\n" for attempt in attempts),
        encoding="utf-8",
    )
    (case_dir / "curation.json").write_text(
        json.dumps({"complete": True, "transport_error": None}),
        encoding="utf-8",
    )

    records = load_pilot_records(tmp_path, [case])

    assert records[0]["case_id"] == "pilot-open-001"
    assert records[0]["exec"] is True
    assert records[0]["final_spec_pass"] is None
    assert records[0]["repair_used"] is False
    assert records[0]["receipt_complete"] is True
    assert records[0]["transport_failure"] is False
    assert records[0]["usage"] == {"prompt_tokens": 10, "completion_tokens": 2}
    assert records[0]["latency_s"] == pytest.approx(0.5)


def test_receipt_must_parse_as_a_non_empty_dict(tmp_path):
    case = Case("pilot-open-002", "dev", 2, "open_ended", False, None, "Build a stand.")
    case_dir = tmp_path / "runs" / case.case_id
    receipt_dir = case_dir / "runs" / "harness-attempt-1"
    receipt_dir.mkdir(parents=True)
    (receipt_dir / "receipt.json").write_text("", encoding="utf-8")
    (case_dir / "attempts.jsonl").write_text(
        json.dumps(
            {
                "attempt": 1,
                "run_id": "harness-attempt-1",
                "execution": {"ok": True, "measurement": None, "error": None},
                "print_verdict": {"print_ready": True},
                "usage": {},
                "latency_s": 0.5,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    (case_dir / "curation.json").write_text(
        json.dumps({"complete": True, "transport_error": None}),
        encoding="utf-8",
    )

    records = load_pilot_records(tmp_path, [case])

    assert records[0]["receipt_complete"] is False


def test_missing_attempts_with_a_transport_error_yields_a_degraded_record(tmp_path):
    _, spec = sample_pilot_specs(seed=PILOT_SEED, per_family=1)[0]
    case = case_from_spec(
        spec,
        case_id="pilot-plate-empty",
        split="dev",
        tier=1,
        prompt=verbalize(spec, noise=False),
    )
    case_dir = tmp_path / "runs" / case.case_id
    case_dir.mkdir(parents=True)
    (case_dir / "curation.json").write_text(
        json.dumps(
            {
                "case_id": case.case_id,
                "tier": 1,
                "family": "plate",
                "complete": False,
                "transport_error": "quota exhausted",
            }
        ),
        encoding="utf-8",
    )

    records = load_pilot_records(tmp_path, [case])
    report = summarize_pilot(records)

    assert records[0]["exec"] is None
    assert records[0]["spec_pass"] is None
    assert records[0]["first_spec_pass"] is None
    assert records[0]["final_spec_pass"] is None
    assert records[0]["repair_used"] is False
    assert records[0]["attempt_count"] == 0
    assert records[0]["receipt_complete"] is False
    assert records[0]["transport_failure"] is True
    assert records[0]["tier"] == 1
    assert records[0]["family"] == "plate"
    assert report["transport_failures"] == 1
    assert report["gate_passed"] is False


def test_report_writer_emits_summary_json_and_measured_tables(tmp_path):
    summary_path = tmp_path / "summary.json"
    doc_path = tmp_path / "teacher-pilot.md"

    summary = write_pilot_report(
        gate_records(),
        summary_path=summary_path,
        doc_path=doc_path,
    )

    written = json.loads(summary_path.read_text(encoding="utf-8"))
    assert written == json.loads(json.dumps(summary))
    assert written["gate_passed"] is True
    document = doc_path.read_text(encoding="utf-8")
    assert "| Metric | Value |" in document
    assert "GO/NO-GO" in document
    assert "First-attempt spec pass rate" in document
    assert "Final spec pass rate" in document


def test_gate_table_uses_the_configured_thresholds(tmp_path):
    summary_path = tmp_path / "summary.json"
    doc_path = tmp_path / "teacher-pilot.md"

    write_pilot_report(gate_records(), summary_path=summary_path, doc_path=doc_path)

    document = doc_path.read_text(encoding="utf-8")
    assert f"{PILOT_GATE_TIER1_SPEC_PASS * 100:.1f}%" in document
    assert f"{PILOT_GATE_EXEC_RATE * 100:.1f}%" in document
