"""Tests for turning a repair into a preference pair."""

from __future__ import annotations

import json
from pathlib import Path

from partcraft.pairs import collect, pairs_for, tally, write_pairs

GOOD = "import cadquery as cq\nresult = cq.Workplane('XY').box(40, 40, 40)\n"
BAD = "import cadquery as cq\nresult = box(40, 40, 40)\n"
THIN = "import cadquery as cq\nresult = cq.Workplane('XY').box(40, 40, 0.4)\n"


def attempt(
    number: int,
    program: str | None,
    *,
    ok: bool = True,
    error: dict | None = None,
    print_ready: bool | None = True,
    spec_failed: bool = False,
    archetype_failed: bool = False,
    feedback: dict | None = None,
    turn: int = 1,
) -> dict:
    return {
        "attempt": number,
        "turn": turn,
        "program": program,
        "error": error,
        "execution": {"ok": ok, "error": error},
        "spec_check": {"status": "fail" if spec_failed else "pass"} if spec_failed else None,
        "print_verdict": {"print_ready": print_ready} if print_ready is not None else None,
        "prompt_checks": [],
        "archetype_checks": [{"status": "fail" if archetype_failed else "pass"}],
        "feedback": feedback,
    }


def test_a_fix_after_a_named_defect_becomes_a_pair():
    attempts = [
        attempt(1, BAD, ok=False, error={"code": "NameError"}),
        attempt(2, GOOD, feedback={"kind": "execution_error"}),
    ]

    pairs = pairs_for("req-1", attempts)

    assert len(pairs) == 1
    assert pairs[0].rejected == BAD
    assert pairs[0].chosen == GOOD
    assert pairs[0].kinds == ("execution", "execution_error")


def test_an_unprintable_answer_paired_with_its_printable_fix_is_a_pair():
    """The case that motivated this: the answer was right and still unusable."""
    attempts = [
        attempt(1, THIN, print_ready=False),
        attempt(2, GOOD, feedback={"kind": "print_warning"}),
    ]

    pairs = pairs_for("req-2", attempts)

    assert len(pairs) == 1
    assert "print" in pairs[0].kinds


def test_a_fix_of_a_dimension_mismatch_is_judged_by_the_dimension_check():
    attempts = [
        attempt(1, BAD, spec_failed=True),
        attempt(2, GOOD, feedback={"kind": "spec_mismatch"}),
    ]

    assert pairs_for("req-3", attempts)[0].kinds[:1] == ("dimension",)


def test_an_answer_that_failed_and_stayed_failed_is_not_a_pair():
    attempts = [
        attempt(1, BAD, ok=False, error={"code": "NameError"}),
        attempt(2, BAD, ok=False, error={"code": "NameError"}),
    ]

    assert pairs_for("req-4", attempts) == []


def test_an_answer_that_passed_first_time_is_not_a_pair():
    assert pairs_for("req-5", [attempt(1, GOOD)]) == []


def test_pairs_do_not_cross_a_turn_boundary():
    """Turn two answers 'make it taller', so pairing it against turn one would claim a causal link
    the transcript does not show."""
    attempts = [
        attempt(1, BAD, ok=False, error={"code": "NameError"}),
        attempt(2, GOOD, turn=2, feedback={"kind": "execution_error"}),
    ]

    assert pairs_for("req-6", attempts) == []


def test_a_refusal_has_no_program_so_it_cannot_be_a_pair():
    attempts = [
        attempt(1, None, ok=False, error={"code": "contract_violation"}),
        attempt(2, GOOD),
    ]

    assert pairs_for("req-7", attempts) == []


def test_a_whole_run_is_walked_and_written(tmp_path):
    for case_id, attempts in (
        ("req-a", [attempt(1, BAD, ok=False, error={"code": "x"}),
                   attempt(2, GOOD, feedback={"kind": "execution_error"})]),
        ("req-b", [attempt(1, THIN, print_ready=False),
                   attempt(2, GOOD, feedback={"kind": "print_warning"})]),
        ("req-c", [attempt(1, GOOD)]),
    ):
        directory = tmp_path / "runs" / case_id
        directory.mkdir(parents=True)
        (directory / "attempts.jsonl").write_text(
            "".join(json.dumps(item) + "\n" for item in attempts), encoding="utf-8"
        )

    pairs = collect(tmp_path)
    out = tmp_path / "pairs.jsonl"
    write_pairs(out, pairs)

    assert {pair.case_id for pair in pairs} == {"req-a", "req-b"}
    written = [json.loads(line) for line in out.read_text().splitlines()]
    assert len(written) == 2
    assert tally(pairs) == {"execution": 1, "execution_error": 1, "print": 1, "print_warning": 1}


def test_a_missing_run_directory_is_empty_not_an_error(tmp_path):
    assert collect(Path(tmp_path) / "nope") == []
