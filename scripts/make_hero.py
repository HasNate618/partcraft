"""Regenerate docs/assets/hero-v3.png (the README hero image).

Three cards, each with a held-out prompt and the isometric line drawing of the
part made for it: a wall-mounted coat peg, an open desk box, and a round spacer
for a 5 mm bolt.

Prompts come from the frozen eval-v3 bank. The drawings come from the isometric
panel of each case's part.png render in an eval arm (default
results/arms/tuned-q8-unlim, untracked run output; pass --runs-root for another
arm). That arm is not committed, so when it is missing the script uses the
committed copies of those same drawings in docs/assets/hero-panels/.

Style matches the other PartCraft figures: white background, Inter, light card
borders and no shadows. Inter is used from --font if given, else from a system
Inter install, else it is downloaded from the google/fonts repository into a
cache directory.

Pillow is not a project dependency; run it ad hoc:

    uv run --with pillow python scripts/make_hero.py
"""

from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CASES = {
    "heldout3-0007": "Wall-mounted coat peg",
    "heldout3-0023": "Open desk box",
    "heldout3-0064": "Round spacer, 5 mm bolt",
}
PANELS = Path("docs/assets/hero-panels")
# case: (drawing height in px, bottom edge y) on the 1844x696 canvas
DRAWING = {
    "heldout3-0007": (334, 640),
    "heldout3-0023": (412, 620),
    "heldout3-0064": (365, 640),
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

S = 2  # supersample, then downscale for antialiasing
INK = (28, 28, 28)
MUTED = (88, 97, 109)
CARD = (251, 252, 253)
BORDER = (231, 233, 236)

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


def trim(q: Image.Image) -> Image.Image:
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


def iso_crop(case_id: str, runs_root: Path, panels: Path) -> Image.Image:
    """The isometric panel of a case's part.png, trimmed; falls back to the committed panel."""
    path = runs_root / "runs" / case_id / "runs/harness-attempt-1/part.png"
    if path.is_file():
        im = Image.open(path).convert("RGB")
        w, h = im.size
        return trim(im.crop((0, 36, w // 2 - 4, h // 2 - 6)))
    panel = panels / f"{case_id}.png"
    if not panel.is_file():
        raise SystemExit(f"no render for {case_id}: neither {path} nor {panel} exists")
    return Image.open(panel).convert("RGB")


def wrap(draw: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont, maxw: int):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=f) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def flatten_white(im: Image.Image, card: tuple[int, int, int]) -> Image.Image:
    """Map the drawing's white background onto the card colour so no white box shows."""
    px = im.load()
    out = im.copy()
    op = out.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b = px[x, y]
            if r >= 250 and g >= 250 and b >= 250:
                op[x, y] = card
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=Path("data/cases/eval-v3/cases-150.jsonl"))
    parser.add_argument("--runs-root", type=Path, default=Path("results/arms/tuned-q8-unlim"))
    parser.add_argument("--panels", type=Path, default=PANELS,
                        help="committed drawing crops used when the arm renders are missing")
    parser.add_argument("--out", type=Path, default=Path("docs/assets/hero-v3.png"))
    parser.add_argument("--font", type=Path, help="Inter variable font file")
    parser.add_argument("--font-cache", type=Path,
                        default=Path.home() / ".cache/partcraft/inter-fonts",
                        help="where a downloaded Inter is cached")
    args = parser.parse_args()

    global FONT_PATH
    FONT_PATH = resolve_font(args.font, args.font_cache)

    prompts = {
        row["case_id"]: row["prompt"]
        for row in (json.loads(line) for line in args.cases.read_text().splitlines())
    }

    cw, ch, pad, gap = 580, 640, 28, 24
    width, height = 3 * cw + 2 * gap + 2 * pad, ch + 2 * pad
    canvas = Image.new("RGB", (width * S, height * S), "white")
    draw = ImageDraw.Draw(canvas)
    f_title, f_prompt = font(30), font(23, 600)

    for i, (case_id, title) in enumerate(CASES.items()):
        x = pad + i * (cw + gap)
        y = pad
        draw.rounded_rectangle(
            [x * S, y * S, (x + cw) * S - 1, (y + ch) * S - 1],
            radius=14 * S, fill=CARD, outline=BORDER, width=2 * S,
        )
        tx, ty = x + 32, y + 30
        draw.text((tx * S, (ty - 2) * S), title, font=f_title, fill=INK)
        ty += 50
        for line in wrap(draw, prompts[case_id], f_prompt, (cw - 64) * S)[:7]:
            draw.text((tx * S, (ty - 3) * S), line, font=f_prompt, fill=MUTED)
            ty += 32

        im = flatten_white(iso_crop(case_id, args.runs_root, args.panels), CARD)
        # Each drawing is scaled to the size it has in the approved draft and
        # bottom-aligned in the lower part of its card.
        target_h, bottom = DRAWING[case_id]
        scale = target_h / im.height
        max_w = cw - 56
        if im.width * scale > max_w:
            scale = max_w / im.width
        im = im.resize((max(1, round(im.width * scale * S)), max(1, round(im.height * scale * S))),
                       Image.LANCZOS)
        im = flatten_white(im, CARD)
        px = int((x + cw / 2) * S - im.width / 2)
        py = int(bottom * S - im.height)
        canvas.paste(im, (px, py))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    canvas.resize((width, height), Image.LANCZOS).save(args.out)
    print(f"wrote {args.out} ({width}x{height})")


if __name__ == "__main__":
    main()
