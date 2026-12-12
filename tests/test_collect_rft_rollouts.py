"""Rollout collection: stop on first pass, summary closes the trace, thinking persists."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from collect_rft_rollouts import collect_one, select_prompts  # noqa: E402


class FakeClient:
    """A model with scripted replies, each carrying reasoning the eval runner would drop."""

    def __init__(self, replies):
        self.replies = list(replies)

    def chat(self, messages, *, tools=None):
        return self.replies.pop(0)


def reply(*, content="", tool_calls=None, reasoning=""):
    return SimpleNamespace(
        content=content,
        tool_calls=tool_calls,
        reasoning_content=reasoning,
        usage={"total_tokens": 10},
    )


def build_call(program="result = 1", call_id="c1"):
    return {
        "id": call_id,
        "type": "function",
        "function": {"name": "build", "arguments": json.dumps({"program": program})},
    }


def passing_execute(program):
    return SimpleNamespace(
        ok=True,
        error=None,
        measurement={"bbox_mm": {"x": 1, "y": 1, "z": 1}, "solid_count": 1},
        dfam={"dfam_pass": True, "fits_bed": True, "min_wall_mm": 1.2},
        stl_path=None,
    )


def test_a_passing_rollout_stops_closes_with_a_summary_and_keeps_its_thinking():
    # Two replies only: the build, then the closing summary the collector asks for.
    # A third build reply would prove stop_on_pass failed by being consumed next.
    client = FakeClient(
        [
            reply(tool_calls=[build_call()], reasoning="first plan"),
            reply(content="Done, it is a clip.", reasoning="wrapping up"),
        ]
    )
    record = collect_one(
        client,
        "make a clip",
        source_case_id="v2-0001",
        sample=0,
        execute=passing_execute,
    )
    assert record["passed"] is True
    assert record["calls"] == 1  # stopped_on_pass: the second build was never asked for
    assert record["program"] == "result = 1"
    assert record["train_on"] == [2, 4]
    assert record["messages"][2]["reasoning_content"] == "first plan"
    assert record["messages"][4]["content"] == "Done, it is a clip."
    assert record["messages"][4]["reasoning_content"] == "wrapping up"
    assert record["measurement"]["solid_count"] == 1


def test_a_rollout_that_never_passes_carries_no_train_on():
    client = FakeClient([reply(tool_calls=[build_call()]), reply(content="giving up")])
    record = collect_one(
        client,
        "make a clip",
        source_case_id="v2-0001",
        sample=0,
        execute=lambda program: SimpleNamespace(
            ok=False,
            error={"code": "kernel_exception", "message": "boom"},
            measurement=None,
            dfam=None,
            stl_path=None,
        ),
    )
    assert record["passed"] is False
    assert record["train_on"] == []


def test_prompt_selection_is_disjoint_from_eval_and_deduped():
    rows = [
        {"case_id": "v2-0001", "prompt": "make a hook 10 mm wide"},
        {"case_id": "v2-0002", "prompt": "MAKE A HOOK 10 MM WIDE"},
        {"case_id": "v2-0003", "prompt": "a secret eval prompt"},
        {"case_id": "v2-0004", "prompt": "make a tray"},
    ]
    picked = select_prompts(
        rows, ["a secret eval prompt"], count=10, seed=1
    )
    prompts = {row["prompt"] for row in picked}
    assert prompts == {"make a hook 10 mm wide", "make a tray"}


def test_prompts_interleave_styles_instead_of_running_in_blocks():
    """A style-major sweep would spend the first half on casual prompts only."""
    rows = [
        {"case_id": f"c{i}", "prompt": f"make a casual thing {i}"} for i in range(20)
    ] + [{"case_id": f"d{i}", "prompt": f"make it {10 + i} mm wide"} for i in range(20)]
    picked = select_prompts(rows, [], count=20, seed=5)
    first_half = {"dimensioned" if "mm" in r["prompt"] else "casual" for r in picked[:10]}
    assert first_half == {"casual", "dimensioned"}


def test_tasks_are_sample_major_so_each_pass_covers_every_prompt():
    from collect_rft_rollouts import ordered_tasks

    prompts = [{"case_id": f"p{i}"} for i in range(5)]
    tasks = ordered_tasks(prompts, 4)
    assert len(tasks) == 20
    # The first 5 submissions are five different prompts, all at sample 0.
    assert [row["case_id"] for row, _ in tasks[:5]] == [f"p{i}" for i in range(5)]
    assert {sample for _, sample in tasks[:5]} == {0}
    # And the sweep is complete: every (prompt, sample) pair exactly once.
    assert len({(row["case_id"], sample) for row, sample in tasks}) == 20


def test_the_frozen_prompt_list_only_grows_by_appending(tmp_path):
    """Widening the sweep must not disturb prompts already rolling: freeze, then append."""
    from collect_rft_rollouts import resolve_prompts

    rows = [
        {"case_id": f"c{i}", "prompt": f"casual prompt {i}"} for i in range(30)
    ] + [{"case_id": f"d{i}", "prompt": f"make it {i + 2} mm tall"} for i in range(30)]
    path = tmp_path / "prompts.jsonl"

    first = resolve_prompts(rows, [], count=12, seed=3, prompts_path=path)
    assert len(first) == 12
    widened = resolve_prompts(rows, [], count=20, seed=3, prompts_path=path)
    assert len(widened) == 20
    # The original twelve lead, untouched and in order.
    assert widened[:12] == first
    assert [r["case_id"] for r in widened[12:]] == [r["case_id"] for r in widened if r not in first]
    # Shrinking the count reads the frozen prefix back.
    assert resolve_prompts(rows, [], count=12, seed=3, prompts_path=path) == first
