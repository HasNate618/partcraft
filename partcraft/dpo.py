"""Turn the rejudged preference pairs into DPO rows, without needing a GPU.

The pairs are the second half of the argument this project makes. SFT taught the student to write
CadQuery; 26 of its remaining failures are solids that build and are wrong, and 23 are kernel
exceptions on programs that look plausible. Those are distinctions a *judge* can make and a pair can
express, which is exactly what DPO consumes: for one prompt, one answer the kernel accepted and one
it rejected, with the complaint that separates them already measured.

Three things make a pair legitimate, and all three are checked here rather than assumed:

* The prompt must be the same prompt in both arms. Taking it from the training row by case id -- not
  re-sampling or rebuilding it -- is what guarantees that. The SFT corpus is preferred as the source
  because it holds the transcript exactly as the model was trained to read it, including the failed
  program and the complaint on a two-turn row.
* Both answers must satisfy the output contract, or the preference is about formatting and the model
  learns to write fences rather than to build parts.
* No pair may touch a `dev` or `eval` case. A preference derived from the frozen bank would leak the
  bank into training, and the leak would be invisible in the numbers.

Kept free of torch so the whole pipeline can be tested on a machine without a GPU.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from partcraft.contract import extract_program
from partcraft.sft import fenced
from partcraft.teacher import SYSTEM


@dataclass(frozen=True)
class Pair:
    """One prompt, one accepted answer, one rejected answer, and why it was rejected."""

    case_id: str
    turn: int
    messages: tuple[dict[str, str], ...]
    chosen: str
    rejected: str
    kinds: tuple[str, ...] = ()
    feedback: dict[str, Any] = field(default_factory=dict)

    @property
    def prompt_text(self) -> str:
        return "\n\n".join(message["content"] for message in self.messages)

    def to_row(self) -> dict:
        """TRL's conversational format: prompt, then one assistant message per arm."""
        return {
            "prompt": [dict(message) for message in self.messages],
            "chosen": [{"role": "assistant", "content": fenced(self.chosen)}],
            "rejected": [{"role": "assistant", "content": fenced(self.rejected)}],
            "case_id": self.case_id,
            "turn": self.turn,
            "kinds": list(self.kinds),
        }


def load_prompts(path: Path) -> dict[str, tuple[dict[str, str], ...]]:
    """Index case id -> the conversation the rejected answer was answering.

    Two shapes are supported: a built SFT row, whose ``messages`` are the transcript verbatim, and a
    corpus manifest record, which carries ``prompt``/``followup`` separately. The SFT row is
    preferable -- it is what the model actually saw -- but a manifest works when the rows are not to
    hand.
    """
    index: dict[str, tuple[dict[str, str], ...]] = {}
    for line in Path(path).read_text().splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        case_id = record.get("case_id")
        if not case_id:
            continue
        if record.get("messages"):
            messages = [dict(message) for message in record["messages"]]
            if messages and messages[-1]["role"] == "assistant":
                messages = messages[:-1]
            index.setdefault(case_id, tuple(messages))
        elif record.get("prompt"):
            index.setdefault(case_id, messages_for(record))
    return index


def messages_for(record: dict) -> tuple[dict[str, str], ...]:
    """The conversation the rejected answer was given, ending with the user's request."""
    messages: list[dict[str, str]] = [{"role": "system", "content": SYSTEM}]
    messages.append({"role": "user", "content": record["prompt"]})
    followup = record.get("followup")
    if followup:
        history = record.get("history_program") or ""
        messages.append({"role": "assistant", "content": fenced(history)})
        messages.append({"role": "user", "content": followup})
    return tuple(messages)


def build_pairs(
    pairs_path: Path, prompts_paths: Path | list[Path]
) -> tuple[list[Pair], dict[str, int]]:
    """Build every usable pair, and count the reasons the rest were dropped.

    Several prompt sources may be given; they are merged with the first one winning, so the exact
    training transcript is preferred and a manifest extract fills the gaps it leaves.
    """
    if isinstance(prompts_paths, Path):
        prompts_paths = [prompts_paths]
    index: dict[str, tuple[dict[str, str], ...]] = {}
    for path in prompts_paths:
        for case_id, messages in load_prompts(path).items():
            index.setdefault(case_id, messages)
    dropped: Counter[str] = Counter()
    built: list[Pair] = []
    for line in Path(pairs_path).read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        case_id = row["case_id"]
        messages = index.get(case_id)
        if messages is None:
            dropped["no prompt for this case"] += 1
            continue
        if not messages[-1]["content"]:
            dropped["no prompt to answer"] += 1
            continue
        for arm in ("chosen", "rejected"):
            try:
                extract_program(fenced(row[arm]))
            except Exception:
                dropped[f"{arm} does not satisfy the output contract"] += 1
                break
        else:
            built.append(
                Pair(
                    case_id=case_id,
                    turn=int(row.get("turn") or 1),
                    messages=messages,
                    chosen=row["chosen"],
                    rejected=row["rejected"],
                    kinds=tuple(row.get("kinds") or ()),
                    feedback=row.get("feedback") or {},
                )
            )
    return built, dict(dropped)


def leakage(pairs: list[Pair], case_paths: list[Path]) -> list[str]:
    """Any pair whose case id appears in a frozen bank file is a leak, and it is fatal."""
    held: set[str] = set()
    for path in case_paths:
        for line in Path(path).read_text().splitlines():
            if line.strip():
                held.add(json.loads(line)["case_id"])
    return sorted({pair.case_id for pair in pairs} & held)


def write_rows(pairs: list[Pair], path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as handle:
        for pair in pairs:
            handle.write(json.dumps(pair.to_row()) + "\n")
    return path
