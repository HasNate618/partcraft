"""Stage-2 assembly: anchors stop at the first PASS, winners pass a strict filter."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from build_stage2_rft import build_stage2, crisp_anchor, winner_rejection  # noqa: E402


def program(lines=30):
    return "\n".join(f"x_{i} = {i}" for i in range(lines)) + "\nresult = x_0"


def build_call(program_text, call_id="c1"):
    return {
        "id": call_id,
        "type": "function",
        "function": {"name": "build", "arguments": json.dumps({"program": program_text})},
    }


def corpus_row(case_id="v2-0001", prompt="make a hook", *, reasoning="plan it. " * 10):
    return {
        "case_id": case_id,
        "prompt": prompt,
        "train_on": [2, 4, 6],
        "messages": [
            {"role": "system", "content": "sys"},
            {"role": "user", "content": prompt},
            {
                "role": "assistant",
                "content": "",
                "reasoning_content": reasoning,
                "tool_calls": [build_call(program())],
            },
            {"role": "tool", "content": "build #1\nPASS: printable, all gate checks clear"},
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [build_call(program(5), "c2")],
            },
            {"role": "tool", "content": "build #2\nPASS: printable, all gate checks clear"},
            {"role": "assistant", "content": "The part builds clean."},
        ],
    }


def test_the_anchor_stops_at_the_first_pass_and_keeps_the_summary():
    """Post-PASS rebuilds are the habit being removed; the row must end at the first pass."""
    anchor, reason = crisp_anchor(corpus_row())
    assert reason == "kept" and anchor is not None
    roles = [m["role"] for m in anchor["messages"]]
    assert roles == ["system", "user", "assistant", "tool", "assistant"]
    assert anchor["train_on"] == [2, 4]
    # The post-PASS rebuild (call c2) is gone entirely; the passing build remains.
    assert "x_29" in json.dumps(anchor["messages"][2])
    assert "c2" not in json.dumps(anchor["messages"])


def test_an_anchor_with_output_space_artifacts_is_refused():
    row = corpus_row()
    row["messages"][2]["reasoning_content"] = "then I ran out of output space \n" * 3
    anchor, reason = crisp_anchor(row)
    assert anchor is None and "output-space" in reason


def test_an_anchor_with_a_long_ramble_to_first_pass_is_refused():
    row = corpus_row(reasoning="thinking " * 3000)
    anchor, reason = crisp_anchor(row)
    assert anchor is None and "reasoning" in reason


def test_an_anchor_whose_passing_program_is_a_stub_is_refused():
    row = corpus_row()
    row["messages"][2]["tool_calls"] = [build_call(program(4))]
    anchor, reason = crisp_anchor(row)
    assert anchor is None and "25 lines" in reason


def winner_record(**overrides):
    record = {
        "source_case_id": "v2-0001",
        "sample": 0,
        "prompt": "make a tray for the bench",
        "passed": True,
        "calls": 1,
        "program": program(20),
        "measurement": {
            "solid_count": 1,
            "valid": True,
            "watertight": True,
            "volume_mm3": 500.0,
            "fill_ratio": 0.4,
        },
        "dfam": {"dfam_pass": True},
        "print_verdict": {"print_ready": True},
        "messages": [
            {"role": "system", "content": "sys"},
            {"role": "user", "content": "make a tray for the bench"},
            {
                "role": "assistant",
                "content": "",
                "reasoning_content": "short plan",
                "tool_calls": [build_call(program(20))],
            },
            {"role": "tool", "content": "build #1\nPASS: printable"},
            {"role": "assistant", "content": "Done."},
        ],
        "train_on": [2, 4],
    }
    record.update(overrides)
    return record


def test_a_clean_winner_is_accepted():
    assert winner_rejection(winner_record()) is None


def test_winner_filters_reject_stubs_bricks_and_multi_solids():
    assert "debug probe" in winner_rejection(
        winner_record(program=program(20) + "\nprint(result)")
    )
    brick = winner_record()
    brick["measurement"] = {**brick["measurement"], "fill_ratio": 0.95}
    assert "solid brick" in winner_rejection(brick)
    multi = winner_record()
    multi["measurement"] = {**multi["measurement"], "solid_count": 2}
    assert "one solid" in winner_rejection(multi)
    short = winner_record(program=program(5))
    assert "15 code lines" in winner_rejection(short)


def test_at_most_one_winner_per_prompt_and_the_short_repair_wins():
    clean = winner_record(sample=0, calls=1)
    clean["messages"] = copy.deepcopy(clean["messages"])
    clean["messages"][2]["reasoning_content"] = "a considerably longer plan than the repair"
    repair = winner_record(sample=1, calls=2)
    repair["messages"] = copy.deepcopy(repair["messages"])
    repair["messages"][2]["reasoning_content"] = "short"
    rows, stats = build_stage2(
        [corpus_row()], [clean, repair], anchors_wanted=0, seed=1, eval_texts=[]
    )
    # The corpus row prompts the same text as the winners, so it dedupes away.
    assert stats["winners"] == 1
    assert rows[0]["case_id"] == "v2-0001-rft1"


def test_eval_leakage_is_refused_loudly():
    import pytest

    with pytest.raises(ValueError, match="eval leakage"):
        build_stage2(
            [corpus_row(prompt="held out prompt")],
            [],
            anchors_wanted=1,
            seed=1,
            eval_texts=["Held  Out   Prompt"],
        )
