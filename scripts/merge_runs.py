"""Merge every run on disk into one SFT corpus, without touching the runs.

A prompt can be generated more than once -- retried on another teacher, rerun at a different token
cap -- and the copies are not interchangeable. One row may carry three trainable turns where another
carries two, and training on both copies would weight that prompt twice. So the merge keeps the
richest trace per prompt and records where it came from, and every run stays on disk as the evidence
behind the row it contributed.

A row is admitted only when it cleared the gate and lists a turn that may carry loss, which are the
two things `partcraft.training` refuses to open a file without. Rows longer than the training window
are written to their own file rather than dropped, because "too long" is a decision for the trainer,
not a reason to lose a paid row.

    nix develop -c uv run python scripts/merge_runs.py \\
        --runs results/runs --out data/sft/corpus-v2.jsonl
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

# The window the student is trained at. A row beyond it cannot be trained whole.
TRAINING_WINDOW_TOKENS = 64_000


@dataclass(frozen=True)
class Candidate:
    case_id: str
    run: str
    turns: int
    tokens: int
    record: dict
    teacher: str

    @property
    def rank(self) -> tuple[int, int]:
        """Richer traces win; equal traces prefer the shorter context, which is the same story told
        with less prefill."""
        return (-self.turns, self.tokens)


def _teacher_for(case_json: Path) -> str:
    try:
        return json.loads(case_json.read_text()).get("teacher_model") or ""
    except (OSError, ValueError):
        return ""


def load_candidates(runs_root: Path) -> dict[str, list[Candidate]]:
    by_case: dict[str, list[Candidate]] = {}
    for path in sorted(runs_root.glob("*/v2-*/conversation.json")):
        try:
            record = json.loads(path.read_text())
        except (OSError, ValueError):
            # A truncated transcript from a reboot is not a row.
            continue
        attempts = [a for a in (record.get("gate_summary") or []) if isinstance(a, dict)]
        if not any(a.get("passes") for a in attempts):
            continue
        train_on = record.get("train_on") or []
        if not train_on:
            # Training rejects a row with no trainable turn, so it is not a row.
            continue
        case_id = record["case_id"]
        candidate = Candidate(
            case_id=case_id,
            run=path.parent.parent.name,
            turns=len(train_on),
            tokens=int(record.get("conversation_tokens_estimate") or 0),
            record=record,
            teacher=_teacher_for(path.parent / "case.json"),
        )
        by_case.setdefault(case_id, []).append(candidate)
    return by_case


def build_row(candidate: Candidate) -> dict:
    """The two keys training consumes, plus the provenance that explains them."""
    checks = ((candidate.record.get("gate_summary") or [{}])[0].get("checks") or {})
    blocked = [name for name, value in checks.items() if value is False]
    return {
        "case_id": candidate.case_id,
        "prompt": candidate.record.get("prompt"),
        "messages": candidate.record["messages"],
        "train_on": candidate.record["train_on"],
        "teacher_model": candidate.teacher,
        "source_run": candidate.run,
        "conversation_tokens_estimate": candidate.tokens,
        "system_prompt_sha256": candidate.record.get("system_prompt_sha256"),
        "census_version": candidate.record.get("census_version"),
        "failing_checks": blocked,
    }


def merge(runs_root: Path) -> tuple[list[dict], list[dict], dict]:
    by_case = load_candidates(runs_root)
    rows, long_rows = [], []
    duplicates = 0
    for case_id in sorted(by_case):
        candidates = by_case[case_id]
        if len(candidates) > 1:
            duplicates += 1
        best = min(candidates, key=lambda c: c.rank)
        row = build_row(best)
        (long_rows if best.tokens > TRAINING_WINDOW_TOKENS else rows).append(row)
    stats = {
        "cases": len(by_case),
        "rows": len(rows),
        "over_window": len(long_rows),
        "deduped": duplicates,
    }
    return rows, long_rows, stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, default=Path("results/runs"))
    parser.add_argument("--out", type=Path, default=Path("data/sft/corpus-v2.jsonl"))
    args = parser.parse_args(argv)

    rows, long_rows, stats = merge(args.runs)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("".join(json.dumps(row) + "\n" for row in rows))
    over_path = args.out.with_name(args.out.stem + "-over64k.jsonl")
    over_path.write_text("".join(json.dumps(row) + "\n" for row in long_rows))

    print(
        f"cases={stats['cases']} rows={stats['rows']} over_window={stats['over_window']} "
        f"deduped={stats['deduped']}"
    )
    print(f"wrote {args.out} and {over_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
