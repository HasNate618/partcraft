"""Ask the teacher for the prompt bank, then refuse anything that would leak into eval.

The prompt bank is the one part of the corpus the model writes for itself, which is fine — a prompt
is not a label — but it has two failure modes worth guarding: the model returns the same idea five
times in different words, and it drifts onto prompts that are already in the eval or dev banks.

Both are refused here rather than discovered later. Overlap is checked by normalized text and by
token-set similarity, because "a cup for pens" and "a pen cup" are the same case to a model being
trained on both.

    nix develop -c uv run python scripts/build_prompt_bank.py --per-category 12
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

import httpx

CATEGORIES: dict[str, str] = {
    "everyday": "coat hangers, wall hooks, doorstops, bag clips, coasters, soap dishes, key hooks",
    "containers": "open boxes, lipped trays, pen cups, planters, funnels, drawer dividers",
    "stands": "phone stands, tablet stands, docks, monitor risers, bookends",
    "organizers": "cable combs, cable clips, cord winders, spice racks, utensil trays, caddies",
    "mechanical": "L/U/T brackets with gussets, pipe clamps, shaft collars, spacers, pulleys",
    "fasteners": "knobs, handwheels, threaded caps, threaded plugs, wing nuts, thumb screws",
    "mounts": "VESA adapters, camera mounts, DIN-rail clips, wall plates, shelf brackets",
    "enclosures": "electronics cases with standoffs and ports, battery covers, button housings",
    "ducts": "square-to-round fan adapters, hose adapters, vent deflectors, nozzle shrouds",
    "tools": "drill guides, sanding blocks, wrench holders, bit organizers, measuring jigs",
    "compliant": "cable clips that snap on, living-hinge latches, spring clips, press-fit joints",
    "kitchen": "bag clips, jar openers, spoon rests, lid holders, drip trays",
    "garden": "plant ties, pot saucers, hose splitters, trellis clips, seed trays",
    "bathroom": "soap holders, toothbrush cups, razor stands, drain covers, towel hooks",
}

SYSTEM = (
    "You write requests that a 3D-printing enthusiast would type into a CAD tool. "
    "Return exactly one request per line, nothing else — no numbering, no quotes, no commentary. "
    "Each line starts with either `casual|` for a short everyday sentence with no dimensions, "
    "or `dimensioned|` for a 35-80 word brief with explicit millimetre dimensions.\n"
    "Every request must be satisfiable as ONE connected solid: no pairs, sets, stacks, modules, "
    "separate saucers or lids, nothing removable, and no wall or web thinner than 1 mm. "
    "Ask for one object.\n\n"
    "Examples of the two styles:\n"
    "casual|My headphones keep sliding off my desk, I want a hook that clamps to the edge.\n"
    "casual|Need something to stop my phone wobbling when I watch stuff in bed.\n"
    "dimensioned|A wall-mount bracket for a 32 mm diameter curtain rod: 90 mm tall back plate with "
    "three 4.5 mm countersunk holes 60 mm apart, 45 mm standoff, 4 mm walls, print flat.\n"
    "dimensioned|Drip tray for under a 300 ml soap dispenser, 85 mm square with a 12 mm lip and a "
    "3 mm floor, rounded corners, no sharp edges."
)

WORD = re.compile(r"[a-z0-9]+")


def tokens(text: str) -> set[str]:
    return set(WORD.findall(text.lower()))


def similar(a: str, b: str, threshold: float = 0.8) -> bool:
    """Token-set Jaccard: cheap, and it catches the paraphrase a model produces most often."""
    left, right = tokens(a), tokens(b)
    if not left or not right:
        return False
    return len(left & right) / len(left | right) >= threshold


def normalize(text: str) -> str:
    return " ".join(WORD.findall(text.lower()))


def parse_lines(text: str) -> list[tuple[str, str]]:
    """Pull `style|prompt` lines out of whatever shape the reply took."""
    found: list[tuple[str, str]] = []
    for raw in (text or "").splitlines():
        line = raw.strip().lstrip("-*0123456789. \t")
        if "|" not in line:
            continue
        style, _, prompt = line.partition("|")
        style = style.strip().lower()
        prompt = prompt.strip().strip('"').strip()
        if style in ("casual", "dimensioned") and 4 <= len(prompt.split()) <= 90:
            found.append((style, prompt))
    return found


MAX_MM = 245.0
# Counting things inside one part is fine ("two countersunk holes"); asking for a second object is
# not. The distinction is assembly language, not numerals.
MULTI = re.compile(
    r"\b(pair of|pairs of|set of|sets of|"
    r"separate (?:\w+ )?(?:lid|cup|reservoir|tray|grate|disc|module|base)|"
    r"removable (?:\w+ )?(?:lid|grate|tray|disc|insert|panel)|"
    r"(?:sliding|swivel|twist|screw-on|screw on|hinged|snap-on|slip-on) (?:lid|cover|cap)|"
    r"separate saucer|stackable|nesting|modules?|snap-together|with a lid|"
    r"lid and (?:body|base)|two parts|three parts|second part|plus (?:a|one) )\b",
    re.I,
)
THIN = re.compile(r"(\d+(?:\.\d+)?)\s*mm\s*(?:thick|wall|walls|web|webs)", re.I)
DIM = re.compile(r"(\d+(?:\.\d+)?)\s*mm", re.I)


def contract_violation(prompt: str, *, strict_bed: bool = False) -> str | None:
    """Why this request cannot be satisfied by one printable solid, or None.

    The generator ignores the contract roughly one time in eight, and an unsatisfiable request is
    not a hard case: the teacher builds what was asked, the gate rejects it for the bed or for being
    several parts, and the failure is then read as the teacher being weak. Measured on a 31-prompt
    trial, 2 prompts asked for more than 245 mm and 2 for multi-body sets.
    """
    if strict_bed:
        dims = [float(value) for value in DIM.findall(prompt)]
        if any(value > MAX_MM for value in dims):
            return "over_bed"
    for value in THIN.findall(prompt):
        if float(value) < 1.0:
            return "thin_wall"
    if MULTI.search(prompt):
        return "multi_body"
    return None


def ask(
    base_url: str,
    model: str,
    category: str,
    hints: str,
    count: int,
    api_key: str | None,
    reasoning_effort: str | None = None,
) -> list[tuple[str, str]]:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {
                "role": "user",
                "content": (
                    f"Write {count} different requests in the '{category}' family "
                    f"({hints}). About half `casual|` and half `dimensioned|`. "
                    "Make them genuinely different objects, not the same object with new numbers."
                ),
            },
        ],
        "max_tokens": 4000,
        "temperature": 0.9,
    }
    # Bifrost and Vultr both honour this one; `chat_template_kwargs.enable_thinking` and
    # `thinking.type` are silently ignored there and still spend 120+ reasoning tokens per call.
    if reasoning_effort:
        payload["reasoning_effort"] = reasoning_effort
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    reply = httpx.post(
        f"{base_url.rstrip('/')}/chat/completions", json=payload, headers=headers, timeout=600
    )
    if reply.status_code >= 400:
        print(f"  {category}: HTTP {reply.status_code} {reply.text[:200]}", file=sys.stderr)
        return []
    message = (reply.json().get("choices") or [{}])[0].get("message") or {}
    return parse_lines(message.get("content") or "")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:11434/v1")
    parser.add_argument("--model", default="qwen4-35b-a3b")
    parser.add_argument("--per-category", type=int, default=12)
    parser.add_argument("--out", type=Path, default=Path("data/cases/v2_bank.jsonl"))
    parser.add_argument("--rounds", type=int, default=2, help="ask each category this many times")
    parser.add_argument(
        "--reasoning-effort",
        default=None,
        help="'none' stops the reasoning models thinking, which they otherwise do on every call",
    )
    parser.add_argument(
        "--strict-bed",
        action="store_true",
        help="also refuse prompts whose stated dimensions exceed the print bed",
    )
    parser.add_argument(
        "--lint",
        type=Path,
        default=None,
        help="report contract violations in an existing case file instead of generating",
    )
    parser.add_argument(
        "--held-out",
        type=Path,
        action="append",
        default=None,
        help="case file whose prompts must not appear in the bank (repeatable)",
    )
    args = parser.parse_args(argv)

    if args.lint:
        rows = [json.loads(line) for line in Path(args.lint).read_text().splitlines()
                if line.strip()]
        bad = [(row.get("case_id"),
                contract_violation(row.get("prompt", ""), strict_bed=args.strict_bed),
                row.get("prompt"))
               for row in rows]
        bad = [item for item in bad if item[1]]
        for case_id, reason, prompt in bad:
            print(f"{case_id}  {reason:<10} {prompt[:96]}")
        print(f"\n{len(bad)}/{len(rows)} outside the contract in {args.lint}")
        return 0

    held: list[str] = []
    for path in args.held_out or [Path("data/cases/eval.jsonl"), Path("data/cases/dev.jsonl")]:
        if Path(path).is_file():
            held += [json.loads(line)["prompt"] for line in Path(path).read_text().splitlines()
                     if line.strip()]

    kept: list[dict] = []
    seen: list[str] = list(held)
    skipped: Counter = Counter()

    for category, hints in CATEGORIES.items():
        for _ in range(max(1, args.rounds)):
            for style, prompt in ask(args.base_url, args.model, category, hints,
                                     args.per_category, None, args.reasoning_effort):
                if any(normalize(prompt) == normalize(other) for other in seen):
                    skipped["duplicate"] += 1
                    continue
                if any(similar(prompt, other) for other in seen):
                    skipped["near_duplicate_or_held_out"] += 1
                    continue
                violation = contract_violation(prompt, strict_bed=args.strict_bed)
                if violation:
                    skipped[violation] += 1
                    continue
                seen.append(prompt)
                kept.append(
                    {
                        "case_id": f"v2-{len(kept) + 1:04d}",
                        "category": category,
                        "prompt_style": style,
                        "prompt": prompt,
                    }
                )
        print(f"{category:<14} {len(kept)} kept so far", file=sys.stderr)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w") as handle:
        for row in kept:
            handle.write(json.dumps(row) + "\n")

    styles = Counter(row["prompt_style"] for row in kept)
    dimensioned = styles.get("dimensioned", 0)
    print(f"\n{len(kept)} prompts -> {args.out}")
    print(f"  styles: {dict(styles)}  "
          f"(open-ended, no dimensions: {styles.get('casual', 0) / max(1, len(kept)):.0%})")
    if dimensioned and styles.get("casual", 0) / max(1, len(kept)) < 0.35:
        print("  note: fewer than 35% open-ended; the spec asks for roughly half")
    print(f"  skipped: {dict(skipped)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
