"""Select the cases for a token-budget A/B: mechanisms, refusals, and one revision.

The three groups answer three different questions, so they are selected separately rather than
sampled from the corpus at large:

- mechanism cases are the tier-3 class where generation is hardest, so they are where a smaller
  token budget would show up first;
- impossible cases test whether the contract now permits a refusal, which the last pilot could not
  measure because the contract forbade one;
- one revision case proves the two-turn path against a real provider.
"""

from __future__ import annotations

import argparse
import random
from pathlib import Path

from partcraft.casebuilder import write_cases
from partcraft.evaluation import load_cases


def select(cases, *, mechanisms: int, refusals: int, revisions: int, seed: int = 11):
    """Pick the three groups deterministically, without overlap."""
    rng = random.Random(seed)
    ordered = sorted(cases, key=lambda case: case.case_id)

    def take(pool, count):
        chosen = rng.sample(pool, min(count, len(pool)))
        return sorted(chosen, key=lambda case: case.case_id)

    revision_pool = [case for case in ordered if case.followup]
    revision = take(revision_pool, revisions)
    taken = {case.case_id for case in revision}

    refusal_pool = [
        case
        for case in ordered
        if case.request is not None
        and case.request.expects_refusal
        and case.followup is None
        and case.case_id not in taken
    ]
    refused = take(refusal_pool, refusals)
    taken.update(case.case_id for case in refused)

    mechanism_pool = [
        case
        for case in ordered
        if case.tier == 3
        and case.followup is None
        and case.case_id not in taken
        and (case.request is None or case.request.feasible)
    ]
    mechanisms_taken = take(mechanism_pool, mechanisms)

    return tuple(mechanisms_taken + refused + revision)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=Path("data/cases/pilot.jsonl"))
    parser.add_argument("--out", type=Path, default=Path("data/cases/ab-tokens.jsonl"))
    parser.add_argument("--mechanisms", type=int, default=8)
    parser.add_argument("--refusals", type=int, default=2)
    parser.add_argument("--revisions", type=int, default=1)
    parser.add_argument("--seed", type=int, default=11)
    args = parser.parse_args(argv)

    cases = select(
        load_cases(args.cases),
        mechanisms=args.mechanisms,
        refusals=args.refusals,
        revisions=args.revisions,
        seed=args.seed,
    )
    write_cases(args.out, cases)
    print(f"wrote {len(cases)} cases to {args.out}")
    for case in cases:
        if case.followup:
            kind = "revision"
        elif case.request is not None and case.request.expects_refusal:
            kind = "refusal"
        else:
            kind = "mechanism"
        print(f"  {case.case_id} tier {case.tier} {kind}: {case.prompt[:70]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
