"""Regenerate docs/assets/hero-v3.png (the README hero image).

Inputs: the three case prompts from the frozen eval-v3 bank and the isometric
panel of each case's part.png render from an eval arm (default
results/arms/tuned-q8-unlim, untracked run output -- pass --runs-root for
another arm). IBM Plex Sans matches the frontend (prototypes/cad-viewer);
fonts are taken from --font-dir when present, else downloaded from the
Fontsource CDN into a cache directory.

Pillow is not a project dependency; run it ad hoc:

    uv run --with pillow python scripts/make_hero.py

Regenerating with the same arm renders and fonts reproduces the committed
hero byte-for-byte.
"""

from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

CASES = {
    "heldout3-0007": "Wall-mounted coat peg",
    "heldout3-0023": "Open desk box",
    "heldout3-0064": "Round spacer · 5 mm bolt",
}
FONT_URLS = {
    "plex-600-normal.ttf": "https://cdn.jsdelivr.net/fontsource/fonts/"
    "ibm-plex-sans@latest/latin-600-normal.ttf",
    "plex-400-italic.ttf": "https://cdn.jsdelivr.net/fontsource/fonts/"
    "ibm-plex-sans@latest/latin-400-italic.ttf",
}
S = 2  # supersample, then downscale for antialiasing


def fonts(font_dir: Path | None, cache_dir: Path) -> tuple[Path, Path]:
    """(semibold, italic) IBM Plex Sans paths, downloading when needed."""
    directory = font_dir or cache_dir
    paths = []
    for name in FONT_URLS:
        path = directory / name
        if font_dir is None and not path.exists():
            cache_dir.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(FONT_URLS[name], path)
        paths.append(path)
    return paths[0], paths[1]


def iso_crop(case_id: str, runs_root: Path) -> Image.Image:
    """The isometric (top-left) panel of a case's part.png, trimmed."""
    path = runs_root / "runs" / case_id / "runs/harness-attempt-1/part.png"
    im = Image.open(path).convert("RGB")
    w, h = im.size
    q = im.crop((0, 36, w // 2 - 4, h // 2 - 6))
    ink = q.convert("L").point(lambda v: 255 if v < 200 else 0)
    bbox = ink.getbbox()
    if bbox:
        pad = 8
        bbox = (
            max(0, bbox[0] - pad),
            max(0, bbox[1] - pad),
            min(q.width, bbox[2] + pad),
            min(q.height, bbox[3] + pad),
        )
        q = q.crop(bbox)
    return q


def wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, maxw: int):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=font) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=Path("data/cases/eval-v3/cases-150.jsonl"))
    parser.add_argument("--runs-root", type=Path, default=Path("results/arms/tuned-q8-unlim"))
    parser.add_argument("--out", type=Path, default=Path("docs/assets/hero-v3.png"))
    parser.add_argument("--font-dir", type=Path, help="dir holding plex-600-normal.ttf etc.")
    parser.add_argument(
        "--font-cache",
        type=Path,
        default=Path.home() / ".cache/partcraft/plex-fonts",
        help="where downloaded fonts are cached",
    )
    args = parser.parse_args()

    prompts = {
        row["case_id"]: row["prompt"]
        for row in (json.loads(line) for line in args.cases.read_text().splitlines())
    }
    semibold, italic = fonts(args.font_dir, args.font_cache)

    def font(path: Path, size: int) -> ImageFont.FreeTypeFont:
        return ImageFont.truetype(str(path), int(size * S))

    f_title, f_prompt = font(semibold, 29), font(italic, 23)

    cw, ch, pad, gap = 600, 740, 20, 16
    width, height = 3 * cw + 2 * gap + 2 * pad, ch + 2 * pad
    canvas = Image.new("RGB", (width * S, height * S), (238, 241, 245))
    draw = ImageDraw.Draw(canvas)

    # soft card shadows
    shadow = Image.new("L", (width * S, height * S), 0)
    sd = ImageDraw.Draw(shadow)
    for i in range(3):
        x = (pad + i * (cw + gap)) * S
        y = pad * S
        sd.rounded_rectangle(
            [x + 6 * S, y + 10 * S, x + cw * S + 6 * S, y + ch * S + 10 * S],
            radius=20 * S,
            fill=110,
        )
    shadow = shadow.filter(ImageFilter.GaussianBlur(8 * S))
    canvas.paste(Image.new("RGB", (width * S, height * S), (203, 209, 217)), (0, 0), shadow)
    draw = ImageDraw.Draw(canvas)

    img_h = 360
    for i, (case_id, title) in enumerate(CASES.items()):
        x = (pad + i * (cw + gap)) * S
        y = pad * S
        draw.rounded_rectangle(
            [x, y, x + cw * S, y + ch * S],
            radius=20 * S,
            fill="white",
            outline=(221, 226, 233),
            width=2 * S,
        )
        cx, cy, tw = x + 30 * S, y + 26 * S, (cw - 76) * S
        draw.text((cx, cy), title, font=f_title, fill=(17, 24, 39))
        cy += 44 * S
        for line in wrap(draw, prompts[case_id], f_prompt, tw - 8 * S)[:6]:
            draw.text((cx, cy), line, font=f_prompt, fill=(55, 65, 81))
            cy += 33 * S
        baseline = y + (ch - 36) * S
        im = iso_crop(case_id, args.runs_root)
        im = im.resize(
            (max(1, int(im.width * (img_h * S) / im.height)), img_h * S), Image.LANCZOS
        )
        canvas.paste(im, (int(cx + (tw - im.width) // 2), int(baseline - im.height)))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    canvas.resize((width, height), Image.LANCZOS).save(args.out)
    print(f"wrote {args.out} ({width}x{height})")


if __name__ == "__main__":
    main()
