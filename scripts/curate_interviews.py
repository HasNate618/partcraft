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
    INTERVIEWER_SYSTEM,
    Brief,
    HiddenDimension,
    build_transcript,
    choose_policy,
    required_field_recall,
    required_numbers,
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
    parser.add_argument(
        "--repeat",
        type=int,
        default=1,
        help="Interviews per holder, each with its own seed, so policies repeat.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Truncate the manifest first. The default appends, so a long run can be resumed.",
    )
    parser.add_argument(
        "--then-build",
        action="store_true",
        help="After a transcript passes, build the part from what the user actually stated.",
    )
    parser.add_argument(
        "--build-dir",
        type=Path,
        default=Path("results/interview-builds"),
        help="Where builds from interview outcomes are checkpointed.",
    )
    parser.add_argument("--build-attempts", type=int, default=3)
    parser.add_argument("--seed", type=int, default=20261129)
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--max-tokens", type=int, default=8192)
    return parser.parse_args(argv)


def existing_runs(path: Path) -> set[tuple[str, int]]:
    """Identify interviews already recorded, so a resumed run does not duplicate them."""
    if not path.is_file():
        return set()
    done: set[tuple[str, int]] = set()
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            continue
        done.add((str(data.get("case_id")), int(data.get("run", 1))))
    return done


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
        # The stored dimensions, so a record can be audited without the brief file. Without this
        # a record claiming a perfect recall was unfalsifiable.
        "expected": [asdict(number) for number in required_numbers(holder)],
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


def _interview_one(
    case_id: str, holder, run: int, args: argparse.Namespace, complete, client: TeacherClient
) -> dict:
    rng = random.Random(f"{args.seed}:{case_id}:{run}")
    policy = choose_policy(rng)
    user = simulate_user(holder, policy, rng)
    transcript = build_transcript(holder, policy, ask=teacher_interviewer(complete), user=user)
    record = _interview_record(case_id, holder, transcript, client, policy)
    record["run"] = run
    if args.then_build and record["passed"]:
        record["build"] = _build_from_interview(case_id, holder, transcript, run, args, client)
    return record


def _build_from_interview(
    case_id: str,
    holder,
    transcript,
    run: int,
    args: argparse.Namespace,
    client: TeacherClient,
) -> dict:
    """Build the part the interview established, and record what the judges said.

    An interview alone teaches the model to ask. Building from its outcome teaches the pair, and
    the prompt carries only the dimensions the user actually stated — anything the interview did
    not settle stays unstated rather than being invented.
    """
    from partcraft.curation import curate_case
    from partcraft.routing import build_case_from_transcript

    case = build_case_from_transcript(
        case_id=f"{case_id}-built-{run}",
        opening=holder.prompt,
        transcript=transcript,
        holder=holder,
    )
    result = curate_case(
        case,
        client,
        results_dir=args.build_dir,
        max_attempts=args.build_attempts,
    )
    last = result.attempts[-1] if result.attempts else None
    return {
        "case_id": case.case_id,
        "prompt": case.prompt,
        "status": result.status,
        "stop_reason": result.stop_reason,
        "attempts": len(result.attempts),
        "print_ready": None if last is None else _print_ready(last.print_verdict),
    }


def _print_ready(verdict) -> bool | None:
    if isinstance(verdict, dict):
        value = verdict.get("print_ready")
        return value if isinstance(value, bool) else None
    return None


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
        # The interviewer is not writing CadQuery, so it must not run under the CAD system prompt,
        # which ends "return one fenced Python block" and contradicts the interview instructions.
        return client.complete(prompt, None, None, system=INTERVIEWER_SYSTEM).content

    args.out.parent.mkdir(parents=True, exist_ok=True)
    done = set() if args.overwrite else existing_runs(args.out)
    passed = 0
    attempted = 0
    with args.out.open("w" if args.overwrite else "a", encoding="utf-8") as handle:
        for case_id, holder in holders:
            for run in range(1, args.repeat + 1):
                if (case_id, run) in done:
                    continue
                attempted += 1
                record = _interview_one(case_id, holder, run, args, complete, client)
                handle.write(json.dumps(record, sort_keys=True) + "\n")
                handle.flush()
                passed += int(record["passed"])
                build = record.get("build")
                built = (
                    ""
                    if not build
                    else f" build={build['status']} print_ready={build['print_ready']}"
                )
                print(
                    f"{case_id}#{run}: {record['policy']} recall={record['recall']:.2f} "
                    f"turns={len(record['turns'])} passed={record['passed']}{built}"
                )
    print(f"{passed}/{attempted} transcripts pass the recall gate")
    return 0 if attempted and passed == attempted else 1


if __name__ == "__main__":
    raise SystemExit(main())
