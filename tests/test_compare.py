"""Tests for the paired statistics a base-versus-tuned claim rests on."""

from __future__ import annotations

import json
from pathlib import Path

from partcraft.compare import (
    CaseVerdict,
    compare,
    mcnemar_p,
    rate,
    repair_effect,
)


def verdict(case_id: str, *, exec_ok: bool, spec_pass: bool = False, tier: int = 1) -> CaseVerdict:
    return CaseVerdict(
        case_id=case_id,
        tier=tier,
        exec_ok=exec_ok,
        spec_pass=spec_pass,
        print_ready=False,
    )


def test_an_unavailable_metric_is_an_absence_not_a_failure():
    """A case with no assertion and no prompt check cannot pass spec; it counts neither way."""
    verdicts = {
        "asserted": verdict("asserted", exec_ok=True, spec_pass=True),
        "open-ended": CaseVerdict(case_id="open-ended", tier=2, exec_ok=True),
    }

    assert rate(verdicts, "geometry_pass") == 1.0


def test_the_sampled_cases_are_judged_by_their_own_prompt_checks():
    verdicts = {
        "with-checks": CaseVerdict(
            case_id="with-checks", tier=2, exec_ok=True, checks_pass=True
        ),
        "failed-checks": CaseVerdict(
            case_id="failed-checks", tier=2, exec_ok=True, checks_pass=False
        ),
    }

    assert rate(verdicts, "geometry_pass") == 0.5


def test_mcnemar_counts_only_the_cases_where_arms_disagreed():
    """Agreement is not evidence. Six wins and six losses among discordant pairs is p=1."""
    assert mcnemar_p(6, 6) == 1.0
    assert mcnemar_p(0, 0) == 1.0


def test_mcnemar_is_small_when_one_arm_almost_always_wins():
    assert mcnemar_p(20, 2) < 0.001
    assert mcnemar_p(10, 10) > 0.5


def test_compare_pairs_by_case_not_by_rate():
    baseline = {f"c{i}": verdict(f"c{i}", exec_ok=i < 5) for i in range(10)}
    candidate = {f"c{i}": verdict(f"c{i}", exec_ok=i < 8) for i in range(10)}

    comparison = compare(baseline, candidate, a_name="base", b_name="tuned")
    exec_metric = comparison.per_metric["exec_ok"]

    assert exec_metric["baseline_rate"] == 0.5
    assert exec_metric["candidate_rate"] == 0.8
    assert exec_metric["wins"] == 3
    assert exec_metric["losses"] == 0
    assert exec_metric["n"] == 10
    assert exec_metric["mcnemar_p"] < 0.5
    low, high = exec_metric["delta_ci95"]
    assert low <= exec_metric["delta"] <= high


def test_a_candidate_that_never_wins_reports_no_gain():
    baseline = {f"c{i}": verdict(f"c{i}", exec_ok=i < 8) for i in range(10)}
    candidate = {f"c{i}": verdict(f"c{i}", exec_ok=i < 5) for i in range(10)}

    comparison = compare(baseline, candidate, a_name="base", b_name="tuned")

    assert comparison.per_metric["exec_ok"]["wins"] == 0
    assert comparison.per_metric["exec_ok"]["losses"] == 3
    assert comparison.per_metric["exec_ok"]["delta"] < 0


def test_end_to_end_counts_a_program_that_never_ran_as_a_failure():
    """A tuned arm that runs more often must show a gain here; conditioning hides exactly that."""
    base = {
        "ran-and-passed": CaseVerdict(
            case_id="ran-and-passed", tier=1, exec_ok=True, checks_pass=True
        ),
        "never-ran": CaseVerdict(case_id="never-ran", tier=1, exec_ok=False),
    }
    tuned = {
        "ran-and-passed": CaseVerdict(
            case_id="ran-and-passed", tier=1, exec_ok=True, checks_pass=True
        ),
        "never-ran": CaseVerdict(case_id="never-ran", tier=1, exec_ok=True, checks_pass=True),
    }

    comparison = compare(base, tuned, a_name="base", b_name="tuned")
    end_to_end = comparison.per_metric["e2e_geometry_pass"]
    assert end_to_end["n"] == 2
    assert end_to_end["baseline_rate"] == 0.5
    assert end_to_end["candidate_rate"] == 1.0
    assert end_to_end["wins"] == 1
    # The conditional row drops the case that never ran, so it reports n=1 and a perfect rate --
    # a number that says nothing about the tuned model. That is why both rows are printed.
    assert comparison.per_metric["geometry_pass"]["n"] == 1
    assert comparison.per_metric["geometry_pass"]["baseline_rate"] == 1.0


def test_the_gallery_labels_a_case_by_the_judges_verdicts():
    """A gallery that formed its own opinion would be a second, silent judge."""
    from scripts.build_arm_gallery import outcome_of

    ran = CaseVerdict(case_id="c", tier=1, exec_ok=True)
    failed = CaseVerdict(case_id="c", tier=1, exec_ok=False)

    assert outcome_of(failed, ran) == "improved"
    assert outcome_of(ran, failed) == "regressed"
    assert outcome_of(ran, ran) == "both_pass"
    assert outcome_of(failed, failed) == "both_fail"


