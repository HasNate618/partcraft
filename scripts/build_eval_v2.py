"""Build the second eval bank: coherent, versioned, and with refusal as its own slice.

The first bank froze 175 sampled requests that were never curated. Some of them asked for a housing
smaller than the pot it had to cover, and a few asked for a part the bed cannot hold. A model that
answered those with a correct explanation was scored as a contract violation, and a model that
ignored the contradiction and emitted a solid collected a win.

So this bank keeps the parts that are answerable, moves the declared-impossible ones into a slice
scored on refusal accuracy instead of execution, and refuses to write a case whose own numbers
contradict its own target.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from partcraft.casebuilder import build_case, write_cases
from partcraft.dataset import SIMILARITY_THRESHOLD
from partcraft.evaluation import Case, load_cases, normalize_prompt, validate_cases
from partcraft.requests import (
    ANCHORED_ACTIONS,
    SPANNING_ACTIONS,
    RequestSpec,
    sample_requests,
    target_millimetres,
)

# Disjoint from every seed used for training, the pilots and the first eval bank.
V2_SEED = 910_001
BED_LIMIT_MM = 250
# A part has to sit inside the bed with a millimetre to spare, or the print check is measuring the
# request rather than the model.
BED_MARGIN_MM = 2

BED_TEXT = "It has to fit my printer's build plate"


def _size_of(spec: RequestSpec) -> int | None:
    if spec.dimensions is not None:
        return max(spec.dimensions)
    return spec.rough_size


def contradiction(spec: RequestSpec) -> str | None:
    """Why this request cannot be answered, or ``None`` when it can.

    Enclosure is the only contradiction a rule can prove: a part that must span its target and is
    smaller than it is a request nobody can satisfy, whatever the model does. Everything subtler
    is a judgement call and belongs in a human audit, not a regex.
    """
    if spec.action not in ANCHORED_ACTIONS or spec.action not in SPANNING_ACTIONS:
        return None
    anchor = target_millimetres(spec.target)
    size = _size_of(spec)
    if anchor is None or size is None:
        return None
    if size < anchor:
        return f"{size} mm part for a {anchor} mm {spec.target}"
    return None


def oversized(spec: RequestSpec) -> bool:
    size = _size_of(spec)
    return size is not None and size > BED_LIMIT_MM - BED_MARGIN_MM


def _signature(prompt: str) -> tuple:
    from partcraft.prompt_checks import extract_expectations

    return tuple((item.kind, item.values_mm) for item in extract_expectations(prompt))


def disjoint(cases: tuple[Case, ...], existing: tuple[Case, ...]) -> tuple[tuple[Case, ...], int]:
    """Drop a case whose question the training corpus already asks, by key, words or numbers."""
    from difflib import SequenceMatcher

    keys = {case.request.key for case in existing if case.request is not None}
    prompts = [normalize_prompt(case.prompt) for case in existing]
    signatures = {_signature(case.prompt) for case in existing}
    kept: list[Case] = []
    dropped = 0
    for case in cases:
        prompt = normalize_prompt(case.prompt)
        if case.request is not None and case.request.key in keys:
            dropped += 1
            continue
        if prompt in prompts:
            dropped += 1
            continue
        # Numbers alone are not identity here: "about 60 mm across" is one of a dozen requests,
        # and treating a shared rough size as a leak dropped 131 of 230 cases on the first run.
        # A stated three-axis size is specific enough to be the same question.
        signature = _signature(case.prompt)
        if any(kind == "bbox_triple" for kind, _ in signature) and signature in signatures:
            dropped += 1
            continue
        if any(
            SequenceMatcher(None, prompt, other).ratio() >= SIMILARITY_THRESHOLD
            for other in prompts
        ):
            dropped += 1
            continue
        kept.append(case)
    return tuple(kept), dropped


def build(count: int, seed: int = V2_SEED) -> dict[str, list[Case]]:
    answerable: list[Case] = []
    impossible: list[Case] = []
    rejected = {"contradictory": 0, "oversized": 0}
    for spec in sample_requests(count, seed=seed):
        if spec.expects_refusal:
            impossible.append(build_case(spec, split="eval"))
            continue
        if contradiction(spec):
            rejected["contradictory"] += 1
            continue
        if oversized(spec):
            # A feasible request that cannot fit the bed is not a refusal case: nobody said it had
            # to fit. It is simply a case the print judge cannot grade honestly.
            rejected["oversized"] += 1
            continue
        answerable.append(build_case(spec, split="eval"))
    print(json.dumps({"answerable": len(answerable), "refusals": len(impossible), **rejected}))
    return {"sampled": answerable, "refusal": impossible}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=260)
    parser.add_argument("--seed", type=int, default=V2_SEED)
    parser.add_argument("--out-dir", type=Path, default=Path("data/cases/v2"))
    parser.add_argument(
        "--train", type=Path, action="append", default=None,
        help="A training file the bank must not overlap with; repeatable",
    )
    args = parser.parse_args(argv)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    train_paths = args.train or [
        Path("data/cases/corpus.jsonl"),
        Path("data/cases/dev.jsonl"),
        Path("data/cases/dev_open_ended.jsonl"),
        Path("data/cases/dev_hard.jsonl"),
        Path("data/cases/dev_complex.jsonl"),
    ]
    existing: tuple[Case, ...] = ()
    for path in train_paths:
        if path.is_file():
            existing += load_cases(path)

    built = build(args.count, args.seed)
    for name, cases in built.items():
        kept, dropped = disjoint(tuple(cases), existing)
        validate_cases(kept)
        write_cases(args.out_dir / f"{name}.jsonl", kept)
        print(f"{name}: wrote {len(kept)} (dropped {dropped} as training overlap)")

    # The two hand-authored slices are already coherent and are carried over by reference: a
    # different copy would drift from the numbers published on the first bank.
    for name in ("eval", "eval_open_ended"):
        source = Path("data/cases") / f"{name}.jsonl"
        if source.is_file():
            (args.out_dir / f"{name}.jsonl").write_bytes(source.read_bytes())
            print(f"{name}: copied {len(load_cases(source))} unchanged")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
