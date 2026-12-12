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
