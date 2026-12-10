"""Assemble the second eval bank from its parts and emit the prompt file the box generates from.

Five slices, scored separately because they answer different questions:

* ``eval``            exact parametric specs with hard assertions
* ``open``            hand-authored natural requests
* ``sampled-template`` the slot-assembled voice the training corpus also uses
* ``sampled-human``   the same requests, reworded and gated to keep every quantity
* ``refusal``         requests that cannot be built, where the right answer is to say so

Keeping the template and human voices in different files is what makes the template-overfitting
question answerable: a model can pass one and fail the other.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from partcraft.casebuilder import write_cases
from partcraft.evaluation import Case, load_cases, validate_cases


def _rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def build(
    base: Path, originals: Path, rewrites: Path, refusal: Path
) -> dict[str, tuple[Case, ...]]:
    """One bank, five slices, no duplicate case ids."""
    slices: dict[str, tuple[Case, ...]] = {
        "eval": load_cases(base / "eval.jsonl"),
        "open": load_cases(base / "eval_open_ended.jsonl"),
        "sampled-template": load_cases(originals),
        "sampled-human": () if not rewrites.is_file() else load_cases(rewrites),
        "refusal": load_cases(refusal) if refusal.is_file() else (),
    }
    seen: set[str] = set()
    for name, cases in slices.items():
        duplicates = seen & {case.case_id for case in cases}
        if duplicates:
            raise SystemExit(f"{name}: duplicate case ids {sorted(duplicates)[:3]}")
        seen |= {case.case_id for case in cases}
    return slices


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, default=Path("data/cases/v2"))
    parser.add_argument("--originals", type=Path, default=Path("data/cases/v2/sampled.jsonl"))
    parser.add_argument("--rewrites", type=Path, default=Path("/tmp/v2-sampled-rw.jsonl"))
    parser.add_argument("--refusal", type=Path, default=Path("data/cases/v2/refusal.jsonl"))
    parser.add_argument("--out-dir", type=Path, default=Path("data/cases/eval-v2"))
    parser.add_argument(
        "--prompts-out", type=Path, default=Path("data/cases/eval-v2/prompts.jsonl")
    )
    args = parser.parse_args(argv)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    slices = build(args.base, args.originals, args.rewrites, args.refusal)
    prompts: list[dict] = []
    total = 0
    for name, cases in slices.items():
        if not cases:
            print(f"{name}: skipped (empty)")
            continue
        validate_cases(cases)
        write_cases(args.out_dir / f"{name}.jsonl", cases)
        total += len(cases)
        print(f"{name}: {len(cases)}")
        for case in cases:
            row = {"case_id": case.case_id, "prompt": case.prompt}
            if case.followup:
                row["followup"] = case.followup
            prompts.append(row)
    args.prompts_out.write_text("".join(json.dumps(row) + "\n" for row in prompts))
    print(f"total: {total} cases -> {args.out_dir}")
    print(f"prompts: {len(prompts)} -> {args.prompts_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
