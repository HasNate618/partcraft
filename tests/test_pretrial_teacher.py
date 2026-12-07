"""The pre-trial harness's decisions, tested without a network or a subprocess.

The loop is the part that is easy to get wrong and expensive to get wrong: a repair round that
makes a part worse and is then kept, or a kernel failure that silently earns no retry at all.
Neither needs a model to test — the attempt record carries everything the decisions read.
"""

from __future__ import annotations

import argparse

import cadquery as cq

from partcraft.measure import measure_solid
from scripts.pretrial_teacher import Attempt, Case, geometry_census, next_action


def _args(**overrides) -> argparse.Namespace:
    values = {"max_attempts": 4, "max_kernel_repairs": 1, "max_visual_repairs": 1}
    values.update(overrides)
    return argparse.Namespace(**values)


def _counts(**overrides) -> dict[str, int]:
    counts = {"recovery": 0, "format": 0, "kernel": 0, "visual": 0}
    counts.update(overrides)
    return counts


def _attempt(index: int, **fields) -> Attempt:
    attempt = Attempt(index=index, prompt_kind="generate", latency_s=1.0)
    for key, value in fields.items():
        setattr(attempt, key, value)
    return attempt


def _case(*attempts: Attempt) -> Case:
    return Case(case_id="c", prompt="make a hanger", attempts=list(attempts))


def test_a_kernel_failure_earns_a_repair_even_though_nothing_was_rendered():
    """The v1 harness only retried visual rejections, so 9 of 16 runs got one roll of the dice."""
    case = _case(
        _attempt(1, executable=False, execution_error={"code": "invalid_solid", "stage": "measure"})
    )
    assert next_action(case, _args(), _counts()) == "kernel_repair"


def test_an_unrepairable_error_earns_nothing():
    """`spec_mismatch` is an offline assertion about numbers, not feedback for regeneration.

    `timeout` is deliberately *not* this case: `partcraft.retry.RETRYABLE` treats it as
    repairable, because a program that ran too long is usually a program that can be made faster.
    """
    case = _case(
        _attempt(1, executable=False, execution_error={"code": "spec_mismatch", "stage": "spec"})
    )
    assert next_action(case, _args(), _counts()) is None


def test_kernel_repairs_are_bounded():
    case = _case(
        _attempt(
            1, executable=False, execution_error={"code": "invalid_solid", "stage": "measure"}
        ),
        _attempt(
            2, executable=False, execution_error={"code": "invalid_solid", "stage": "measure"}
        ),
    )
    assert next_action(case, _args(), _counts(kernel=1)) is None


def test_a_reply_without_a_program_gets_one_format_retry():
    case = _case(_attempt(1, contract_error="model output must be exactly one fenced python block"))
    assert next_action(case, _args(), _counts()) == "format_repair"
    assert next_action(case, _args(), _counts(format=1)) is None


def test_an_empty_reply_at_the_token_limit_is_recovered_not_retried_blindly():
    """deepseek spent a whole 32K budget on reasoning and returned nothing; that is one more ask."""
    case = _case(
        _attempt(1, finish_reason="length", content_chars=0, contract_error="empty content")
    )
    assert next_action(case, _args(), _counts()) == "truncated_recovery"
    assert next_action(case, _args(), _counts(recovery=1, format=1)) is None


def test_only_a_rejection_of_a_part_that_runs_earns_a_visual_repair():
    runs_but_wrong = _case(_attempt(1, executable=True, judge={"pass": False, "overall_score": 2}))
    assert next_action(runs_but_wrong, _args(), _counts()) == "visual_repair"

    already_passing = _case(_attempt(1, executable=True, judge={"pass": True, "overall_score": 4}))
    assert next_action(already_passing, _args(), _counts()) is None


def test_the_attempt_limit_is_a_ceiling_not_a_target():
    case = _case(
        _attempt(1, executable=True, judge={"pass": False, "overall_score": 2}),
        _attempt(2, executable=True, judge={"pass": False, "overall_score": 2}),
    )
    assert next_action(case, _args(max_attempts=2), _counts()) is None


def test_a_repair_that_scores_worse_does_not_replace_the_earlier_attempt():
    """savant's hanger went 3/5 -> 1/5; keeping the last attempt would have shipped that."""
    first = _attempt(1, executable=True, judge={"pass": False, "overall_score": 3})
    second = _attempt(2, executable=True, judge={"pass": False, "overall_score": 1})
    case = _case(first, second)
    assert case.best is first
    assert case.regressed is True
    assert case.accepted is False


def test_an_accepted_repair_wins_on_score_not_on_recency():
    first = _attempt(1, executable=True, judge={"pass": False, "overall_score": 2})
    second = _attempt(2, executable=True, judge={"pass": True, "overall_score": 4})
    case = _case(first, second)
    assert case.best is second
    assert case.accepted is True
    assert case.regressed is False


def test_a_program_that_does_not_run_never_beats_one_that_does():
    broken = _attempt(2, executable=False, judge={"pass": True, "overall_score": 5})
    runs = _attempt(1, executable=True, judge={"pass": False, "overall_score": 2})
    assert _case(runs, broken).best is runs


def test_the_census_reports_surfaces_a_line_drawing_cannot_show():
    """A knurled, threaded cap must not look featureless just because SVG draws outlines."""
    shape = (
        cq.Workplane("XY")
        .circle(20)
        .extrude(15)
        .faces(">Z")
        .workplane()
        .hole(30, depth=12)
    ).val()
    census = geometry_census(measure_solid(shape))
    assert "The kernel measured this solid:" in census
    assert "1 solid, valid=True, watertight=True" in census
    assert "faces:" in census and "cylinder" in census
    assert "cylindrical faces" in census and "concave" in census
    assert "1 recognised bore(s)" in census
