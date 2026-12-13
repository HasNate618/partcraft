"""Regenerate docs/assets/failures.png (the README failure-composition chart).

Counts come from the committed arm records (results/arms/base-q8 and
tuned-q8, per-case attempts.jsonl), grouped by execution error code@stage.
IBM Plex Sans matches the hero and the frontend; fonts come from
--font-dir when present, else are downloaded from the Fontsource CDN into
a cache directory (same scheme as scripts/make_hero.py).

Pillow is not a project dependency; run it ad hoc:

    uv run --with pillow python scripts/make_charts.py

Regenerating with the same arm records and fonts reproduces the committed
chart byte-for-byte.
"""
from __future__ import annotations

import argparse
import json
import urllib.request
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

S = 2
FONT_URLS = {
    "plex-400-normal.ttf": "https://cdn.jsdelivr.net/fontsource/fonts/"
    "ibm-plex-sans@latest/latin-400-normal.ttf",
    "plex-600-normal.ttf": "https://cdn.jsdelivr.net/fontsource/fonts/"
    "ibm-plex-sans@latest/latin-600-normal.ttf",
}
FONT_DIR: Path | None = None
INK = (15, 23, 42)
BODY = (51, 65, 85)
MUTED = (100, 116, 139)
HAIR = (226, 232, 240)
EXEC = (52, 211, 153)          # it ran
RAMP = [                        # failures, in the order they happen
    ("api_hallucination@execute", "invents an API", (229, 57, 53)),
    ("contract_violation@execute", "misuses a real API", (244, 114, 112)),
    ("kernel_exception@execute", "kernel refuses it", (248, 160, 158)),
    ("invalid_solid@measure", "no valid solid", (251, 205, 207)),
]
OTHER_C = (203, 213, 225)
KNOWN = {k for k, _, _ in RAMP}


def font(size, weight="400"):
    weight = weight if weight in {"400", "600", "700"} else "400"
    return ImageFont.truetype(str(FONT_DIR / f"plex-{weight}-normal.ttf"), int(size * S))


def load(arm: str, root: Path):
    out = {}
    for d in sorted((root / arm / "runs").iterdir()):
        att = d / "attempts.jsonl"
        if att.is_file():
            out[d.name] = json.loads(att.read_text().strip().splitlines()[-1])
        else:
            out[d.name] = None
    return out


def composition(rows):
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


def resolve_fonts(font_dir: Path | None, cache_dir: Path) -> Path:
    """Directory holding the two IBM Plex Sans weights, downloading when needed."""
    directory = font_dir or cache_dir
    for name, url in FONT_URLS.items():
        path = directory / name
        if font_dir is None and not path.exists():
            cache_dir.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(url, path)
    return directory


def chart(path, root: Path):
    total = 150
    arms = [("Qwen3.5-4B (base)", composition(load("base-q8", root))),
            ("PartCraft v2 (epoch 2)", composition(load("tuned-q8", root)))]
    order = [("executes", EXEC)] + [(k, c) for k, _, c in RAMP] + [("other", OTHER_C)]

    W, H = 1450, 560
    canvas = Image.new("RGB", (W * S, H * S), "white")
    d = ImageDraw.Draw(canvas)
    d.text((70 * S, 54 * S), "Where the failures went", font=font(33, "600"), fill=INK)
    d.text((70 * S, 104 * S), "150 frozen held-out cases, one attempt each. "
                              "Green is the part that ran.",
           font=font(19), fill=MUTED)

    left, bar_w = 330, 1040
    bar_h, pitch = 84, 150
    for i, (name, counts) in enumerate(arms):
        y = 200 + i * pitch
        d.text((70 * S, (y + 20) * S), name, font=font(21, "600"), fill=INK)
        d.text((70 * S, (y + 50) * S), f"{total - counts['executes']} of {total} fail",
               font=font(18), fill=MUTED)

        strip = Image.new("RGB", (bar_w * S, bar_h * S), "white")
        sd = ImageDraw.Draw(strip)
        spans, x = [], 0.0
        for key, colour in order:
            value = counts.get(key, 0)
            if not value:
                continue
            w = bar_w * value / total
            sd.rectangle([x * S, 0, (x + w) * S, bar_h * S], fill=colour)
            if spans:
                sd.line([x * S, 0, x * S, bar_h * S], fill="white", width=3 * S)
            spans.append((x, w, value, colour))
            x += w
        mask = Image.new("L", strip.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, strip.size[0] - 1, strip.size[1] - 1],
                                               radius=6 * S, fill=255)
        canvas.paste(strip, (left * S, y * S), mask)

        for sx, sw, value, colour in spans:
            cx = left + sx + sw / 2
            size = 21
            while size > 11 and d.textlength(str(value), font=font(size, "600")) / S > sw - 4:
                size -= 1
            # centred on this segment's midpoint: the rounded caps only curve away at the
            # corners, so the midpoint is still the centre of the flat part a digit sits in
            d.text((cx * S, (y + bar_h / 2) * S), str(value), font=font(size, "600"),
                   fill="white" if colour == RAMP[0][2] else INK,
                   anchor="mm")

    ly = 200 + len(arms) * pitch + 6
    d.line([70 * S, (ly - 18) * S, (left + bar_w) * S, (ly - 18) * S], fill=HAIR, width=1 * S)
    x = 70
    for label, colour in [(("executes"), EXEC)] + [(lbl, c) for _, lbl, c in RAMP] + [
            ("bad reply shape / no attempt", OTHER_C)]:
        d.rounded_rectangle([x * S, ly * S, (x + 20) * S, (ly + 20) * S], radius=4 * S, fill=colour)
        d.text(((x + 30) * S, (ly - 2) * S), label, font=font(18), fill=BODY)
        x += 30 + d.textlength(label, font=font(18)) / S + 30

    box = canvas.convert("L").point(lambda v: 255 if v < 250 else 0).getbbox()
    pad = 70 * S
    final = Image.new("RGB", (box[2] - box[0] + 2 * pad, box[3] - box[1] + 2 * pad), "white")
    final.paste(canvas.crop(box), (pad, pad))
    final.save(path)
    print("wrote", path, final.size)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arms-root", type=Path, default=Path("results/arms"))
    parser.add_argument("--out", type=Path, default=Path("docs/assets/failures.png"))
    parser.add_argument("--font-dir", type=Path, help="dir holding plex-400-normal.ttf etc.")
    parser.add_argument(
        "--font-cache",
        type=Path,
        default=Path.home() / ".cache/partcraft/plex-fonts",
        help="where downloaded fonts are cached",
    )
    args = parser.parse_args()

    global FONT_DIR
    FONT_DIR = resolve_fonts(args.font_dir, args.font_cache)
    chart(str(args.out), args.arms_root)


if __name__ == "__main__":
    main()
