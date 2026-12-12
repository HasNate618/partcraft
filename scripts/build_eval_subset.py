"""Freeze a stratified subset of the eval-v3 bank for paired arm comparisons.

Stage-2 work compares several arms (base, epoch2, stage2) on the *same* cases,
so the subset must be a fixed file committed to the repo, never a --limit
prefix (which takes whole categories in file order). Stratification is by
(category, prompt_style) with largest-remainder allocation, so a 50-case
subset keeps the 150 bank's category/style mix instead of over-weighting
whichever categories happen to sort first.

Usage:
    python scripts/build_eval_subset.py --count 50 --seed 20261212
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from collections import defaultdict
from pathlib import Path


def largest_remainder(total: int, weights: dict) -> dict:
    """Split ``total`` across strata in proportion to ``weights`` (exact sum)."""
    if total < 0:
        raise ValueError("total must be non-negative")
    pool = sum(weights.values())
    if pool == 0:
        return {key: 0 for key in weights}
    if total > pool:
        raise ValueError(f"cannot draw {total} from {pool} weighted items")
    quotas = {key: total * weight / pool for key, weight in weights.items()}
    taken = {key: int(quota) for key, quota in quotas.items()}
    leftover = total - sum(taken.values())
    ranked = sorted(
        quotas, key=lambda key: (-(quotas[key] - taken[key]), -weights[key], str(key))
    )
    for key in ranked[:leftover]:
        taken[key] += 1
    return taken


def _stratum_seed(seed: int, key) -> int:
    digest = hashlib.sha256(f"{seed}:{key!r}".encode()).hexdigest()
    return int(digest[:8], 16)


def stratified_subset(rows: list[dict], count: int, *, seed: int = 0) -> list[dict]:
    """Proportional (category, prompt_style) sample, seeded and case_id-sorted."""
    if count > len(rows):
        raise ValueError(f"cannot draw {count} cases from a bank of {len(rows)}")
    strata: dict = defaultdict(list)
    for row in rows:
        strata[(row.get("category"), row.get("prompt_style"))].append(row)
    allocation = largest_remainder(count, {key: len(v) for key, v in strata.items()})
    picked: list[dict] = []
    for key, members in strata.items():
        shuffled = list(members)
        random.Random(_stratum_seed(seed, key)).shuffle(shuffled)
        picked.extend(shuffled[: allocation[key]])
    return sorted(picked, key=lambda row: row["case_id"])


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", default="data/cases/eval-v3/cases-150.jsonl")
    parser.add_argument("--count", type=int, default=50)
    parser.add_argument("--seed", type=int, default=20261212)
    parser.add_argument(
        "--out", default=None, help="defaults to cases-<count>.jsonl beside --cases"
    )
    args = parser.parse_args(argv)

    rows = [json.loads(line) for line in Path(args.cases).read_text().splitlines() if line.strip()]
    subset = stratified_subset(rows, args.count, seed=args.seed)
    out = Path(args.out) if args.out else Path(args.cases).with_name(f"cases-{args.count}.jsonl")
    payload = "".join(json.dumps(row, sort_keys=True) + "\n" for row in subset)
    out.write_text(payload)

    strata: dict = defaultdict(int)
    for row in subset:
        strata[f"{row.get('category')}/{row.get('prompt_style')}"] += 1
    manifest = {
        "source": args.cases,
        "source_cases": len(rows),
        "count": len(subset),
        "seed": args.seed,
        "sha256": hashlib.sha256(payload.encode()).hexdigest(),
        "strata": dict(sorted(strata.items())),
    }
    manifest_path = out.with_name(f"cases-{args.count}.manifest.json")
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"wrote {len(subset)} cases -> {out} (sha256 {manifest['sha256'][:12]}...)")
    print(f"manifest -> {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
