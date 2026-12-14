"""Regenerate docs/assets/failures.png (the README failure-composition chart).

The chart is one stacked bar per model over the 150 frozen held-out cases,
split into the part that ran and five kinds of failure. It uses the published
counts below. They are fixed on purpose: the committed base-q8 arm records are
missing 5 of the 150 runs, so recounting them locally would draw the wrong
chart. Pass --from-arms to count the arm records instead, which stops if the
records do not cover all 150 cases.

Style matches the other PartCraft figures: white background, Inter, a dark
title, a muted subtitle and green #2f9e6b for the part that ran. Inter is used
from --font if given, else from a system Inter install, else it is downloaded
from the google/fonts repository into a cache directory.

Pillow is not a project dependency; run it ad hoc:

    uv run --with pillow python scripts/make_charts.py
"""
from __future__ import annotations

import argparse
import json
import urllib.request
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

S = 2  # supersample, then downscale for antialiasing
TOTAL = 150

# Published failure composition on the 150 held-out cases, one attempt each.
PUBLISHED = {
    "base": {"executes": 4, "api_hallucination@execute": 96, "contract_violation@execute": 39,
             "kernel_exception@execute": 4, "invalid_solid@measure": 5, "other": 2},
    "tuned": {"executes": 80, "api_hallucination@execute": 5, "contract_violation@execute": 11,
              "kernel_exception@execute": 20, "invalid_solid@measure": 32, "other": 2},
}

INTER_URL = ("https://github.com/google/fonts/raw/main/ofl/inter/"
             "Inter%5Bopsz%2Cwght%5D.ttf")
SYSTEM_INTER = [
    Path("/usr/share/fonts/truetype/sand-box/google/Inter/Inter-VariableFont_opsz,wght.ttf"),
    Path("/usr/share/fonts/truetype/inter/Inter-VariableFont_opsz,wght.ttf"),
    Path("/usr/share/fonts/opentype/inter/Inter-VariableFont_opsz,wght.ttf"),
    Path.home() / ".local/share/fonts/Inter-VariableFont_opsz,wght.ttf",
    Path("/Library/Fonts/Inter-VariableFont_opsz,wght.ttf"),
]

INK = (28, 28, 28)
LABEL = (17, 17, 17)
MUTED = (92, 101, 112)
EXEC = (47, 158, 107)           # it ran
RAMP = [                        # failures, in the order they happen
    ("api_hallucination@execute", "invents an API", (196, 84, 74)),
    ("contract_violation@execute", "misuses a real API", (224, 137, 128)),
    ("kernel_exception@execute", "kernel refuses it", (239, 180, 173)),
    ("invalid_solid@measure", "no valid solid", (246, 214, 210)),
]
OTHER_C = (197, 204, 211)
KNOWN = {k for k, _, _ in RAMP}

FONT_PATH: Path | None = None


def font(size: float, weight: int = 400) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(FONT_PATH), int(round(size * S)))
    try:
        f.set_variation_by_axes([32, weight])
    except OSError:
        pass
    return f


def resolve_font(font_path: Path | None, cache_dir: Path) -> Path:
    if font_path:
        return font_path
    for p in SYSTEM_INTER:
        if p.is_file():
            return p
    cached = cache_dir / "Inter-VariableFont_opsz,wght.ttf"
    if not cached.exists():
        cache_dir.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(INTER_URL, cached)
    return cached


def load(arm: str, root: Path):
    out = {}
    for d in sorted((root / arm / "runs").iterdir()):
        att = d / "attempts.jsonl"
        if att.is_file():
            out[d.name] = json.loads(att.read_text().strip().splitlines()[-1])
        else:
            out[d.name] = None
    return out


def composition(rows) -> Counter:
    counts = Counter()
    for attempt in rows.values():
        if attempt is None:
            counts["other"] += 1
        elif attempt["execution"].get("ok"):
            counts["executes"] += 1
        else:
            err = attempt["execution"].get("error") or {}
            code = f"{err.get('code')}@{err.get('stage')}"
            counts[code if code in KNOWN else "other"] += 1
    return counts


