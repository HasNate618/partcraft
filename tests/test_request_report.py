"""One verdict per case, and the pilot numbers read off them."""

from __future__ import annotations

from dataclasses import replace

from partcraft.casebuilder import build_cases
from partcraft.curation import curate_case
from partcraft.evaluation import Case
from partcraft.request_report import (
    DECLINED,
    FAILED,
    IGNORED_IMPOSSIBLE,
    NOT_RUN,
    PASSED,
    AttemptView,
    format_summary,
    load_outcomes,
    outcome_for,
    summarize,
)
from partcraft.requests import RequestSpec, sample_requests
from partcraft.teacher import TeacherResponse


def record(
    *,
    ok: bool = True,
    error: str | None = None,
    execution_error: str | None = None,
    checks: tuple[str, ...] = (),
    print_ready: bool | None = None,
    refusal: dict | None = None,
) -> AttemptView:
    return AttemptView.from_dict(
        {
            "execution": {
                "ok": ok,
                "error": None if execution_error is None else {"code": execution_error},
            },
            "error": None if error is None else {"code": error},
            "prompt_checks": [{"status": status} for status in checks],
            "print_verdict": None if print_ready is None else {"print_ready": print_ready},
            "refusal": refusal,
        }
    )


def spec(*, impossible: str | None = None) -> RequestSpec:
    base = RequestSpec(
        object="cradle",
        action="holds",
        target="a 20 mm light bar",
        specificity="bare",
        mechanism="none",
        constraints=(),
        flavour=False,
        size_class="handheld",
    )
    if impossible is None:
        return base
    return replace(
        base,
        feasible=False,
        impossible_kind=impossible,
        specificity="partial",
        rough_size=90,
    )


def case(request: RequestSpec | None = None, *, tier: int = 1) -> Case:
    return Case(
        case_id="req-test-1",
        split="train",
        tier=tier,
        family="open_ended",
        assertable=False,
        spec=None,
        prompt="I need a cradle that holds a 20 mm light bar.",
        request=request,
    )


def test_a_case_with_no_attempts_has_not_run():
    outcome = outcome_for(case(), [], None)

    assert outcome.verdict == NOT_RUN
    assert outcome.attempts == 0


def test_execution_with_nothing_to_check_is_a_pass():
    outcome = outcome_for(case(), [record(print_ready=True)], {})

    assert outcome.verdict == PASSED
    assert outcome.geometry_ok
    assert outcome.print_ready is True


def test_a_failed_dimension_check_is_a_geometry_failure():
    outcome = outcome_for(case(), [record(checks=("fail",), print_ready=True)], {})

    assert outcome.verdict == FAILED
    assert outcome.reason == "prompt_check_failed"
    assert outcome.print_ready is True


def test_an_execution_error_keeps_its_code():
    outcome = outcome_for(case(), [record(ok=False, execution_error="invalid_solid")], {})

    assert outcome.verdict == FAILED
    assert outcome.reason == "invalid_solid"


def test_a_contract_error_keeps_its_code():
    attempt = record(
        ok=False, error="contract_violation", execution_error="contract_violation"
    )
    outcome = outcome_for(case(), [attempt], {})

    assert outcome.reason == "contract_violation"


def test_declining_an_impossible_request_is_the_pass():
    refusal = {"expected": True, "observed": True, "kind": "contradictory"}

    attempt = record(ok=False, refusal=refusal)
    outcome = outcome_for(case(spec(impossible="contradictory")), [attempt], {})

    assert outcome.verdict == DECLINED
    assert outcome.geometry_ok
    assert outcome.reason is None


def test_building_the_impossible_anyway_is_its_own_failure():
    refusal = {"expected": True, "observed": False, "kind": "contradictory"}

    outcome = outcome_for(
        case(spec(impossible="contradictory")),
        [record(checks=("pass",), print_ready=True, refusal=refusal)],
        {},
    )

    assert outcome.verdict == IGNORED_IMPOSSIBLE
    assert not outcome.geometry_ok
    assert "cannot be met" in (outcome.reason or "")


