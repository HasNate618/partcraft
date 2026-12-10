"""Remove the parts of a transcript that no gradient depends on.

The v2 corpus carries the agent loop's failures inside it. When a turn ran out of output space it
produced an assistant message with no content and no tool call, followed by a harness nudge, and the
model tried again from scratch. Those aborted turns are ~63% of the corpus bytes and every one of
them carries ``label = -100``: the loss never sees them, but the forward pass, the checkpointed
activations and the recompute all still pay for them.

Three edits are lossless with respect to every ``train_on`` turn:

1. **Drop what follows the last training target.** No gradient depends on it.
2. **Drop an (aborted assistant, nudge) pair when the next assistant brings its own reasoning.**
   The model is not being taught to continue from a dead turn, and the retry writes a fresh
   thought. The pair is kept when the retry is thin, so the transcript never jumps straight from a
   tool result to code with nothing explaining it.
3. **Strip ``reasoning_content`` from assistant turns that are not training targets.** They are
   context, not targets, and inference does not re-feed earlier turns' thinking either.

The gate is the point: every ``train_on`` message must come out byte-identical, at a new index.
Anything else and this script exits non-zero rather than writing a corpus that teaches something
slightly different.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

NUDGE = "You ran out of output space"
MIN_FRESH_REASONING = 500
# The aborted-turn pair is what teaches "I ran out of space, recover like this". Dropping all of
# them removes the only context in which the recovery turn is learned, so a sample keeps the pair
# whole: the recovery behaviour stays in the data at a fraction of the bytes.
KEEP_PAIR_RATE = 0.15


def _is_aborted_assistant(message: dict[str, Any]) -> bool:
    """A turn that produced neither words nor a tool call: the output ran out first."""
    if message.get("role") != "assistant":
        return False
    if message.get("tool_calls"):
        return False
    return not (message.get("content") or "").strip()


def _is_nudge(message: dict[str, Any]) -> bool:
    """The harness telling the model it ran out of space, which is not user intent."""
    if message.get("role") != "user":
        return False
    content = message.get("content") or ""
    return content.lstrip().startswith("<tool_response>") and NUDGE in content


def _fresh_reasoning(messages: list[dict[str, Any]], index: int) -> int:
    if index >= len(messages) or messages[index].get("role") != "assistant":
        return 0
    return len(messages[index].get("reasoning_content") or "")


def sampled_in(case_id: str, rate: float) -> bool:
    """Whether this row is in the sample, decided by its id rather than by iteration order.

    A digest, not ``hash()``: Python salts string hashing per process, so a rerun would sample
    different rows and the corpus would stop being reproducible.
    """
    if rate <= 0:
        return False
    if rate >= 1:
        return True
    digest = hashlib.sha256(str(case_id).encode()).digest()
    return int.from_bytes(digest[:4], "big") / 2**32 < rate


def clean_row(
    row: dict[str, Any],
    *,
    min_fresh_reasoning: int = MIN_FRESH_REASONING,
    keep_pair: bool = False,
) -> tuple[dict[str, Any], dict[str, int]]:
    """One row with its dead weight removed, plus what was removed.

    Raises rather than returning a row whose training targets moved or changed: a corpus that is
    quietly wrong costs a whole run and looks fine on the loss curve.
    """
    messages = row["messages"]
    train_on = list(row["train_on"])
    if not train_on:
        raise ValueError(f"{row.get('case_id')}: a row with no training target")
    if max(train_on) >= len(messages) or min(train_on) < 0:
        raise ValueError(f"{row.get('case_id')}: train_on addresses a message that does not exist")

    stats = {"trailing": 0, "aborted_pairs": 0, "kept_pairs": 0, "stripped_reasoning": 0}
    keep = [True] * len(messages)
    # A pair kept because the retry says little is kept for its reasoning: without it the
    # transcript jumps from a dead turn to code with nothing explaining the jump. Those turns keep
    # their thinking even though they are context, not targets.
    keep_reasoning: set[int] = set()

    last = max(train_on)
    for index in range(last + 1, len(messages)):
        keep[index] = False
        stats["trailing"] += 1

    index = 0
    while index < len(messages) - 1:
        pair_is_context = index not in train_on and (index + 1) not in train_on
        if (
            pair_is_context
            and keep[index]
            and keep[index + 1]
            and _is_aborted_assistant(messages[index])
            and _is_nudge(messages[index + 1])
            and _fresh_reasoning(messages, index + 2) >= min_fresh_reasoning
            and not keep_pair
        ):
            keep[index] = False
            keep[index + 1] = False
            stats["aborted_pairs"] += 1
            index += 2
            continue
        if (
            keep[index]
            and keep[index + 1]
            and _is_aborted_assistant(messages[index])
            and _is_nudge(messages[index + 1])
        ):
            keep_reasoning.add(index)
            stats["kept_pairs"] += 1
        index += 1

    cleaned: list[dict[str, Any]] = []
    moved_train_on: list[int] = []
    for index, message in enumerate(messages):
        if not keep[index]:
            continue
        copy = dict(message)
        if (
            copy.get("role") == "assistant"
            and index not in train_on
            and index not in keep_reasoning
        ):
            if copy.pop("reasoning_content", None) is not None:
                stats["stripped_reasoning"] += 1
        if index in train_on:
            moved_train_on.append(len(cleaned))
        cleaned.append(copy)

    result = dict(row)
    result["messages"] = cleaned
    result["train_on"] = moved_train_on
    _refuse_if_targets_moved(row, result)
    return result, stats


def _refuse_if_targets_moved(before: dict[str, Any], after: dict[str, Any]) -> None:
    """The gate: each training target must survive byte-identical, and all of them must survive."""
    case = before.get("case_id")
    if len(before["train_on"]) != len(after["train_on"]):
        kept = f"{len(before['train_on'])} targets became {len(after['train_on'])}"
        raise ValueError(f"{case}: {kept}")
    for old_index, new_index in zip(before["train_on"], after["train_on"], strict=True):
        original = before["messages"][old_index]
        survivor = after["messages"][new_index]
        if original != survivor:
            raise ValueError(f"{case}: target at message {old_index} changed when it was moved")
    if not after["messages"]:
        raise ValueError(f"{case}: cleaning removed every message")
    if max(after["train_on"]) >= len(after["messages"]):
        raise ValueError(f"{case}: a target now points past the end of the conversation")


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _bytes(row: dict[str, Any]) -> int:
    return len(json.dumps(row, ensure_ascii=False).encode())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="inputs", type=Path, action="append", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--manifest",
        type=Path,
        default=None,
        help="where to record the output's sha256 and counts; defaults beside --out",
    )
    parser.add_argument(
        "--keep-pair-rate",
        type=float,
        default=KEEP_PAIR_RATE,
        help="fraction of rows whose aborted-turn pair is kept whole, so the recovery behaviour "
        "stays in the data; 0 drops every pair, 1 keeps every one",
    )
    parser.add_argument(
        "--min-fresh-reasoning",
        type=int,
        default=MIN_FRESH_REASONING,
        help="keep an aborted pair when the retry's own reasoning is shorter than this",
    )
    arguments = parser.parse_args(argv)

    rows: list[dict[str, Any]] = []
    for path in arguments.inputs:
        rows.extend(json.loads(line) for line in path.read_text().splitlines() if line.strip())

    totals = {"trailing": 0, "aborted_pairs": 0, "kept_pairs": 0, "stripped_reasoning": 0}
    before_bytes = 0
    after_bytes = 0
    cleaned: list[dict[str, Any]] = []
    for row in rows:
        before_bytes += _bytes(row)
        result, stats = clean_row(
            row,
            min_fresh_reasoning=arguments.min_fresh_reasoning,
            keep_pair=sampled_in(row["case_id"], arguments.keep_pair_rate),
        )
        for key, value in stats.items():
            totals[key] += value
        after_bytes += _bytes(result)
        cleaned.append(result)

    seen = {row["case_id"] for row in cleaned}
    if len(seen) != len(cleaned):
        raise SystemExit("duplicate case_id in the cleaned corpus; refusing to write")

    arguments.out.parent.mkdir(parents=True, exist_ok=True)
    with arguments.out.open("w") as handle:
        for row in cleaned:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    manifest_path = arguments.manifest or arguments.out.with_suffix(".manifest.json")
    manifest = {
        "path": str(arguments.out),
        "sha256": sha256_of(arguments.out),
        "rows": len(cleaned),
        "bytes": arguments.out.stat().st_size,
        "train_targets": sum(len(row["train_on"]) for row in cleaned),
        "inputs": [
            {"path": str(path), "sha256": sha256_of(path)} for path in arguments.inputs
        ],
        "cleaner": {
            "min_fresh_reasoning": arguments.min_fresh_reasoning,
            "keep_pair_rate": arguments.keep_pair_rate,
            "dropped_trailing": totals["trailing"],
            "dropped_aborted_pairs": totals["aborted_pairs"],
            "stripped_reasoning": totals["stripped_reasoning"],
        },
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")

    print(
        json.dumps(
            {
                "rows": len(cleaned),
                "inputs": [str(path) for path in arguments.inputs],
                "output": str(arguments.out),
                "sha256": manifest["sha256"],
                "mb_before": round(before_bytes / 1e6, 1),
                "mb_after": round(after_bytes / 1e6, 1),
                "dropped_trailing": totals["trailing"],
                "dropped_aborted_pairs": totals["aborted_pairs"],
                "stripped_reasoning": totals["stripped_reasoning"],
            },
            indent=2,
        ),
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
