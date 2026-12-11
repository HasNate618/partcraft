"""Build a fresh held-out eval bank in the corpus's own prompt distribution.

Two things were wrong with simply reusing eval-v2.

eval-v2 was rendered from `RequestSpec` templates, so 49% of it reads
"I need a X. It should be about... Keep in mind:" -- a format that appears **zero** times in the
training corpus. Scoring on it measures format shift, not capability.

Rewording those templates does not fix it either. The corpus prompts were not templated in the first
place: `scripts/build_prompt_bank.py` asks the teacher to write them from a category and a hint
list, which is why they read as natural speech, never name a material, and never say "3D-printable".
A rewrite keeps the template's semantic skeleton and only re-skins the sentence.

So this script reuses that generator -- the same `SYSTEM` prompt, the same `CATEGORIES`, the same
`casual|`/`dimensioned|` split, the same contract lint -- with a held-out list that includes the
entire training corpus plus eval-v2. A prompt that collides with anything already used is dropped,
so the bank is disjoint by text, not by id.

Output matches eval-v2's shape (`case_id` + `prompt`) so `run_arm.py` consumes it unchanged, plus
`prompt_style`/`category` for per-style reporting.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from partcraft.evaluation import normalize_prompt
from scripts.build_prompt_bank import CATEGORIES, ask, contract_violation, similar

# Words that never appear in a corpus prompt, and would signal distribution drift if they did.
# Whole words only: substring matching rejected "back plate" for containing "pla" -- the most
# common noun in the bank -- and missed "3D-printable" entirely.
FORBIDDEN = re.compile(
    r"\b(PLA|PETG|ABS|TPU|ASA|Nylon|resin|filament|printer|3D[- ]?print(?:able|ed|ing)?)\b",
    re.IGNORECASE,
)


def subscription_key(label: str = "partcraft-curation") -> str:
    """The Vultr inference key, read through the CLI so it never lands in a file."""
    raw = subprocess.run(
        ["vultr", "inference", "list", "-o", "json"],
        capture_output=True, text=True, timeout=60, check=True,
    ).stdout
    for entry in json.loads(raw)["subscriptions"]:
        if entry.get("label") == label:
            return str(entry["api_key"])
    raise SystemExit(f"no Vultr inference subscription labelled {label!r}")


def mentions_material(prompt: str) -> bool:
    return bool(FORBIDDEN.search(prompt))


@dataclass
class Gate:
    """The reasons a candidate prompt is refused, counted so a thin bank is explainable."""

    counts: Counter
    prompts: list[str]

    def accept(self, prompt: str, *, strict_bed: bool) -> bool:
        cleaned = prompt.strip().strip('"')
        if not cleaned:
            self.counts["empty"] += 1
            return False
        if mentions_material(cleaned):
            self.counts["material"] += 1
            return False
        if any(normalize_prompt(cleaned) == normalize_prompt(seen) for seen in self.prompts):
            self.counts["duplicate"] += 1
            return False
        if any(similar(cleaned, seen) for seen in self.prompts):
            self.counts["near_duplicate_or_held_out"] += 1
            return False
        violation = contract_violation(cleaned, strict_bed=strict_bed)
        if violation:
            self.counts[violation] += 1
            return False
        self.prompts.append(cleaned)
        return True


def held_out_prompts(paths: list[Path]) -> list[str]:
    prompts: list[str] = []
    for path in paths:
        if not path.is_file():
            continue
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            prompt = row.get("prompt")
            if not prompt and row.get("messages"):
                prompt = next(
                    (
                        message.get("content", "")
                        for message in row["messages"]
                        if message.get("role") == "user"
                    ),
                    None,
                )
            if prompt:
                prompts.append(prompt)
    return prompts


def build(
    *,
    base_url: str,
    model: str,
    api_key: str,
    target: int,
    per_category: int,
    rounds: int,
    held_out: list[str],
    strict_bed: bool,
    reasoning_effort: str | None = None,
) -> tuple[list[dict], Counter]:
    gate = Gate(counts=Counter(), prompts=list(held_out))
    kept: list[dict] = []
    for category, hints in CATEGORIES.items():
        if len(kept) >= target:
            break
        for _ in range(max(1, rounds)):
            for style, prompt in ask(
                base_url, model, category, hints, per_category, api_key, reasoning_effort
            ):
                if not gate.accept(prompt, strict_bed=strict_bed):
                    continue
                kept.append(
                    {
                        "case_id": f"heldout3-{len(kept) + 1:04d}",
                        "prompt": prompt.strip(),
                        "prompt_style": style,
                        "category": category,
                    }
                )
        print(f"{category:<12} {len(kept)} kept", file=sys.stderr, flush=True)
    return kept, gate.counts


def stratified_subset(
    rows: list[dict], count: int, *, seed: int = 0
) -> list[dict]:
    """A deterministic slice of the bank, balanced over prompt style.

    `casual` and `dimensioned` are different tests: a short problem statement leaves the model to
    choose every dimension, a colon-spec hands it the numbers. A subset that drifts to one style
    measures one of them and reports it as the whole.

    Largest-remainder allocation proportional to each style's share, then a seeded shuffle within
    the style and a case_id sort, so the same seed always yields the same file.
    """
    if count >= len(rows):
        return list(rows)
    import random

    by_style: dict[str, list[dict]] = {}
    for row in rows:
        by_style.setdefault(str(row.get("prompt_style") or "unknown"), []).append(row)

    total = len(rows)
    quotas = {style: count * len(group) / total for style, group in by_style.items()}
    taken = {style: int(quota) for style, quota in quotas.items()}
    remainder = count - sum(taken.values())
    # Give the leftover seats to the styles with the largest fractional part.
    for style in sorted(quotas, key=lambda s: quotas[s] - taken[s], reverse=True)[:remainder]:
        taken[style] += 1

    rng = random.Random(seed)
    picked: list[dict] = []
    for style, group in by_style.items():
        shuffled = list(group)
        rng.shuffle(shuffled)
        picked.extend(shuffled[: taken[style]])
    return sorted(picked, key=lambda row: row["case_id"])


def to_case(row: dict) -> dict:
    """A prompt-bank row as a frozen-bank case row, which is what the runners load.

    ``run_arm.py`` and ``compare_arms.py`` both read through ``load_cases``, which requires the
    full bank shape. These prompts have no PartSpec -- nobody authored one, and inventing
    dimensions to check against would fake a geometry score -- so they are ``open_ended`` with
    ``spec: None``, the same shape as eval-v2's open slice. Scoring then reports execution and
    print-readiness, with geometry honestly unscored rather than passing against a spec nobody
    wrote. ``prompt_style``/``category`` ride along for per-slice reporting; the loader ignores
    keys it does not know.
    """
    return {
        "case_id": row["case_id"],
        "split": "eval",
        "tier": 2,
        "family": "open_ended",
        "assertable": False,
        "spec": None,
        "prompt": row["prompt"],
        "prompt_style": row.get("prompt_style"),
        "category": row.get("category"),
    }


def _write_jsonl(path: Path, rows: list[dict]) -> str:
    payload = "".join(json.dumps(row) + "\n" for row in rows)
    path.write_text(payload)
    return hashlib.sha256(payload.encode()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=int, default=220, help="prompts to keep")
    parser.add_argument("--per-category", type=int, default=12)
    parser.add_argument("--rounds", type=int, default=1)
    parser.add_argument("--out-dir", type=Path, default=Path("data/cases/eval-v3"))
    parser.add_argument(
        "--base-url", default="https://api.vultrinference.com/v1", help="OpenAI-compatible root"
    )
    parser.add_argument("--model", default="deepseek-v4.1-flash-1017:free")
    parser.add_argument("--reasoning-effort", default=None)
    parser.add_argument(
        "--subset",
        type=int,
        default=None,
        help="also write a stratified prompts-<N>.jsonl of this size, from an existing bank",
    )
    parser.add_argument("--subset-seed", type=int, default=0)
    parser.add_argument("--strict-bed", action="store_true", default=True)
    parser.add_argument(
        "--held-out",
        type=Path,
        action="append",
        default=None,
        help="file whose prompts must not appear (repeatable); defaults to corpus + eval-v2",
    )
    arguments = parser.parse_args(argv)

    paths = arguments.held_out or [
        Path("data/sft/corpus-v2-clean.jsonl"),
        Path("data/cases/eval-v2/prompts.jsonl"),
        Path("data/cases/eval.jsonl"),
        Path("data/cases/dev.jsonl"),
    ]
    held = held_out_prompts(paths)
    print(f"held-out prompts: {len(held)} from {len(paths)} files", file=sys.stderr)

    kept, gate_counts = build(
        base_url=arguments.base_url,
        model=arguments.model,
        api_key=subscription_key(),
        target=arguments.target,
        per_category=arguments.per_category,
        rounds=arguments.rounds,
        held_out=held,
        strict_bed=arguments.strict_bed,
        reasoning_effort=arguments.reasoning_effort,
    )

    arguments.out_dir.mkdir(parents=True, exist_ok=True)
    prompts_sha = _write_jsonl(arguments.out_dir / "prompts.jsonl", kept)
    cases_sha = _write_jsonl(arguments.out_dir / "cases.jsonl", [to_case(r) for r in kept])
    styles = Counter(row["prompt_style"] for row in kept)
    manifest = {
        "bank": "eval-v3",
        # The point of this bank: the same generator the corpus used, run with a held-out list.
        "generator": "scripts/build_prompt_bank.py",
        "model": arguments.model,
        "endpoint": arguments.base_url,
        "cases": len(kept),
        "styles": dict(styles),
        "refused": dict(gate_counts),
        "held_out_prompts": len(held),
        "prompts_sha256": prompts_sha,
        "cases_file": "cases.jsonl",
        "cases_sha256": cases_sha,
    }
    if arguments.subset:
        subset = stratified_subset(kept, arguments.subset, seed=arguments.subset_seed)
        name = f"prompts-{arguments.subset}.jsonl"
        cases_name = f"cases-{arguments.subset}.jsonl"
        manifest["subset"] = {
            "file": name,
            "cases_file": cases_name,
            "cases": len(subset),
            "seed": arguments.subset_seed,
            "styles": dict(Counter(r["prompt_style"] for r in subset)),
            "categories": len({r["category"] for r in subset}),
            "sha256": _write_jsonl(arguments.out_dir / name, subset),
            "cases_sha256": _write_jsonl(
                arguments.out_dir / cases_name, [to_case(r) for r in subset]
            ),
        }
    (arguments.out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))
    return 0 if kept else 1


if __name__ == "__main__":
    raise SystemExit(main())
