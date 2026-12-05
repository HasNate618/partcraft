"""Write a case file from sampled request specifications.

    uv run python scripts/build_cases.py --count 200 --out data/cases/pilot.jsonl

One line per case: the prompt the teacher reads, the specification it was rendered from, its tier,
and its split. Revisions are skipped and counted, because a revision specification records no
change yet and inventing one would put words in the user's mouth.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from partcraft.casebuilder import build_cases, slots_for, write_cases, write_slots
from partcraft.requests import coverage, sample_requests


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="build_cases")
    parser.add_argument("--count", type=int, default=200)
    parser.add_argument("--seed", type=int, default=20261129)
    parser.add_argument("--split", default="train")
    parser.add_argument("--out", type=Path, default=Path("data/cases/pilot.jsonl"))
    parser.add_argument(
        "--images",
        action="store_true",
        help="keep {{image:...}} slots; only for a teacher that is actually given the pictures",
    )
    parser.add_argument(
        "--slots-out", type=Path, default=Path("data/manifests/pilot-image-slots.jsonl")
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    specs = sample_requests(args.count, seed=args.seed)
    cases = build_cases(specs, split=args.split, images=args.images)
    slots = slots_for(cases)
    write_cases(args.out, cases)
    write_slots(args.slots_out, slots)

    counts = coverage(specs)
    tiers = Counter(case.tier for case in cases)
    refusals = sum(
        1 for case in cases if case.request is not None and case.request.expects_refusal
    )
    skipped = counts["total"] - len(cases)
    print(f"wrote {len(cases)} cases to {args.out}")
    print(f"  tiers: {dict(sorted(tiers.items()))}")
    print(f"  mechanisms: {counts['mechanism']}  image slots: {len(slots)}")
    print(f"  expected refusals: {refusals}")
    sizes = counts["distinct_longest_mm"]
    print(f"  objects: {counts['objects']}  distinct longest sizes: {sizes}")
    print(f"  skipped revisions: {skipped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