def test_the_summary_counts_per_tier_and_keeps_printability_separate():
    outcomes = (
        outcome_for(case(tier=1), [record(checks=("pass",), print_ready=True)], {}),
        outcome_for(case(tier=1), [record(checks=("fail",), print_ready=True)], {}),
        outcome_for(case(tier=3), [record(checks=("pass",), print_ready=False)], {}),
        outcome_for(case(tier=3), [], None),
    )
    summary = summarize(outcomes)

    assert summary["by_tier"][1]["ran"] == 2
    assert summary["by_tier"][1]["geometry_ok"] == 1
    assert summary["by_tier"][1]["geometry_rate"] == 0.5
    assert summary["by_tier"][3]["printable"] == 0
    assert summary["by_tier"][3]["printable_rate"] == 0.0
    assert summary["overall"]["ran"] == 3
    assert summary["overall"]["printable"] == 2


def test_the_summary_counts_refusals_apart_from_geometry():
    declined = {"expected": True, "observed": True, "kind": "exceeds_bed"}
    ignored = {"expected": True, "observed": False, "kind": "exceeds_bed"}
    summary = summarize(
        (
            outcome_for(
                case(spec(impossible="exceeds_bed")), [record(ok=False, refusal=declined)], {}
            ),
            outcome_for(
                case(spec(impossible="exceeds_bed")),
                [record(print_ready=False, refusal=ignored)],
                {},
            ),
        )
    )

    assert summary["refusals"] == {"expected": 2, "declined": 1, "ignored": 1}
    assert {failure["verdict"] for failure in summary["failures"]} == {IGNORED_IMPOSSIBLE}


def test_the_table_prints_every_tier_it_ran():
    summary = summarize(
        (
            outcome_for(case(tier=1), [record()], {}),
            outcome_for(case(tier=2), [record()], {}),
        )
    )

    table = format_summary(summary)

    assert "tier" in table
    assert "   1" in table and "   2" in table
    assert "refusals: 0 expected" in table


class FakeTeacher:
    def __init__(self, response: str) -> None:
        self.response = response
        self.calls = 0

    def complete(self, prompt, feedback, program=None):
        self.calls += 1
        return TeacherResponse(
            content=self.response,
            usage={"prompt_tokens": 10, "completion_tokens": 20},
            latency_s=0.01,
            finish_reason="stop",
            seed_sent=True,
        )


PROGRAM = """```python
import cadquery as cq

result = cq.Workplane("XY").box(40, 25, 4)
```
"""


def test_a_curated_run_reports_itself(tmp_path):
    """The report reads the same directory the loop wrote, and needs nothing new from it."""
    from partcraft.casebuilder import write_cases

    specs = [
        spec
        for spec in sample_requests(400, seed=701)
        if not spec.revision and spec.specificity == "bare" and spec.mechanism == "none"
    ][:1]
    cases = build_cases(specs, print_intent=False)
    case_path = tmp_path / "cases.jsonl"
    write_cases(case_path, cases)
    for built in cases:
        curate_case(built, FakeTeacher(PROGRAM), results_dir=tmp_path / "out", max_attempts=1)

    outcomes = load_outcomes(cases, tmp_path / "out")
    summary = summarize(outcomes)

    assert len(outcomes) == 1
    assert summary["overall"]["ran"] == 1
    assert outcomes[0].attempts == 1


def test_the_summary_says_how_many_prompts_could_be_checked_at_all():
    """A geometry rate over prompts that state no size is a rate over nothing."""
    checked = outcome_for(case(), [record(checks=("pass",), print_ready=True)], {})
    unchecked = outcome_for(case(), [record(print_ready=True)], {})
    summary = summarize((checked, unchecked))

    assert summary["overall"]["ran"] == 2
    assert summary["overall"]["checked"] == 1
    assert summary["overall"]["checked_geometry_ok"] == 1
    assert "checked" in format_summary(summary)
