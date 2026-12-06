"""Tests for the mask that decides what the student is taught."""

from __future__ import annotations

import pytest

from partcraft.training import (
    IGNORE_INDEX,
    build_example,
    build_examples,
    load_rows,
    packing_summary,
)


class StubTokenizer:
    """A chat template whose tokens are one per character, so spans are visible."""

    def apply_chat_template(self, messages, *, tokenize=False, add_generation_prompt=False):
        parts = [f"<|{m['role']}|>{m['content']}<|end|>" for m in messages]
        return "".join(parts)

    def encode(self, text, *, add_special_tokens=True):
        return [ord(character) for character in text]


def decode(ids):
    return "".join(chr(i) for i in ids)


def conversation():
    return [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "make a plate"},
        {"role": "assistant", "content": "BROKEN"},
        {"role": "user", "content": "the program failed"},
        {"role": "assistant", "content": "FIXED"},
    ]


def test_only_the_listed_turns_carry_loss():
    """A repair transcript contains the program that failed; it must not be a target."""
    example = build_example(StubTokenizer(), conversation(), [4])

    trained = decode([token for token in example.labels if token != IGNORE_INDEX])

    assert "FIXED" in trained
    assert "BROKEN" not in trained
    assert "make a plate" not in trained
    assert "<|user|>" not in trained
    assert example.trained_tokens < example.tokens


def test_two_targets_train_on_both_turns():
    """A revision quotes an answer the harness accepted, so both turns are legitimate targets."""
    example = build_example(StubTokenizer(), conversation(), [2, 4])

    trained = decode([token for token in example.labels if token != IGNORE_INDEX])

    assert "BROKEN" in trained
    assert "FIXED" in trained
    assert "make a plate" not in trained


def test_truncation_keeps_the_answer_and_drops_earlier_context():
    tokenizer = StubTokenizer()
    full = build_example(tokenizer, conversation(), [4])

    short = build_example(tokenizer, conversation(), [4], max_length=12)

    assert short.tokens == 12
    assert "FIXED" in decode([t for t in short.labels if t != IGNORE_INDEX])
    assert short.tokens < full.tokens


def test_a_row_truncated_away_from_its_answer_is_dropped_not_trained_on_nothing():
    tokenizer = StubTokenizer()

    example = build_example(tokenizer, conversation(), [2], max_length=6)

    assert example is None


def test_loading_refuses_a_target_that_is_not_an_assistant_turn(tmp_path):
    path = tmp_path / "rows.jsonl"
    path.write_text(
        '{"case_id": "a", "messages": [{"role": "user", "content": "x"},'
        ' {"role": "assistant", "content": "y"}], "train_on": [0]}\n'
    )

    with pytest.raises(ValueError, match="not an assistant turn"):
        load_rows(path)


def test_the_packing_summary_states_the_cost_of_an_epoch(tmp_path):
    tokenizer = StubTokenizer()
    rows = [
        {"case_id": "a", "messages": conversation(), "train_on": [4]},
        {"case_id": "b", "messages": conversation(), "train_on": [2, 4]},
    ]

    examples, dropped = build_examples(tokenizer, rows, max_length=4096)
    summary = packing_summary(examples, batch_size=2)

    assert dropped == {"truncated away from its answer": 0}
    assert summary["examples"] == 2
    assert summary["optimizer_steps_per_epoch"] == 1
    assert 0 < summary["trained_fraction"] < 1