def test_the_gallery_renders_a_stored_program(tmp_path):
    """The stored program is a bare program, not a model reply; it still has to render."""
    from scripts.build_arm_gallery import _render

    program = Path("tests/fixtures/good/plate_two_holes.py").read_text()
    svg, note = _render(program, tmp_path / "plate.svg")
    assert note == ""
    assert "<svg" in svg
    assert len(svg) > 1000


def test_the_gallery_renders_a_failure_as_the_reason_it_failed(tmp_path):
    """A blank panel teaches nothing; the kernel's message is the content of a failure card."""
    from scripts.build_arm_gallery import _render

    result = _render("import cadquery as cq\nresult = cq.Workplane([0, 0, 0]).box(1, 1, 1)\n",
                     tmp_path / "x.svg")
    svg, note = result
    assert svg == ""
    assert "work plane" in note or note


def test_the_repair_effect_is_measured_inside_one_arm(tmp_path):
    """Of its own first-attempt failures, how many did a later attempt fix?

    Comparing a repair arm against a separately generated single-shot arm would mix the repair
    effect with batch-composition noise, which measured about as large as the effect itself.
    """
    class Case:
        def __init__(self, case_id):
            self.case_id = case_id

    def write(case_id, outcomes):
        run = tmp_path / "runs" / case_id
        run.mkdir(parents=True)
        lines = []
        for ok in outcomes:
            lines.append(json.dumps({"execution": {"ok": ok}}))
        (run / "attempts.jsonl").write_text("\n".join(lines) + "\n")

    write("fixed-on-second", [False, True])
    write("never-fixed", [False, False, False])
    write("first-time", [True])

    cases = [Case("fixed-on-second"), Case("never-fixed"), Case("first-time")]
    result = repair_effect(tmp_path, cases)
    assert result["first_attempt_successes"] == 1
    assert result["first_attempt_failures"] == 2
    assert result["repaired"] == 1
    assert result["repair_rate"] == 0.5


def _verdict(case_id, *, exec_ok=True, spec=None, checks=None, printable=None):
    from partcraft.compare import CaseVerdict

    return CaseVerdict(
        case_id=case_id,
        tier=1,
        exec_ok=exec_ok,
        spec_pass=spec,
        checks_pass=checks,
        print_ready=printable,
    )


def test_a_case_with_nothing_to_check_it_against_is_not_a_geometry_failure():
    """Twenty-three executing cases had no assertions and no checks; they were scored as wrong.

    ``bool(None)`` counted them as failures and capped the end-to-end rate at 79% for a bank whose
    perfect oracle could not do better. Absence of a check is not evidence of a wrong part.
    """
    from partcraft.compare import compare

    a = {"x": _verdict("x", spec=None, checks=None)}
    b = {"x": _verdict("x", spec=None, checks=None)}

    result = compare(a, b, a_name="a", b_name="b")

    assert "e2e_geometry_pass" not in result.per_metric


def test_a_program_that_never_ran_is_still_a_geometry_failure():
    from partcraft.compare import compare

    a = {"x": _verdict("x", exec_ok=False, spec=None, checks=None)}
    b = {"x": _verdict("x", exec_ok=False, spec=None, checks=None)}

    result = compare(a, b, a_name="a", b_name="b")

    assert result.per_metric["e2e_geometry_pass"]["n"] == 1
    assert result.per_metric["e2e_geometry_pass"]["candidate_rate"] == 0.0


def test_the_unscored_count_is_reported_rather_than_hidden():
    from partcraft.compare import compare

    a = {"x": _verdict("x", spec=True), "y": _verdict("y", spec=None, checks=None)}
    b = {"x": _verdict("x", spec=True), "y": _verdict("y", spec=None, checks=None)}

    values = compare(a, b, a_name="a", b_name="b").per_metric["e2e_geometry_pass"]

    assert values["n"] == 1
    assert values["unscored"] == 1


def test_a_correct_refusal_is_scored_as_the_right_answer():
    """An impossible request answered with prose is the model being right, not failing to run.

    The refusal lives on the attempts, so a scorer reading only ``exec`` counts the best possible
    answer to an impossible case as a contract violation.
    """
    from partcraft.compare import _refusal_met

    record = {
        "exec": False,
        "attempts": [{"refusal": {"expected": True, "observed": True, "kind": "exceeds_bed"}}],
    }

    assert _refusal_met(record) is True


def test_a_contract_violation_on_a_feasible_request_is_not_a_refusal():
    from partcraft.compare import _refusal_met

    record = {
        "exec": False,
        "attempts": [{"refusal": {"expected": False, "observed": True, "kind": None}}],
    }

    assert _refusal_met(record) is False
