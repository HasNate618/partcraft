"""Write a sampled set of request specifications, and report what they cover.

    uv run python scripts/sample_requests.py --count 200 --seed 20261129 \
        --out data/briefs/requests.jsonl

The output is specifications, not prose: `object`, `action`, `target`, `specificity`,
`mechanism`, `constraints`, `flavour` and `slot_kind`. Wording comes from the teacher in a
separate step, so the sample stays reviewable and the coverage stays countable.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from partcraft.requests import coverage, sample_requests


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="sample_requests")
    parser.add_argument("--count", type=int, default=200)
    parser.add_argument("--seed", type=int, default=20261129)
    parser.add_argument("--out", type=Path, default=None)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    specs = sample_requests(args.count, args.seed)
    counts = coverage(specs)
    print(json.dumps(counts, indent=2))
    for spec in specs[:10]:
        mechanism = "" if spec.mechanism == "none" else f" [{spec.mechanism}]"
        if spec.requirement:
            mechanism += f" ({spec.requirement})"
        image = "" if spec.slot_kind is None else f" (image: {spec.slot_kind})"
        size = (
            "x".join(str(value) for value in spec.dimensions)
            if spec.dimensions
            else f"~{spec.rough_size} mm"
            if spec.rough_size
            else spec.size_class
        )
        assembly = "" if spec.assembly == "single" else f" [{spec.assembly}]"
        revision = " [revision]" if spec.revision else ""
        print(
            f"  {spec.object} · {spec.action} {spec.target} · {spec.specificity} {size}"
            f"{mechanism}{assembly}{image}{revision} · {'; '.join(spec.constraints)}"
        )
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(
            "".join(json.dumps(asdict(spec), sort_keys=True) + "\n" for spec in specs)
        )
        print(f"wrote {len(specs)} specifications to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
