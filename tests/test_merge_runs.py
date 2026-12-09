"""The merge decides which copy of a prompt the student learns from, so it is tested directly."""
from __future__ import annotations

import json
from pathlib import Path

from scripts.merge_runs import TRAINING_WINDOW_TOKENS, merge


def _write_run(root: Path, run: str, case_id: str, *, passes: bool, turns: int, tokens: int,
               teacher: str = "m") -> None:
    case_dir = root / run / case_id
    case_dir.mkdir(parents=True)
    (case_dir / "conversation.json").write_text(json.dumps({
        "case_id": case_id,
        "prompt": f"prompt {case_id}",
        "messages": [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]
        + [{"role": "assistant", "content": "a"}] * 3,
        "train_on": list(range(turns)),
        "conversation_tokens_estimate": tokens,
        "gate_summary": [{"index": 1, "passes": passes, "checks": {"one_solid": passes}}],
    }))
    (case_dir / "case.json").write_text(json.dumps({"teacher_model": teacher}))


def test_failed_and_untrainable_cases_do_not_become_rows(tmp_path):
    _write_run(tmp_path, "run-a", "v2-0001", passes=True, turns=1, tokens=100)
    _write_run(tmp_path, "run-a", "v2-0002", passes=False, turns=1, tokens=100)
    _write_run(tmp_path, "run-a", "v2-0003", passes=True, turns=0, tokens=100)

    rows, long_rows, stats = merge(tmp_path)

    assert [r["case_id"] for r in rows] == ["v2-0001"]
    assert stats["cases"] == 1 and long_rows == []


def test_the_richest_trace_wins_and_the_run_is_recorded(tmp_path):
    _write_run(tmp_path, "thin", "v2-0001", passes=True, turns=1, tokens=500, teacher="weak")
    _write_run(tmp_path, "rich", "v2-0001", passes=True, turns=3, tokens=9_000, teacher="strong")

    rows, _, stats = merge(tmp_path)

    assert len(rows) == 1
    assert rows[0]["train_on"] == [0, 1, 2], "the copy with more trainable turns must win"
    assert rows[0]["source_run"] == "rich"
    assert rows[0]["teacher_model"] == "strong"
    assert stats["deduped"] == 1


def test_equal_traces_prefer_the_shorter_context(tmp_path):
    _write_run(tmp_path, "long", "v2-0001", passes=True, turns=2, tokens=40_000)
    _write_run(tmp_path, "short", "v2-0001", passes=True, turns=2, tokens=12_000)

    rows, _, _ = merge(tmp_path)

    assert rows[0]["source_run"] == "short"
    assert rows[0]["conversation_tokens_estimate"] == 12_000


def test_a_row_beyond_the_training_window_is_kept_separately_not_dropped(tmp_path):
    over = TRAINING_WINDOW_TOKENS + 1
    _write_run(tmp_path, "run-a", "v2-0001", passes=True, turns=1, tokens=over)
    _write_run(tmp_path, "run-a", "v2-0002", passes=True, turns=1, tokens=1_000)

    rows, long_rows, stats = merge(tmp_path)

    assert [r["case_id"] for r in rows] == ["v2-0002"]
    assert [r["case_id"] for r in long_rows] == ["v2-0001"]
    assert stats["over_window"] == 1
