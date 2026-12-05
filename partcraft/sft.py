"""Turning manifest records into chat transcripts a student model trains on.

The manifest says what a case *is*: its bucket, its program, its measurement, its provenance. This
module says what the conversation looked like, because a training row is a transcript and not a
prompt-program pair.

Four things here are decisions rather than formatting.

- **The system prompt is the runtime prompt.** Training on a different one is train-inference skew,
  and the skew is invisible until deployment. The system text comes from ``partcraft.teacher`` so
  there is one copy of it.
- **Only assistant turns are trained.** The user turn and the system turn are context; a model
  trained to predict the user's own words learns to write requests, not parts.
- **A repair is a transcript, not a pair.** The failed program and the feedback that named the
  defect both belong in the conversation, because at inference the model sees its own bad attempt
  and the harness's complaint.
- **A correct decline is a target.** An impossible request has a right answer in prose, and a model
  that has never seen one refuses nothing.

Rows carry ``train_on``: the message indices whose tokens are trained. That is a statement about the
data, so it is checked far from any tokenizer, and the trainer masks after templating.
"""

from __future__ import annotations

from partcraft.dataset import (
    GOLD,
    PRINTABLE_GOLD,
    PROMPT_VERIFIED,
    REFUSED_CORRECTLY,
    RUNTIME_REPAIR_PAIR,
    SPEC_CORRECT_UNPRINTABLE,
    TEACHER_REPAIRED,
    ManifestRecord,
)
from partcraft.teacher import SYSTEM, format_feedback

# Buckets that become training rows, and why each one earns its place.
TRAINABLE = {
    GOLD: "verified against a spec, printed",
    PRINTABLE_GOLD: "verified against a spec and printable",
    PROMPT_VERIFIED: "matched every dimension the prompt stated",
    TEACHER_REPAIRED: "a defect was named and then fixed in the same conversation",
    RUNTIME_REPAIR_PAIR: "the program failed to run and the next one ran",
    REFUSED_CORRECTLY: "declined a request that cannot be met",
    # Geometry the harness verified that the slicer would not print. Kept because printability is a
    # metric recorded beside the row, not a gate on it: the request asked for a shape, and the shape
    # is right. The print verdict travels in the row so an eval can still measure it separately.
    SPEC_CORRECT_UNPRINTABLE: "matched every dimension the prompt stated; unprintable",
}

# Buckets deliberately excluded, with the reason stated so a smaller corpus is not a mystery.
EXCLUDED = {
    "failed": "no usable answer",
    "valid_but_wrong": "a wrong part is evaluation material, not a target",
    "ignored_impossible": "built a request it was asked to decline",
    "execution_only": "ran, but nothing about it was checked",
}


def fenced(program: str) -> str:
    """The output contract's one fenced block, which is what the model must learn to emit."""
    body = program.strip("\n")
    return f"```python\n{body}\n```"


def messages_for(record: ManifestRecord) -> list[dict] | None:
    """The transcript for one record, or None when the record is not a training target."""
    if record.bucket not in TRAINABLE:
        return None
    if record.bucket == REFUSED_CORRECTLY:
        answer = (record.response or "").strip()
        if not answer:
            return None
        turns = [{"role": "user", "content": record.prompt}]
        turns.append({"role": "assistant", "content": answer})
        return [{"role": "system", "content": SYSTEM}, *turns]
    if not record.program:
        return None

    turns: list[dict] = [{"role": "user", "content": record.prompt}]
    if record.turn == 2 and record.followup:
        if not record.history_program:
            return None
        turns.append({"role": "assistant", "content": fenced(record.history_program)})
        turns.append({"role": "user", "content": record.followup})
    elif record.failed_program and record.feedback:
        # A repair: the harness shows the model its own program and what is wrong with it.
        turns.append({"role": "assistant", "content": fenced(record.failed_program)})
        turns.append({"role": "user", "content": format_feedback(record.feedback)})
    turns.append({"role": "assistant", "content": fenced(record.program)})
    return [{"role": "system", "content": SYSTEM}, *turns]


def train_on(messages: list[dict], *, repaired: bool = False) -> list[int]:
    """The assistant turns, where the loss belongs.

    A repair transcript shows the model the program that failed so that the complaint makes sense.
    That turn is context, not a target: training on it rewards the student for writing the very
    defect the teacher was paid to correct. Only the corrected turn carries loss.
    """
    assistant = [index for index, message in enumerate(messages) if message["role"] == "assistant"]
    if repaired and len(assistant) > 1:
        return assistant[-1:]
    return assistant


def row_for(record: ManifestRecord) -> dict | None:
    """One JSONL training row, or None when the record is not trainable."""
    messages = messages_for(record)
    if messages is None:
        return None
    return {
        "case_id": record.case_id,
        "messages": messages,
        "train_on": train_on(
            messages, repaired=bool(record.failed_program and record.feedback)
        ),
        "bucket": record.bucket,
        "tier": record.tier,
        "turn": record.turn,
        # Recorded, not gated: a consumer that wants only printable rows can filter on this, and one
        # that wants the geometry keeps it.
        "print_ready": _print_ready(record),
    }


def _print_ready(record: ManifestRecord) -> bool | None:
    verdict = record.print_verdict
    if isinstance(verdict, dict):
        return verdict.get("print_ready")
    return None


def rows(records) -> tuple[list[dict], dict[str, int]]:
    """Every trainable row, plus a count of what each excluded bucket cost."""
    built: list[dict] = []
    skipped: dict[str, int] = {}
    for record in records:
        row = row_for(record)
        if row is None:
            skipped[record.bucket] = skipped.get(record.bucket, 0) + 1
            continue
        built.append(row)
    return built, skipped
