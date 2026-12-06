"""Report what a pilot produced, per tier, from the directory the loop wrote.

    uv run python scripts/pilot_report.py --cases data/cases/pilot.jsonl \
        --results-dir results/pilot

Geometry and printability are printed as separate columns on purpose: a pilot that folded
printability into the pass rate would report the printer's limits as the model's mistakes.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from partcraft.request_report import format_summary, report


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="pilot_report")
    parser.add_argument("--cases", type=Path, default=Path("data/cases/pilot.jsonl"))
    parser.add_argument("--results-dir", type=Path, default=Path("results/pilot"))
    parser.add_argument("--json-out", type=Path, default=None)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    summary = report(args.cases, args.results_dir)
    print(format_summary(summary))
    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
        print(f"summary -> {args.json_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
