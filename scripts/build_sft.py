"""Write the training corpus: one manifest from curated runs, one SFT file from the manifest.

Two outputs, because they answer different questions. The manifest is the evidence: what each case
is, which bucket it landed in, what it measured. The SFT file is the training data: the transcripts,
with the assistant turns marked. Building both in one run means the count of rows can always be
traced back to a bucket and a case id.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from partcraft.dataset import build_manifest, load_rejudged
from partcraft.evaluation import load_cases
from partcraft.sft import EXCLUDED, rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, help="Curation root containing one directory per case")
    parser.add_argument("--cases", type=Path, default=None, help="The case bank, for identity")
    parser.add_argument("--manifest", type=Path, default=Path("data/manifests/corpus.jsonl"))
    parser.add_argument("--out", type=Path, default=Path("data/sft/train.jsonl"))
    parser.add_argument(
        "--rejudged",
        type=Path,
        default=None,
        help="Corrected print verdicts from scripts/rejudge_prints.py",
    )
    parser.add_argument(
        "--from-manifest",
        action="store_true",
        help="Rebuild the SFT file from an existing manifest instead of the runs",
    )
    args = parser.parse_args(argv)

    if args.from_manifest:
        records = _load_manifest(args.manifest)
    else:
        if args.runs is None:
            parser.error("--runs is required unless --from-manifest is given")
        cases = load_cases(args.cases) if args.cases is not None else None
        records = build_manifest(
            args.runs,
            args.manifest,
            cases=cases,
            rejudged=load_rejudged(args.rejudged) if args.rejudged else None,
        )

    built, skipped = rows(records)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in built), encoding="utf-8"
    )

    buckets = Counter(record.bucket for record in records)
    print(f"manifest: {len(records)} cases -> {args.manifest}")
    print(f"sft: {len(built)} rows -> {args.out}")
    print("buckets:", dict(sorted(buckets.items())))
    if skipped:
        print("excluded:", {name: skipped[name] for name in sorted(skipped)})
        for name in sorted(skipped):
            print(f"  - {name}: {EXCLUDED.get(name, 'not a training target')}")
    two_turn = sum(1 for row in built if row["turn"] == 2)
    repairs = sum(1 for row in built if len(row["messages"]) == 5 and row["turn"] == 1)
    print(f"two-turn rows: {two_turn}  repair rows: {repairs}")
    return 0


def _load_manifest(path: Path):
    from partcraft.dataset import ManifestRecord

    records = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        records.append(ManifestRecord(**json.loads(line)))
    return tuple(records)


if __name__ == "__main__":
    raise SystemExit(main())
