"""Tests for the live view of a run in progress."""

from __future__ import annotations

import json
from pathlib import Path

from partcraft.evaluation import Case
from partcraft.monitor import (
    DRIFT_MARGIN,
    DRIFT_WINDOW,
    RUNS,
    Snapshot,
    drift_warning,
    format_snapshot,
    snapshot,
)


def case(name: str, *, tier: int = 1) -> Case:
    return Case(
        case_id=name,
        split="train",
        tier=tier,
        family="open_ended",
        assertable=False,
        spec=None,
        prompt=f"I need a cradle that holds a 20 mm light bar. {name}",
        request=None,
    )


def attempt(
    *,
    ok: bool = True,
    execution_error: str | None = None,
    finish_reason: str = "stop",
    tokens: int = 100,
    at: str = "2026-01-01T00:00:00+00:00",
    refusal: dict | None = None,
) -> dict:
    return {
        "execution": {
            "ok": ok,
            "error": None if execution_error is None else {"code": execution_error},
        },
        "error": None,
        "prompt_checks": [],
        "print_verdict": {"print_ready": True},
        "refusal": refusal,
        "finish_reason": finish_reason,
        "usage": {"completion_tokens": tokens},
        "created_at": at,
    }


def write_case(root: Path, name: str, attempts: list[dict], *, complete: bool = True) -> None:
    directory = root / RUNS / name
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "attempts.jsonl").write_text(
        "".join(json.dumps(item) + "\n" for item in attempts), encoding="utf-8"
    )
    (directory / "curation.json").write_text(
        json.dumps({"status": "success", "complete": complete}), encoding="utf-8"
    )


def test_an_empty_run_reports_nothing_rather_than_zero(tmp_path):
    state = snapshot((case("a"), case("b")), tmp_path)

    assert state.done == 0
    assert state.geometry_rate is None
    assert state.cases_per_hour() is None
    assert "0/2" in format_snapshot(state)


def test_the_snapshot_reads_verdicts_from_the_same_place_the_report_does(tmp_path):
    write_case(tmp_path, "a", [attempt()])
    write_case(tmp_path, "b", [attempt(ok=False, execution_error="invalid_solid")])

    state = snapshot((case("a"), case("b")), tmp_path)

    assert state.done == 2
    assert state.judged == 1
    assert state.geometry_rate == 0.5


def test_truncation_is_counted_from_the_attempt_not_the_verdict(tmp_path):
    write_case(
        tmp_path,
        "a",
        [attempt(finish_reason="length"), attempt(finish_reason="stop"), attempt()],
    )

    state = snapshot((case("a"),), tmp_path)

    assert state.truncation_rate == 1 / 3
    assert state.done == 1


def test_execution_errors_are_a_rate_over_attempts(tmp_path):
    write_case(
        tmp_path,
        "a",
        [attempt(ok=False, execution_error="NameError"), attempt(), attempt(), attempt()],
    )

    state = snapshot((case("a"),), tmp_path)

    assert state.execution_error_rate == 0.25


def test_declines_are_counted_against_the_ones_expected(tmp_path):
    declined = {"expected": True, "observed": True, "kind": "contradictory"}
    write_case(tmp_path, "a", [attempt(ok=False, refusal=declined)])
    write_case(tmp_path, "b", [attempt(ok=False, refusal={"expected": True, "observed": False})])

    state = snapshot((case("a"), case("b")), tmp_path)

    assert (state.decline_expected, state.decline_observed) == (2, 1)
    assert "declines 1/2" in format_snapshot(state)


def test_throughput_and_remaining_hours_come_from_the_attempt_timestamps(tmp_path):
    write_case(
        tmp_path,
        "a",
        [attempt(at="2026-01-01T00:00:00+00:00"), attempt(at="2026-01-01T00:10:00+00:00")],
    )
    write_case(tmp_path, "b", [attempt(at="2026-01-01T00:20:00+00:00")])

    state = snapshot((case("a"), case("b"), case("c")), tmp_path)

    assert state.wall_seconds == 1200.0
    assert state.cases_per_hour() == 6.0
    assert state.hours_remaining() == 1 / 6


def test_a_run_that_has_turned_is_reported_as_turned(tmp_path):
    cases = []
    for index in range(DRIFT_WINDOW * 2):
        name = f"case-{index:03d}"
        cases.append(case(name))
        failing = index >= DRIFT_WINDOW
        write_case(
            tmp_path,
            name,
            [attempt(ok=not failing, execution_error="invalid_solid" if failing else None)],
        )

    state = snapshot(tuple(cases), tmp_path)

    assert state.opening_geometry_rate == 1.0
    assert state.recent_geometry_rate == 0.0
    assert "geometry fell from 100%" in format_snapshot(state)


def test_a_run_too_small_to_judge_is_not_called_adrift(tmp_path):
    cases = []
    for index in range(DRIFT_WINDOW):
        name = f"case-{index:03d}"
        cases.append(case(name))
        write_case(
            tmp_path,
            name,
            [attempt(ok=index < 3, execution_error="x" if index >= 3 else None)],
        )

    state = snapshot(tuple(cases), tmp_path)

    assert state.opening_geometry_rate is None
    assert "DRIFT" not in format_snapshot(state)


def test_a_small_dip_is_noise_and_says_so_only_in_the_numbers(tmp_path):
    state = Snapshot(
        total=100,
        done=50,
        attempts=50,
        judged=48,
        geometry_rate=0.96,
        printable_rate=0.4,
        truncation_rate=0.02,
        execution_error_rate=0.04,
        decline_expected=2,
        decline_observed=2,
        output_tokens=1000,
        wall_seconds=600.0,
        opening_geometry_rate=1.0,
        recent_geometry_rate=1.0 - DRIFT_MARGIN / 2,
    )

    assert drift_warning(state) is None


def test_the_projection_is_a_dollar_figure_when_the_rate_is_known(tmp_path):
    write_case(
        tmp_path,
        "a",
        [attempt(at="2026-01-01T00:00:00+00:00"), attempt(at="2026-01-01T01:00:00+00:00")],
    )

    state = snapshot((case("a"), case("b")), tmp_path)
    text = format_snapshot(state, hourly_cost=16.0)

    assert "cases/h" in text
    assert "$16.00" in text
    assert "projected" in text


def test_an_opening_baseline_of_zero_never_divides(tmp_path):
    state = Snapshot(
        total=10,
        done=10,
        attempts=10,
        judged=0,
        geometry_rate=0.0,
        printable_rate=None,
        truncation_rate=None,
        execution_error_rate=None,
        decline_expected=0,
        decline_observed=0,
        output_tokens=0,
        wall_seconds=60.0,
        opening_geometry_rate=0.0,
        recent_geometry_rate=0.0,
    )

    assert drift_warning(state) is None
    assert format_snapshot(state)
