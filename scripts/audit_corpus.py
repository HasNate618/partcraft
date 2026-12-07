"""Audit a prompt corpus for requests that cannot be built, and say which rows to drop.

The sampler that produced most of these requests drew the part's size and its target independently,
and the full-specificity path knew that an enclosing part cannot be smaller than what it encloses
while the partial path did not. That produced training rows like "a housing that covers a 193 mm
pot. About 164 mm across." A model trained on them learns to answer contradictions confidently.

Nothing is edited in place: the audit writes a per-row verdict so a dataset release can ship the
flagged rows with the reason, and a trainer can drop them if it wants to.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

# The training manifests keep no request object, so the audit reads the rendered prompt. That is a
# weaker test than the sampler's own invariants, and it is the one available after the fact: it
# catches exactly the contradiction that was shipped, and nothing subtler.
_ENCLOSE = re.compile(
    r"\b(?:covers|seals|houses|encloses|wraps|surrounds|fits|holds|grips|clamps|retains|locates"
    r"|housing|case|cover|cap|sleeve|bracket|tray|caddy|holder|lid)"
    r"(?:\s+for)?\s+(?:a|an|the)?\s*([\d.]+)\s*(?:[x×]\s*([\d.]+)\s*)?mm",
    re.IGNORECASE,
)
_SIZE = re.compile(
    r"(?:about|roughly|around|approximately)?\s*([\d.]+)\s*mm\s+across"
    r"|([\d.]+)\s*[x×]\s*([\d.]+)\s*[x×]\s*([\d.]+)\s*mm",
    re.IGNORECASE,
)

BED_LIMIT_MM = 250


def stated_size(prompt: str) -> float | None:
    """The part's own overall size, as the prompt states it."""
    sizes: list[float] = []
    for match in _SIZE.finditer(prompt):
        values = [float(value) for value in match.groups() if value]
        if values:
            sizes.append(max(values))
    return max(sizes) if sizes else None


def part_dimensions(prompt: str) -> list[float]:
    """The part's own stated dimensions, largest first, when the prompt states a triple."""
    for match in _SIZE.finditer(prompt):
        values = [float(value) for value in match.groups() if value]
        if len(values) >= 2:
            return sorted(values, reverse=True)
    return []


def verdicts(prompt: str) -> list[str]:
    """Every reason this request cannot be built as asked, by a rule that can prove it."""
    reasons: list[str] = []
    size = stated_size(prompt)
    part = part_dimensions(prompt)
    for match in _ENCLOSE.finditer(prompt):
        target = sorted(float(value) for value in match.groups() if value)
        if size is None:
            continue
        # A flat target needs the part's two largest dimensions to clear it, not just the longest:
        # a 52 x 41 x 31 mm housing cannot hold a 90 x 60 mm board even though 52 > 41.
        if len(target) >= 2 and part and len(part) >= 2:
            if part[0] < max(target) * 0.97 or part[1] < min(target) * 0.97:
                reasons.append(
                    f"enclosing part {part[0]:g} x {part[1]:g} mm for a "
                    f"{max(target):g} x {min(target):g} mm target"
                )
                break
        elif size < max(target) * 0.97:
            reasons.append(f"enclosing part {size:g} mm for a {max(target):g} mm target")
            break
    # A large part is not a defect by itself: it can be printed in pieces. It is a contradiction
    # only when the same request also demands that it fit the printer.
    if size is not None and size > BED_LIMIT_MM and "fit my printer" in prompt.lower():
        reasons.append(f"{size:g} mm part that must fit a {BED_LIMIT_MM} mm bed")
    return reasons


def prompt_of(row: dict) -> str:
    if row.get("prompt"):
        return str(row["prompt"])
    for message in row.get("messages") or ():
        if message.get("role") == "user":
            return str(message.get("content") or "")
    return ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, nargs="+", required=True)
    parser.add_argument("--out", type=Path, default=Path("data/sft/corpus-coherence.jsonl"))
    args = parser.parse_args(argv)

    rows: list[dict] = []
    counts: dict[str, int] = {}
    for path in args.cases:
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            case = json.loads(line)
            prompt = prompt_of(case)
            reasons = verdicts(prompt)
            for reason in reasons:
                key = reason.split(" ")[0] + " " + reason.split(" ")[1]
                counts[key] = counts.get(key, 0) + 1
            if reasons:
                rows.append(
                    {
                        "case_id": case.get("case_id"),
                        "prompt": prompt,
                        "reasons": reasons,
                        "source": str(path),
                    }
                )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("".join(json.dumps(row) + "\n" for row in rows))
    print(f"flagged {len(rows)} requests -> {args.out}")
    for reason, count in sorted(counts.items(), key=lambda item: -item[1]):
        print(f"  {count:4}  {reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
