"""The cleaner must remove dead weight and change nothing that is trained.

The failure this guards against is subtle and expensive: a cleaner that drops or reorders a message
and shifts a training target onto its neighbour produces a corpus that trains fine and teaches the
wrong thing. Every test here is about that boundary.
"""

from __future__ import annotations

import json

import pytest

from scripts.clean_corpus import clean_row

NUDGE = (
    "<tool_response>\nYou ran out of output space before calling a tool. "
    "Do not restart: call build now with the program you have already designed.\n</tool_response>"
)


def row(*, train_on, messages, case_id="v2-9999"):
    return {"case_id": case_id, "prompt": "a clip", "messages": messages, "train_on": train_on}


def aborted_then_retry(*, fresh=5000, after=""):
    """system, user, assistant(tool call), tool, aborted assistant, nudge, assistant(retry)."""
    messages = [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "make a clip"},
        {"role": "assistant", "content": "", "reasoning_content": "plan",
         "tool_calls": [{"id": "c1", "type": "function",
                         "function": {"name": "build", "arguments": "{}"}}]},
        {"role": "tool", "tool_call_id": "c1", "content": "ok=True"},
        {"role": "assistant", "content": "", "reasoning_content": "x" * 40_000},
        {"role": "user", "content": NUDGE},
        {"role": "assistant", "content": "```python\nA = 1\n```", "reasoning_content": "y" * fresh},
    ]
    messages.extend(after)
    return messages


def test_the_aborted_turn_and_its_nudge_are_dropped_when_the_retry_thinks():
    cleaned, stats = clean_row(row(train_on=[6], messages=aborted_then_retry()))

    assert stats["aborted_pairs"] == 1
    assert len(cleaned["messages"]) == 5
    assert [m["role"] for m in cleaned["messages"]] == [
        "system", "user", "assistant", "tool", "assistant"
    ]
    assert cleaned["messages"][-1]["content"] == "```python\nA = 1\n```"


def test_the_pair_is_kept_when_the_retry_has_almost_nothing_to_say():
    """Without it the transcript jumps from a tool result to code with no explanation."""
    cleaned, stats = clean_row(row(train_on=[6], messages=aborted_then_retry(fresh=10)))

    assert stats["aborted_pairs"] == 0
    assert len(cleaned["messages"]) == 7
    assert any(NUDGE in (m.get("content") or "") for m in cleaned["messages"])


def test_reasoning_is_stripped_from_untrained_turns_only():
    messages = [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "q"},
        {"role": "assistant", "content": "first", "reasoning_content": "CONTEXT_THINKING"},
        {"role": "user", "content": "q2"},
        {"role": "assistant", "content": "answer", "reasoning_content": "TRAINED_THINKING"},
    ]
    cleaned, stats = clean_row(row(train_on=[4], messages=messages))

    assert "reasoning_content" not in cleaned["messages"][2]
    assert cleaned["messages"][4]["reasoning_content"] == "TRAINED_THINKING"
    assert stats["stripped_reasoning"] == 1


def test_every_training_target_survives_byte_identical_at_its_new_index():
    messages = aborted_then_retry()
    original_target = dict(messages[6])

    cleaned, _ = clean_row(row(train_on=[6], messages=messages))

    new_index = cleaned["train_on"][0]
    assert cleaned["messages"][new_index] == original_target


def test_several_targets_keep_their_order_and_content():
    messages = [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "q1"},
        {"role": "assistant", "content": "A1", "reasoning_content": "r1"},
        {"role": "user", "content": "q2"},
        {"role": "assistant", "content": "", "reasoning_content": "r2"},
        {"role": "tool", "tool_call_id": "t", "content": "obs"},
        {"role": "user", "content": "q3"},
        {"role": "assistant", "content": "A3", "reasoning_content": "r3"},
    ]
    cleaned, _ = clean_row(row(train_on=[2, 7], messages=messages))

    contents = [cleaned["messages"][i]["content"] for i in cleaned["train_on"]]
    assert contents == ["A1", "A3"]


def test_messages_after_the_last_target_are_dropped():
    messages = [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "q"},
        {"role": "assistant", "content": "A", "reasoning_content": "r"},
        {"role": "user", "content": "thanks!"},
        {"role": "assistant", "content": "you are welcome", "reasoning_content": "r2"},
    ]
    cleaned, stats = clean_row(row(train_on=[2], messages=messages))

    assert stats["trailing"] == 2
    assert len(cleaned["messages"]) == 3
    assert cleaned["train_on"] == [2]


def test_a_row_with_no_target_is_refused():
    with pytest.raises(ValueError, match="no training target"):
        clean_row(row(train_on=[], messages=[{"role": "user", "content": "q"}]))


def test_a_target_past_the_end_is_refused():
    with pytest.raises(ValueError, match="does not exist"):
        clean_row(row(train_on=[9], messages=[{"role": "user", "content": "q"}]))


def test_cleaning_twice_changes_nothing():
    """Re-running the pipeline must not keep shaving the corpus."""
    once, _ = clean_row(row(train_on=[6], messages=aborted_then_retry()))
    twice, stats = clean_row(once)

    assert twice["messages"] == once["messages"]
    assert twice["train_on"] == once["train_on"]
    assert stats == {"trailing": 0, "aborted_pairs": 0, "kept_pairs": 0,
                     "stripped_reasoning": 0}


