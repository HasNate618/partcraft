"""Draw the PartCraft training-parts gallery used on the portfolio case study.

Four cards, each with the request and the isometric line drawing of the part
the teacher model built for it: a bike stand (v2-0033, attempt 1), a cable tidy
(v2-0065, attempt 1), a soap dish (v2-0226, attempt 1) and a pulley wheel
(v2-0887, attempt 2). The drawings are the bottom-right (isometric) panel of
each four-view render under results/merged-renders/.

Style matches the other PartCraft figures: white background, Inter, light card
borders and no shadows. Inter is used from --font if given, else from a system
Inter install, else it is downloaded from the google/fonts repository into a
cache directory.

Pillow is not a project dependency; run it ad hoc:

    uv run --with pillow python scripts/make_gallery.py
"""

from __future__ import annotations

import argparse
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ITEMS = [
    ("v2-0033", "attempt-1", "Bike stand", "My bike keeps falling over in the garage."),
    ("v2-0065", "attempt-1", "Cable tidy", "Something to keep my cables tidy on the wall."),
    ("v2-0226", "attempt-1", "Soap dish", "A shallow dish for my soap bar by the sink."),
    ("v2-0887", "attempt-2", "Pulley wheel",
     "A pulley wheel with a hub so it spins on a fixed axle."),
]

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


def iso_crop(renders: Path, case_id: str, attempt: str) -> Image.Image:
    """The isometric (bottom-right) panel of a four-view render, trimmed."""
    im = Image.open(renders / case_id / f"{attempt}.png").convert("RGBA")
    bg = Image.new("RGBA", im.size, "white")
    bg.alpha_composite(im)
    im = bg.convert("RGB")
    w, h = im.size
    q = im.crop((w // 2, h // 2 + 40, w, h))
    ink = q.convert("L").point(lambda v: 255 if v < 200 else 0)
    bbox = ink.getbbox()
    if bbox:
        pad = 12
        bbox = (max(0, bbox[0] - pad), max(0, bbox[1] - pad),
                min(q.width, bbox[2] + pad), min(q.height, bbox[3] + pad))
        q = q.crop(bbox)
    return q


def flatten_white(im: Image.Image, card: tuple[int, int, int]) -> Image.Image:
    """Map the drawing's white background onto the card colour so no white box shows."""
    out = im.copy()
    px, op = im.load(), out.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b = px[x, y]
            if r >= 250 and g >= 250 and b >= 250:
                op[x, y] = card
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--renders", type=Path, default=Path("results/merged-renders"))
    parser.add_argument("--out", type=Path, default=Path("training-parts.png"))
    parser.add_argument("--font", type=Path, help="Inter variable font file")
    parser.add_argument("--font-cache", type=Path,
                        default=Path.home() / ".cache/partcraft/inter-fonts",
                        help="where a downloaded Inter is cached")
    args = parser.parse_args()

    global FONT_PATH
    FONT_PATH = resolve_font(args.font, args.font_cache)

    cols, rows = 2, 2
    cw, ch, pad, gap = 760, 580, 28, 24
    width = cols * cw + (cols - 1) * gap + 2 * pad
    height = rows * ch + (rows - 1) * gap + 2 * pad
    canvas = Image.new("RGB", (width * S, height * S), "white")
    draw = ImageDraw.Draw(canvas)
    f_title, f_prompt = font(29, 500), font(23, 600)

    for i, (case_id, attempt, title, prompt) in enumerate(ITEMS):
        x = pad + (i % cols) * (cw + gap)
        y = pad + (i // cols) * (ch + gap)
        draw.rounded_rectangle([x * S, y * S, (x + cw) * S - 1, (y + ch) * S - 1],
                               radius=14 * S, fill=CARD, outline=BORDER, width=2 * S)
        tx = x + 34
        draw.text(((tx - 2) * S, (y + 29) * S), title, font=f_title, fill=INK)
        draw.text(((tx - 1) * S, (y + 79) * S), f"\u201c{prompt}\u201d", font=f_prompt, fill=MUTED)

        im = flatten_white(iso_crop(args.renders, case_id, attempt), CARD)
        top, bottom = y + 160, y + ch - 30
        scale = min((cw - 90) / im.width, (bottom - top) / im.height)
        im = im.resize((max(1, round(im.width * scale * S)), max(1, round(im.height * scale * S))),
                       Image.LANCZOS)
        im = flatten_white(im, CARD)
        px = int((x + cw / 2) * S - im.width / 2)
        py = int(((top + bottom) / 2) * S - im.height / 2)
        canvas.paste(im, (px, py))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    canvas.resize((width, height), Image.LANCZOS).save(args.out)
    print(f"wrote {args.out} ({width}x{height})")


if __name__ == "__main__":
    main()
