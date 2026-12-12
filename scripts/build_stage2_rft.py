"""Assemble the stage-2 RFT dataset: on-policy winners + crisp corpus anchors.

Two sources, one row shape (case_id/prompt/messages/train_on):

- **Anchors** are the cleanest rows already in ``corpus-v2-clean.jsonl``,
  re-cut so they stop teaching the habits stage 1 picked up: everything after
  the first ``PASS:`` tool verdict is dropped (post-PASS rebuilds), rows
  carrying output-space recovery artifacts are excluded, reasoning up to the
  pass is capped, and only the passing build plus the closing summary are
  trained on. This costs no API spend and no GPU time.
- **Winners** are epoch-2 rollouts (see ``collect_rft_rollouts.py``) that
  passed the deterministic filter (one valid watertight solid, DfAM pass,
  print-ready when sliced, no debug stubs, containers not solid bricks).
  At most one winner per prompt, so easy prompts cannot dominate.

Reasoning caps are counted in characters (the executor records no token
count per turn); 14,000 chars ~= 3,500 tokens at ~4 chars/token.

Usage:
    python scripts/build_stage2_rft.py --rollouts data/rft/epoch2-rollouts.jsonl
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_eval_subset import _stratum_seed, largest_remainder  # noqa: E402

MAX_ANCHOR_REASONING_CHARS = 10_000
MAX_WINNER_REASONING_CHARS = 14_000
MIN_ANCHOR_PROGRAM_LINES = 25
MIN_WINNER_PROGRAM_LINES = 15
MAX_CONTAINER_FILL = 0.88
OOS_MARKER = "ran out of output space"
OOS_OPENERS = ("as discussed", "already designed")
CONTAINER_WORDS = (
    "box", "tray", "caddy", "cup", "holder", "organizer", "organiser",
    "planter", "bowl", "bin", "enclosure", "case",
)


def normalize_prompt(text: str) -> str:
    return " ".join(text.lower().split())


def prompt_style(prompt: str) -> str:
    return "dimensioned" if re.search(r"\d+(\.\d+)?\s*mm", prompt) else "casual"


def _texts(message: dict):
    yield message.get("content") or ""
    yield message.get("reasoning_content") or ""


def _first_pass_index(messages: list[dict]) -> int | None:
    for index, message in enumerate(messages):
        if message.get("role") == "tool" and "PASS:" in (message.get("content") or ""):
            return index
    return None


def _passing_build(messages: list[dict], pass_index: int):
    """(index, program) of the nearest build call before the pass, edits notwithstanding."""
    for index in range(pass_index - 1, -1, -1):
        message = messages[index]
        if message.get("role") != "assistant":
            continue
        for call in message.get("tool_calls") or []:
            function = call.get("function") or {}
            if function.get("name") != "build":
                continue
            try:
                arguments = json.loads(function.get("arguments") or "{}")
            except (TypeError, ValueError):
                continue
            program = arguments.get("program")
            if program:
                return index, program
    return None, None


def reasoning_chars(messages: list[dict]) -> int:
    return sum(
        len(message.get("reasoning_content") or "")
        for message in messages
        if message.get("role") == "assistant"
    )


def crisp_anchor(row: dict):
    """Re-cut one corpus row at its first PASS. Returns (new_row | None, rejection reason)."""
    messages = row.get("messages") or []
    if any(OOS_MARKER in text.lower() for message in messages for text in _texts(message)):
        return None, "output-space recovery artifact"
    pass_index = _first_pass_index(messages)
    if pass_index is None:
        return None, "no PASS verdict"
    build_index, program = _passing_build(messages, pass_index)
    if build_index is None:
        return None, "pass without a build call"
    first_trained = (row.get("train_on") or [build_index])[0]
    opener_source = messages[first_trained] if 0 <= first_trained < len(messages) else {}
    opener = (opener_source.get("reasoning_content") or opener_source.get("content") or "")
    if opener.strip().lower().startswith(OOS_OPENERS):
        return None, "output-space continuation opener"
    if sum(1 for line in program.splitlines() if line.strip()) < MIN_ANCHOR_PROGRAM_LINES:
        return None, "passing program under 25 lines"

    kept = copy.deepcopy(messages[: pass_index + 1])
    train_on = [build_index]
    last = messages[-1] if messages else {}
    if (
        last.get("role") == "assistant"
        and not last.get("tool_calls")
        and len(messages) - 1 > pass_index
        and (last.get("content") or "").strip()
    ):
        kept.append(copy.deepcopy(last))
        train_on.append(len(kept) - 1)
    if reasoning_chars(kept) > MAX_ANCHOR_REASONING_CHARS:
        return None, "reasoning over 10k chars to first pass"
    return (
        {
            "case_id": row.get("case_id"),
            "prompt": row.get("prompt") or _user_text(kept),
            "messages": kept,
            "train_on": train_on,
        },
        "kept",
    )


def _user_text(messages: list[dict]) -> str:
    for message in messages:
        if message.get("role") == "user":
            return message.get("content") or ""
    return ""


def _fill_ratio(measurement: dict):
    if measurement.get("fill_ratio") is not None:
        return measurement["fill_ratio"]
    volume = measurement.get("volume_mm3") or measurement.get("volume")
    bbox = measurement.get("bbox_mm") or {}
    dims = [bbox.get(axis) for axis in ("x", "y", "z")] if isinstance(bbox, dict) else list(bbox)
    if volume and len(dims) == 3 and all(isinstance(d, (int, float)) and d > 0 for d in dims):
        return volume / (dims[0] * dims[1] * dims[2])
    return None


def winner_rejection(record: dict):
    """None if a rollout may train, else the filter that kept it out."""
    if not record.get("passed"):
        return "did not pass at collection"
    measurement = record.get("measurement") or {}
    if measurement.get("solid_count") != 1:
        return "not exactly one solid"
    if measurement.get("valid") is not True:
        return "solid not valid"
    if measurement.get("watertight") is not True:
        return "solid not watertight"
    if not (record.get("dfam") or {}).get("dfam_pass"):
        return "DfAM gate failed"
    verdict = record.get("print_verdict")
    if verdict is not None and not verdict.get("print_ready"):
        return "not print-ready"
    program = record.get("program") or ""
    code_lines = [
        line
        for line in program.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    if len(code_lines) < MIN_WINNER_PROGRAM_LINES:
        return "program under 15 code lines"
    if "testbox" in program or "print(" in program:
        return "debug probe in program"
    prompt = (record.get("prompt") or "").lower()
    if any(word in prompt for word in CONTAINER_WORDS):
        fill = _fill_ratio(measurement)
        if fill is not None and fill > MAX_CONTAINER_FILL:
            return "container prompt built as a solid brick"
    if reasoning_chars(record.get("messages") or []) > MAX_WINNER_REASONING_CHARS:
        return "reasoning over ~3.5k tokens"
    return None


def _winner_train_on(record: dict) -> list[int]:
    messages = record.get("messages") or []
    train_on = record.get("train_on") or []
    if (
        train_on
        and all(isinstance(i, int) and 0 <= i < len(messages) for i in train_on)
        and all(messages[i].get("role") == "assistant" for i in train_on)
    ):
        return list(train_on)
    summary = messages[-1] if messages and messages[-1].get("role") == "assistant" else None
    builds = [
        i
        for i, message in enumerate(messages)
        if message.get("role") == "assistant" and message.get("tool_calls")
    ]
    rebuilt = [builds[-1]] if builds else []
    if summary is not None and not summary.get("tool_calls") and len(messages) - 1 not in rebuilt:
        rebuilt.append(len(messages) - 1)
    return rebuilt


def select_winners(records: list[dict]):
    """At most one winner per source prompt: short repairs first, then shortest reasoning."""
    by_prompt: dict[str, list[dict]] = defaultdict(list)
    rejections: Counter = Counter()
    for record in records:
        reason = winner_rejection(record)
        if reason is None:
            by_prompt[record.get("source_case_id") or record.get("prompt")].append(record)
        else:
            rejections[reason] += 1
    rows = []
    for key in sorted(by_prompt, key=str):
        ranked = sorted(
            by_prompt[key],
            key=lambda r: (
                0 if r.get("calls") in (1, 2) else 1,
                reasoning_chars(r.get("messages") or []),
                r.get("sample", 0),
            ),
        )
        record = ranked[0]
        rows.append(
            {
                "case_id": f"{record.get('source_case_id')}-rft{record.get('sample', 0)}",
                "prompt": record.get("prompt") or _user_text(record.get("messages") or []),
                "messages": record.get("messages") or [],
                "train_on": _winner_train_on(record),
            }
        )
    return rows, rejections


def build_stage2(corpus_rows, rollout_records, *, anchors_wanted, seed, eval_texts):
    """Winners + stratified anchors, disjoint from every eval prompt by construction check."""
    eval_normalized = {normalize_prompt(text) for text in eval_texts}
    winners, rejections = select_winners(rollout_records)

    anchors, anchor_rejections = [], Counter()
    for row in corpus_rows:
        anchor, reason = crisp_anchor(row)
        if anchor is None:
            anchor_rejections[reason] += 1
        else:
            anchors.append(anchor)

    winner_prompts = {normalize_prompt(row["prompt"]) for row in winners}
    anchors = [a for a in anchors if normalize_prompt(a["prompt"]) not in winner_prompts]

    for row in winners + anchors:
        if normalize_prompt(row["prompt"]) in eval_normalized:
            raise ValueError(f"eval leakage: {row['prompt'][:80]!r} is in the eval bank")

    by_style: dict[str, list[dict]] = defaultdict(list)
    for anchor in anchors:
        by_style[prompt_style(anchor["prompt"])].append(anchor)
    allocation = largest_remainder(
        min(anchors_wanted, len(anchors)), {key: len(v) for key, v in by_style.items()}
    )
    chosen = []
    for style, members in by_style.items():
        shuffled = list(members)
        random.Random(_stratum_seed(seed, style)).shuffle(shuffled)
        chosen.extend(shuffled[: allocation.get(style, 0)])

    stats = {
        "rollouts": len(rollout_records),
        "winners": len(winners),
        "winner_rejections": dict(rejections),
        "anchors_available": len(anchors),
        "anchor_rejections": dict(anchor_rejections),
        "anchors": len(chosen),
        "total_rows": len(winners) + len(chosen),
    }
    return winners + chosen, stats


def _load_jsonl(path) -> list[dict]:
    return [
        json.loads(line)
        for line in Path(path).read_text().splitlines()
        if line.strip()
    ]


def _eval_texts(paths) -> list[str]:
    texts = []
    for path in paths:
        for row in _load_jsonl(path):
            if row.get("prompt"):
                texts.append(row["prompt"])
    return texts


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", default="data/sft/corpus-v2-clean.jsonl")
    parser.add_argument("--rollouts", default="data/rft/epoch2-rollouts.jsonl")
    parser.add_argument("--out", default="data/sft/stage2-rft.jsonl")
    parser.add_argument("--anchors", type=int, default=275)
    parser.add_argument("--seed", type=int, default=20261212)
    parser.add_argument(
        "--eval-prompts",
        nargs="+",
        default=[
            "data/cases/eval-v3/prompts-150.jsonl",
            "data/cases/eval-v3/prompts.jsonl",
            "data/cases/eval-v2/prompts.jsonl",
        ],
    )
    args = parser.parse_args(argv)

    corpus_rows = _load_jsonl(args.corpus)
    rollout_records = _load_jsonl(args.rollouts) if Path(args.rollouts).is_file() else []
    rows, stats = build_stage2(
        corpus_rows,
        rollout_records,
        anchors_wanted=args.anchors,
        seed=args.seed,
        eval_texts=_eval_texts(args.eval_prompts),
    )
    payload = "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(payload)
    manifest = {**stats, "sha256": hashlib.sha256(payload.encode()).hexdigest(), "seed": args.seed}
    manifest_path = out.with_suffix(".manifest.json")
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))
    print(f"wrote {len(rows)} rows -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
