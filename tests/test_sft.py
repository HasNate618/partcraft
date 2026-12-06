"""Tests for chat transcripts built from manifest records."""

from __future__ import annotations

import pytest

from partcraft.dataset import (
    GOLD,
    REFUSED_CORRECTLY,
    SPEC_CORRECT_UNPRINTABLE,
    TEACHER_REPAIRED,
    VALID_BUT_WRONG,
    ManifestRecord,
)
from partcraft.sft import EXCLUDED, TRAINABLE, fenced, messages_for, row_for, rows, train_on
from partcraft.teacher import SYSTEM

PROMPT = "Make a 60 mm by 40 mm plate that is 5 mm thick."
PROGRAM = "import cadquery as cq\nresult = cq.Workplane('XY').box(60, 40, 5)\n"
FAILED_PROGRAM = "import cadquery as cq\nresult = box(60, 40, 5)\n"
FOLLOWUP = "Same as before, but 20 mm taller."


def record(**overrides) -> ManifestRecord:
    values = {
        "case_id": "req-0001",
        "split": "train",
        "family": "open_ended",
        "tier": 1,
        "bucket": GOLD,
        "bucket_reasons": ("final attempt 1 executed with spec_status=pass",),
        "prompt": PROMPT,
        "program": PROGRAM,
        "failed_program": None,
        "feedback": None,
        "spec_hash": "spec-hash-001",
        "prompt_hash": "a" * 64,
        "program_hash": "b" * 64,
        "measurement": None,
        "print_verdict": None,
        "provenance": {},
        "response": fenced(PROGRAM),
    }
    values.update(overrides)
    return ManifestRecord(**values)


def test_a_gold_record_becomes_a_system_user_assistant_transcript():
    messages = messages_for(record())

    assert [message["role"] for message in messages] == ["system", "user", "assistant"]
    assert messages[0]["content"] == SYSTEM
    assert messages[1]["content"] == PROMPT
    assert messages[2]["content"].startswith("```python\n")


def test_only_assistant_turns_are_trained():
    messages = messages_for(record())

    assert train_on(messages) == [2]


def test_the_system_prompt_is_the_runtime_prompt():
    """Training on a different system prompt is train-inference skew, and it is silent."""
    assert messages_for(record())[0]["content"] == SYSTEM


def test_a_repair_carries_the_failed_program_and_the_complaint():
    feedback = {
        "code": "spec_mismatch",
        "kind": "spec_mismatch",
        "failed_checks": [{"name": "L", "expected": 60, "actual": 40}],
    }
    repair = record(
        bucket=TEACHER_REPAIRED,
        bucket_reasons=("attempt 1 failed the spec check and a later attempt passed",),
        failed_program=FAILED_PROGRAM,
        feedback=feedback,
    )

    messages = messages_for(repair)

    assert [message["role"] for message in messages] == [
        "system",
        "user",
        "assistant",
        "user",
        "assistant",
    ]
    assert messages[2]["content"] == fenced(FAILED_PROGRAM)
    assert "bracket" not in messages[3]["content"].lower()


def test_a_repair_does_not_train_on_the_program_that_failed():
    """The failed attempt is context, not a target.

    Training on it teaches the student to write the defect we paid the teacher to correct: the loss
    at that turn is the model being rewarded for exactly the program the complaint is about.
    """
    feedback = {
        "code": "spec_mismatch",
        "kind": "spec_mismatch",
        "failed_checks": [{"name": "L", "expected": 60, "actual": 40}],
    }
    repair = record(
        bucket=TEACHER_REPAIRED,
        bucket_reasons=("attempt 1 failed the spec check and a later attempt passed",),
        failed_program=FAILED_PROGRAM,
        feedback=feedback,
    )

    row = row_for(repair)

    assert row["train_on"] == [4]
    assert row["messages"][2]["content"] == fenced(FAILED_PROGRAM)


def test_a_revision_carries_the_part_it_revises():
    revision = record(turn=2, followup=FOLLOWUP, history_program=PROGRAM)

    messages = messages_for(revision)

    assert [message["role"] for message in messages] == [
        "system",
        "user",
        "assistant",
        "user",
        "assistant",
    ]
    assert messages[2]["content"] == fenced(PROGRAM)
    assert messages[3]["content"] == FOLLOWUP
    # Both turns are targets here: turn one was an answer the harness accepted, and the revision
    # quotes it rather than correcting it.
    assert train_on(messages) == [2, 4]


def test_a_revision_without_its_first_program_is_not_a_row():
    assert messages_for(record(turn=2, followup=FOLLOWUP, history_program=None)) is None


def test_a_decline_trains_on_the_prose_it_actually_wrote():
    declined = record(
        bucket=REFUSED_CORRECTLY,
        bucket_reasons=("final attempt 1 declined a request that cannot be met",),
        program=None,
        response="A single part cannot also come apart again.",
        refusal={"expected": True, "observed": True, "kind": "contradictory"},
    )

    messages = messages_for(declined)

    assert messages[-1] == {
        "role": "assistant",
        "content": "A single part cannot also come apart again.",
    }
    assert "```" not in messages[-1]["content"]


def test_a_decline_with_no_text_is_not_a_row():
    declined = record(bucket=REFUSED_CORRECTLY, program=None, response="   ")

    assert messages_for(declined) is None


def test_a_wrong_part_is_evaluation_material_not_a_target():
    wrong = record(bucket=VALID_BUT_WRONG)

    assert messages_for(wrong) is None
    assert row_for(wrong) is None
    assert VALID_BUT_WRONG in EXCLUDED


def test_a_row_records_where_the_loss_belongs():
    row = row_for(record())

    assert row is not None
    assert row["train_on"] == [2]
    assert row["bucket"] == GOLD
    assert row["print_ready"] is None


def test_the_bucket_lists_do_not_overlap():
    assert not set(TRAINABLE) & set(EXCLUDED)


def test_rows_count_what_each_excluded_bucket_cost():
    built, skipped = rows([record(), record(case_id="req-0002", bucket=VALID_BUT_WRONG)])

    assert len(built) == 1
    assert skipped == {VALID_BUT_WRONG: 1}
    assert sum(skipped.values()) + len(built) == 2


@pytest.mark.parametrize("bucket", sorted(TRAINABLE))
def test_every_trainable_bucket_produces_a_row_or_a_stated_refusal(bucket):
    built = record(bucket=bucket, response=fenced(PROGRAM))

    row = row_for(built)

    assert row is not None, bucket


def test_correct_geometry_that_does_not_print_is_still_a_row():
    """Printability is recorded beside the row, not used to delete it."""
    unprintable = record(
        bucket=SPEC_CORRECT_UNPRINTABLE,
        bucket_reasons=("final attempt 1 matched every stated dimension",),
        print_verdict={"print_ready": False, "hard_warnings": ["thin wall 0.4 mm"]},
    )

    row = row_for(unprintable)

    assert row is not None
    assert row["print_ready"] is False
    assert row["messages"][2]["content"].startswith("```python")