def from_arms(root: Path) -> list[Counter]:
    out = []
    for arm in ("base-q8", "tuned-q8"):
        rows = load(arm, root)
        if len(rows) != TOTAL:
            raise SystemExit(f"{arm}: {len(rows)} runs, expected {TOTAL}; "
                             "refusing to draw a chart from incomplete records")
        out.append(composition(rows))
    return out


def luminance(c) -> float:
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def chart(path: Path, arms) -> None:
    W, H = 1800, 820
    canvas = Image.new("RGB", (W * S, H * S), "white")
    d = ImageDraw.Draw(canvas)
    d.text((80 * S, 47 * S), "Where the failures went", font=font(46), fill=INK)
    d.text((80 * S, 112 * S), "150 held-out cases, one attempt each. Green is the part that ran.",
           font=font(28), fill=MUTED)

    left, right = 430, 1720
    bar_w = right - left
    bar_h = 96
    gap = 3
    order = [("executes", EXEC)] + [(k, c) for k, _, c in RAMP] + [("other", OTHER_C)]
    names = [("Base Qwen3.5-4B", arms[0]), ("PartCraft v2", arms[1])]
    tops = [230, 450]

    for (name, counts), y in zip(names, tops, strict=False):
        d.text((80 * S, (y + 19) * S), name, font=font(27, 500), fill=LABEL)
        d.text((80 * S, (y + 59) * S), f"{TOTAL - counts['executes']} of {TOTAL} fail",
               font=font(23, 500), fill=MUTED)
        segs = [(k, c, counts.get(k, 0)) for k, c in order if counts.get(k, 0)]
        gaps = gap * (len(segs) - 1)
        avail = bar_w - gaps
        strip = Image.new("RGB", (bar_w * S, bar_h * S), "white")
        sd = ImageDraw.Draw(strip)
        spans, x = [], 0.0
        for i, (_, colour, value) in enumerate(segs):
            w = avail * value / TOTAL
            x1 = bar_w if i == len(segs) - 1 else x + w
            sd.rectangle([x * S, 0, x1 * S, bar_h * S], fill=colour)
            spans.append((x, x1, value, colour))
            x = x1 + gap
        mask = Image.new("L", strip.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, strip.size[0] - 1, strip.size[1] - 1],
                                               radius=10 * S, fill=255)
        canvas.paste(strip, (left * S, y * S), mask)

        for x0, x1, value, colour in spans:
            label = str(value)
            f = font(26, 500)
            # narrow slices (the 2s) keep their count in the legend only
            if d.textlength(label, font=f) / S > (x1 - x0) - 14:
                continue
            fill = "white" if luminance(colour) < 170 else LABEL
            d.text(((left + (x0 + x1) / 2) * S, (y + bar_h / 2) * S), label,
                   font=f, fill=fill, anchor="mm")

    ly = 680
    x = 80
    legend = [("executes", EXEC)] + [(lbl, c) for _, lbl, c in RAMP] + [
        ("bad reply shape / no attempt", OTHER_C)]
    for label, colour in legend:
        d.rounded_rectangle([x * S, ly * S, (x + 29) * S, (ly + 29) * S], radius=7 * S, fill=colour)
        d.text(((x + 41) * S, (ly + 14) * S), label, font=font(23, 500), fill=LABEL, anchor="lm")
        x += 41 + d.textlength(label, font=font(23, 500)) / S + 40

    path.parent.mkdir(parents=True, exist_ok=True)
    canvas.resize((W, H), Image.LANCZOS).save(path)
    print("wrote", path, (W, H))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arms-root", type=Path, default=Path("results/arms"))
    parser.add_argument("--from-arms", action="store_true",
                        help="count the arm records instead of using the published counts")
    parser.add_argument("--out", type=Path, default=Path("docs/assets/failures.png"))
    parser.add_argument("--font", type=Path, help="Inter variable font file")
    parser.add_argument("--font-cache", type=Path,
                        default=Path.home() / ".cache/partcraft/inter-fonts",
                        help="where a downloaded Inter is cached")
    args = parser.parse_args()

    global FONT_PATH
    FONT_PATH = resolve_font(args.font, args.font_cache)
    if args.from_arms:
        arms = from_arms(args.arms_root)
    else:
        arms = [Counter(PUBLISHED["base"]), Counter(PUBLISHED["tuned"])]
    chart(args.out, arms)


if __name__ == "__main__":
    main()
