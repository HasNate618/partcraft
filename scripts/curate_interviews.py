"""Curate interview transcripts: a teacher interviewer against a simulated user.

Usage:
    uv run python scripts/curate_interviews.py \
        --cases data/cases/dev.jsonl --out data/manifests/interviews.jsonl \
        --model opencode-go/deepseek-v4.1-flash --endpoint http://bifrost.home.lab/v1 --limit 4

Only cases that carry a spec can be interviewed, because the simulated user answers from the
spec. Each transcript records the policy, every number with its origin, and the recall the gate
measured, so a failing interview stays in the corpus as evidence rather than disappearing.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from collections.abc import Sequence
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from partcraft.evaluation import load_cases
from partcraft.interview import (
    Brief,
    HiddenDimension,
    build_transcript,
    choose_policy,
    required_field_recall,
    simulate_user,
    teacher_interviewer,
)
from partcraft.teacher import TeacherClient, TeacherConfig


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="curate_interviews")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--cases", type=Path, help="Case file whose specs the user answers from.")
    source.add_argument(
        "--briefs",
        type=Path,
        help="Brief file: a prompt plus the dimensions its author holds, for parts with no spec.",
    )
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--seed", type=int, default=20261129)
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--max-tokens", type=int, default=8192)
    return parser.parse_args(argv)


def load_briefs(path: Path) -> list[Brief]:
    """Read briefs, which are the only ground truth a complex request can be interviewed against."""
    briefs = []
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        data = json.loads(line)
        briefs.append(
            Brief(
                case_id=data["case_id"],
                prompt=data["prompt"],
                hidden=tuple(
                    HiddenDimension(
                        label=item["label"],
                        value=float(item["value"]),
                        unit=item.get("unit", "mm"),
                    )
                    for item in data["hidden"]
                ),
            )
        )
    return briefs


def _interview_record(
    case_id: str, holder, transcript, client: TeacherClient, policy: str
) -> dict:
    recall = required_field_recall(transcript, holder)
    return {
        "case_id": case_id,
        "policy": policy,
        "recall": recall,
        "passed": recall == 1.0,
        "turns": [asdict(turn) for turn in transcript.turns],
        "numbers": [asdict(number) for number in transcript.numbers],
        "teacher": {
            "model": client.config.model,
            "endpoint": client.config.endpoint,
            "temperature": client.config.temperature,
        },
        "created_at": _now(),
    }


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    if args.briefs is not None:
        holders = [(brief.case_id, brief) for brief in load_briefs(args.briefs)]
        source = args.briefs
    else:
        holders = [
            (case.case_id, case.spec)
            for case in load_cases(args.cases)
            if case.spec is not None
        ]
        source = args.cases
    if args.limit is not None:
        holders = holders[: args.limit]
    if not holders:
        print(f"nothing to interview in {source}", file=sys.stderr)
        return 2

    client = TeacherClient(
        TeacherConfig(
            endpoint=args.endpoint,
            model=args.model,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
            api_key=os.environ.get("COHERE_API_KEY") or None,
        )
    )

    def complete(prompt: str) -> str:
        return client.complete(prompt, None, None).content

    args.out.parent.mkdir(parents=True, exist_ok=True)
    passed = 0
    with args.out.open("w", encoding="utf-8") as handle:
        for case_id, holder in holders:
            rng = random.Random(f"{args.seed}:{case_id}")
            policy = choose_policy(rng)
            user = simulate_user(holder, policy, rng)
            transcript = build_transcript(
                holder, policy, ask=teacher_interviewer(complete), user=user
            )
            record = _interview_record(case_id, holder, transcript, client, policy)
            handle.write(json.dumps(record, sort_keys=True) + "\n")
            passed += int(record["passed"])
            print(
                f"{case_id}: {policy} recall={record['recall']:.2f} "
                f"turns={len(record['turns'])} passed={record['passed']}"
            )
    print(f"{passed}/{len(holders)} transcripts pass the recall gate")
    return 0 if passed == len(holders) else 1


if __name__ == "__main__":
    raise SystemExit(main())
