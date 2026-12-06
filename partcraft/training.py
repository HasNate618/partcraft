"""Turn SFT rows into masked training examples, without importing a deep-learning stack.

The whole risk of this stage is the mask. A chat transcript is mostly things the model must *read*:
the system prompt, the user's request, and -- after we found the bug -- the program that failed
and the complaint about it. Only the turns listed in ``train_on`` may carry loss. Getting that
wrong does not raise; it quietly teaches the student to write broken programs, and the loss curve
looks better than the model does.

So the masking lives here, in pure functions over a tokenizer, and the GPU script is a thin shell
around it that can only pass the wrong arguments, not invent a different mask.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

IGNORE_INDEX = -100


class Tokenizer(Protocol):
    """The slice of a Hugging Face tokenizer this module needs."""

    def apply_chat_template(
        self,
        messages: Sequence[dict],
        *,
        tokenize: bool = False,
        add_generation_prompt: bool = False,
    ) -> str: ...

    def encode(self, text: str, *, add_special_tokens: bool = True) -> list[int]: ...


@dataclass(frozen=True)
class Example:
    """One row, tokenised, with the loss limited to the turns that are targets."""

    case_id: str
    input_ids: list[int]
    labels: list[int]

    @property
    def tokens(self) -> int:
        return len(self.input_ids)

    @property
    def trained_tokens(self) -> int:
        return sum(1 for label in self.labels if label != IGNORE_INDEX)


def load_rows(path: Path) -> list[dict]:
    """Read the SFT JSONL, refusing a row whose targets point at nothing."""
    rows = []
    for line_number, line in enumerate(Path(path).read_text().splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number}: corrupt JSON: {exc}") from exc
        messages = row.get("messages")
        train_on = row.get("train_on")
        if not isinstance(messages, list) or not messages:
            raise ValueError(f"{path}:{line_number}: row has no messages")
        if not isinstance(train_on, list) or not train_on:
            raise ValueError(f"{path}:{line_number}: row trains on nothing")
        for index in train_on:
            if not isinstance(index, int) or index < 0 or index >= len(messages):
                raise ValueError(f"{path}:{line_number}: train_on index {index!r} is out of range")
            if messages[index].get("role") != "assistant":
                raise ValueError(
                    f"{path}:{line_number}: train_on index {index} is not an assistant turn;"
                    " training on a user turn teaches the model to write requests"
                )
        rows.append(row)
    return rows


def _render(tokenizer: Tokenizer, messages: Sequence[dict]) -> list[int]:
    text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=False)
    return list(tokenizer.encode(text, add_special_tokens=False))


def _turn_spans(tokenizer: Tokenizer, messages: Sequence[dict]) -> list[tuple[int, int]]:
    """Token span of each message, found by rendering every prefix.

    A chat template is prefix-consistent: the tokens of turn *i* are what the rendering gains when
    that turn is appended. Asking for the lengths this way avoids assuming any particular template's
    separators, which is where a hand-written mask goes wrong on the next model.
    """
    spans = []
    previous = 0
    for count in range(1, len(messages) + 1):
        length = len(_render(tokenizer, messages[:count]))
        spans.append((previous, length))
        previous = length
    return spans


def build_example(
    tokenizer: Tokenizer,
    messages: Sequence[dict],
    train_on: Sequence[int],
    *,
    max_length: int = 4096,
    case_id: str = "",
) -> Example | None:
    """One masked example, or ``None`` when the truncated row would train on nothing.

    Truncation keeps the tail: the answer is at the end of a transcript, and a row cut before its
    answer is a row that teaches nothing while costing a full sequence.
    """
    input_ids = _render(tokenizer, messages)
    spans = _turn_spans(tokenizer, messages)
    keep_from = 0
    if len(input_ids) > max_length:
        keep_from = len(input_ids) - max_length
        input_ids = input_ids[keep_from:]
    labels = [IGNORE_INDEX] * len(input_ids)
    trained = 0
    for index in train_on:
        start, end = spans[index]
        for position in range(max(start, keep_from), end):
            labels[position - keep_from] = input_ids[position - keep_from]
            trained += 1
    if trained == 0:
        return None
    return Example(case_id=case_id, input_ids=input_ids, labels=labels)


def build_examples(
    tokenizer: Tokenizer,
    rows: Sequence[dict],
    *,
    max_length: int = 4096,
) -> tuple[list[Example], dict[str, int]]:
    """Every example the rows can give, plus what was dropped and why."""
    examples: list[Example] = []
    dropped = {"truncated away from its answer": 0}
    for row in rows:
        example = build_example(
            tokenizer,
            row["messages"],
            row["train_on"],
            max_length=max_length,
            case_id=str(row.get("case_id", "")),
        )
        if example is None:
            dropped["truncated away from its answer"] += 1
            continue
        examples.append(example)
    return examples, dropped


def packing_summary(examples: Sequence[Example], *, batch_size: int) -> dict:
    """What one pass costs, so a run can be planned before it is paid for."""
    tokens = sum(example.tokens for example in examples)
    trained = sum(example.trained_tokens for example in examples)
    return {
        "examples": len(examples),
        "tokens": tokens,
        "trained_tokens": trained,
        "longest": max((example.tokens for example in examples), default=0),
        "optimizer_steps_per_epoch": (len(examples) + batch_size - 1) // batch_size,
        "trained_fraction": round(trained / tokens, 3) if tokens else 0.0,
    }
