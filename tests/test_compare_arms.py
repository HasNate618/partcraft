"""Tests for the arm ladder's guard on what an arm is allowed to be scored against."""

from __future__ import annotations

import json
from pathlib import Path

from partcraft.evaluation import Case
from scripts.compare_arms import covers_whole_bank


def _answered(runs: Path, case_id: str) -> None:
    case_dir = runs / case_id
    case_dir.mkdir(parents=True, exist_ok=True)
    (case_dir / "curation.json").write_text(json.dumps({"complete": True}), encoding="utf-8")


def _case(case_id: str) -> Case:
    return Case(
        case_id=case_id,
        split="eval",
        tier=1,
        family="open_ended",
        assertable=False,
        spec=None,
        prompt="Make a 40 mm plate.",
    )


def test_an_arm_that_answered_a_different_bank_is_not_in_the_ladder(tmp_path):
    """Seventy-two dev answers are more than forty-eight eval cases.

    The guard used to compare counts, so a dev-selection run passed it and then crashed inside the
    scorer on the first eval case it had never seen. The guard has to ask whether *these* cases were
    answered, not whether enough of anything was.
    """
    dev_cases = [_case(f"dev-{index:02d}") for index in range(72)]
    _answered(tmp_path / "arm" / "runs", dev_cases[0].case_id)

    eval_cases = [_case(f"eval-{index:02d}") for index in range(48)]

    assert covers_whole_bank(tmp_path, "arm", eval_cases) is False


def test_an_arm_that_answered_the_whole_bank_is_in_the_ladder(tmp_path):
    cases = [_case(f"eval-{index:02d}") for index in range(3)]
    for case in cases:
        _answered(tmp_path / "arm" / "runs", case.case_id)

    assert covers_whole_bank(tmp_path, "arm", cases) is True
