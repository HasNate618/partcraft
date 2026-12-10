"""Build the frozen open-ended eval bank from the sampler, disjoint from the training corpus.

The hand-authored bank has 60 cases and only 12 of them open-ended, which is the class the curated
corpus trains on. Measuring a fine-tune's delta on 12 cases is measuring noise. This builds a larger
sampled bank from a seed the sampler never uses for training, and refuses to write it if any prompt
collides with the training corpus — by wording, by numbers, or by near-duplicate text.

A sampled eval case is not weaker than an authored one for this purpose: the verdict here is the
kernel and the slicer, not a hand-written expected answer, so the case only has to ask a question
nobody trained on.
"""

from __future__ import annotations

import argparse
from difflib import SequenceMatcher
from pathlib import Path

from partcraft.casebuilder import build_cases, write_cases
from partcraft.dataset import SIMILARITY_THRESHOLD
from partcraft.evaluation import (
    Case,
    load_cases,
    normalize_prompt,
    validate_cases,
)
from partcraft.requests import sample_requests

# Disjoint from every sampling seed used for training or the pilots: a seed is a corpus, and the
# eval bank has to come from one nobody trains on.
EVAL_SEED = 900_001


def remove_leaks(
    new: tuple[Case, ...], existing: tuple[Case, ...]
) -> tuple[tuple[Case, ...], tuple[Case, ...]]:
    """Split the bank into cases nobody trained on, and the ones a training case already asks.

    Three tests, in increasing cost. The same request key is the same question; the same normalized
    prompt is the same words; and 0.92 similarity is the same request rephrased. A sampled bank is
    drawn from the same vocabulary as the corpus, so collisions are expected rather than alarming —
    the answer is to drop those cases and report how many, not to refuse to build a bank.
    """
    keys = {case.request.key for case in existing if case.request is not None}
    prompts = [normalize_prompt(case.prompt) for case in existing]
    kept: list[Case] = []
    dropped: list[Case] = []
    for case in new:
        prompt = normalize_prompt(case.prompt)
        if case.request is not None and case.request.key in keys:
            dropped.append(case)
            continue
        if prompt in prompts:
            dropped.append(case)
            continue
        if any(
            SequenceMatcher(None, prompt, other).ratio() >= SIMILARITY_THRESHOLD
            for other in prompts
        ):
            dropped.append(case)
            continue
        kept.append(case)
    return tuple(kept), tuple(dropped)


def build(count: int, seed: int = EVAL_SEED) -> tuple[Case, ...]:
    """Sampled eval cases: every one a real request, none of them seen in training."""
    return tuple(
        build_cases(sample_requests(count, seed=seed), split="eval", images=False)
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=180)
    parser.add_argument("--seed", type=int, default=EVAL_SEED)
    parser.add_argument("--out", type=Path, default=Path("data/cases/eval_sampled.jsonl"))
    parser.add_argument(
        "--train",
        type=Path,
        action="append",
        default=None,
        help="A training case file the bank must not overlap with; repeatable",
    )
    args = parser.parse_args(argv)

    # The corpus that is actually trained, not Run 1's 200-row pilot bank. Gating against the wrong
    # data passes, which is worse than failing.
    train_paths = args.train or [
        Path("data/sft/corpus-v2-clean.jsonl"),
        Path("data/sft/corpus-v2.jsonl"),
    ]
    existing: tuple[Case, ...] = ()
    for path in train_paths:
        if path.is_file():
            existing += load_cases(path)
    cases, dropped = remove_leaks(build(args.count, args.seed), existing)
    if existing and len(dropped) > 0.2 * (len(cases) + len(dropped)):
        raise SystemExit(
            f"refusing to write: {len(dropped)} of {len(cases) + len(dropped)} sampled cases "
            "collide with the training corpus, which means the seeds are not disjoint"
        )
    validate_cases(cases)
    write_cases(args.out, cases)

    print(f"wrote {len(cases)} eval cases to {args.out}")
    print(
        f"  checked against {len(existing)} training cases, "
        f"dropped {len(dropped)} collisions"
    )
    print(f"  tiers: {_counts(case.tier for case in cases)}")
    mechanisms = sum(
        1 for case in cases if case.request and case.request.mechanism != "none"
    )
    print(f"  mechanisms: {mechanisms}")
    print(f"  two-turn: {sum(1 for case in cases if case.followup)}")
    refusals = sum(
        1 for case in cases if case.request and case.request.expects_refusal
    )
    print(f"  expected refusals: {refusals}")
    return 0


def _counts(values) -> dict:
    counts: dict[int, int] = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return dict(sorted(counts.items()))


if __name__ == "__main__":
    raise SystemExit(main())