def test_the_document_itself_is_untouched_apart_from_messages_and_targets():
    original = row(train_on=[6], messages=aborted_then_retry())
    original["prompt"] = "the user's words"
    cleaned, _ = clean_row(original)

    assert cleaned["prompt"] == "the user's words"
    assert cleaned["case_id"] == original["case_id"]
    assert set(cleaned) == set(original)


def test_a_clean_row_is_left_exactly_as_it_was():
    messages = [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "q"},
        {"role": "assistant", "content": "A", "reasoning_content": "r"},
    ]
    cleaned, stats = clean_row(row(train_on=[2], messages=messages))

    assert cleaned["messages"] == messages
    assert stats == {"trailing": 0, "aborted_pairs": 0, "kept_pairs": 0,
                     "stripped_reasoning": 0}


def test_json_round_trip_is_stable():
    """The corpus is JSONL; cleaning must survive a write and a read."""
    cleaned, _ = clean_row(row(train_on=[6], messages=aborted_then_retry()))
    assert json.loads(json.dumps(cleaned)) == cleaned


def test_a_kept_dead_turn_keeps_the_thinking_that_explains_it():
    """The pair is kept precisely so the transcript does not jump from a dead end to code.

    Stripping that turn's reasoning afterwards undoes the reason it was kept: the model would see
    an empty assistant turn and a nudge, then a program appearing from nowhere.
    """
    cleaned, stats = clean_row(row(train_on=[6], messages=aborted_then_retry(fresh=10)))

    assert stats["aborted_pairs"] == 0
    kept_dead_turn = cleaned["messages"][4]
    assert kept_dead_turn["role"] == "assistant"
    assert kept_dead_turn["reasoning_content"] == "x" * 40_000
    # The earlier tool-call turn is ordinary context and does lose its reasoning.
    assert stats["stripped_reasoning"] == 1


def test_an_ordinary_untrained_turn_still_loses_its_reasoning():
    messages = [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "q"},
        {"role": "assistant", "content": "first", "reasoning_content": "CONTEXT_THINKING"},
        {"role": "user", "content": "q2"},
        {"role": "assistant", "content": "answer", "reasoning_content": "TRAINED"},
    ]
    cleaned, stats = clean_row(row(train_on=[4], messages=messages))

    assert "reasoning_content" not in cleaned["messages"][2]
    assert stats["stripped_reasoning"] == 1


def test_the_manifest_pins_what_was_written(tmp_path):
    """The corpus is not in git, so its hash is the only thing tying a run to its data."""
    import json

    from scripts.clean_corpus import main, sha256_of

    source = tmp_path / "in.jsonl"
    source.write_text(json.dumps(row(train_on=[6], messages=aborted_then_retry())) + "\n")
    out = tmp_path / "out.jsonl"

    assert main(["--in", str(source), "--out", str(out)]) == 0

    manifest = json.loads((tmp_path / "out.manifest.json").read_text())
    assert manifest["sha256"] == sha256_of(out)
    assert manifest["rows"] == 1
    assert manifest["train_targets"] == 1
    assert manifest["inputs"][0]["sha256"] == sha256_of(source)
    assert manifest["cleaner"]["dropped_aborted_pairs"] == 1


# --- the sample that keeps the recovery behaviour in the data -----------------------


def test_the_sample_is_decided_by_the_case_id_not_the_iteration_order():
    """A rerun must pick the same rows, or the corpus stops being reproducible."""
    from scripts.clean_corpus import sampled_in

    first = [sampled_in(f"v2-{index:04d}", 0.15) for index in range(500)]
    again = [sampled_in(f"v2-{index:04d}", 0.15) for index in range(500)]

    assert first == again
    assert 0.10 < sum(first) / len(first) < 0.20


def test_a_rate_of_zero_keeps_nothing_and_one_keeps_everything():
    from scripts.clean_corpus import sampled_in

    assert sampled_in("v2-0001", 0.0) is False
    assert sampled_in("v2-0001", 1.0) is True


def test_a_sampled_row_keeps_the_pair_and_its_reasoning():
    """The point of the sample: the recovery turn keeps the dead end it recovers from."""
    cleaned, stats = clean_row(
        row(train_on=[6], messages=aborted_then_retry()), keep_pair=True
    )

    assert stats["aborted_pairs"] == 0
    assert stats["kept_pairs"] == 1
    assert len(cleaned["messages"]) == 7
    assert cleaned["messages"][4]["reasoning_content"] == "x" * 40_000


def test_an_unsampled_row_still_drops_the_pair():
    cleaned, stats = clean_row(
        row(train_on=[6], messages=aborted_then_retry()), keep_pair=False
    )

    assert stats["aborted_pairs"] == 1
    assert stats["kept_pairs"] == 0
    assert len(cleaned["messages"]) == 5


def test_sampling_never_changes_a_training_target():
    """Whatever the sample says, the targets are the gate's business and must not move."""
    unsampled, _ = clean_row(row(train_on=[6], messages=aborted_then_retry()), keep_pair=False)
    sampled, _ = clean_row(row(train_on=[6], messages=aborted_then_retry()), keep_pair=True)

    assert unsampled["messages"][unsampled["train_on"][0]] == sampled["messages"][
        sampled["train_on"][0]
    ]
