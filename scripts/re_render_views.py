"""Re-render every attempt's 4-view card from the geometry the run already exported.

A run's PNGs are the only artefact that depends on the renderer, and the renderer changed: the card
that restated measurements is gone and the views are labelled above themselves. Regenerating the
pictures from the exported STEP files costs no model calls and no kernel work -- the geometry is
already on disk -- so a renderer fix does not force a re-generation of the corpus.

The STEP file is read, never rewritten: a re-render that touched the exports would race the run it
is illustrating.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

import cadquery as cq

from partcraft.render import render_views_png


def re_render(step: Path, *, force: bool) -> str:
    png = step.with_suffix(".png")
    if png.exists() and not force and png.stat().st_mtime >= step.stat().st_mtime:
        return "current"
    shape = cq.importers.importStep(str(step)).val()
    box = shape.BoundingBox()
    render_views_png(
        shape, {"bbox_mm": {"x": box.xlen, "y": box.ylen, "z": box.zlen}}, png
    )
    return "rendered"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--force", action="store_true", help="re-render even a current PNG")
    args = parser.parse_args(argv)

    counts: Counter = Counter()
    for step in sorted(args.run.glob("*/attempt-*.step")):
        try:
            counts[re_render(step, force=args.force)] += 1
        except Exception as error:  # noqa: BLE001 - one bad export must not stop the sweep
            counts[f"failed: {type(error).__name__}"] += 1
            print(f"  {step}: {error}", file=sys.stderr)
    print(f"{sum(counts.values())} STEP files under {args.run}")
    for outcome, count in counts.most_common():
        print(f"  {outcome:<28} {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
