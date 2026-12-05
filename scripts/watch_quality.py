"""Print a live view of a curation run: throughput, quality, and the projected bill.

Run this beside a sweep on a per-hour deployment. It only reads what the loop has checkpointed, so
it costs nothing and cannot disturb the run.

    uv run python scripts/watch_quality.py --cases data/cases/corpus.jsonl \
        --results-dir results/corpus --hourly-cost 16

Advisory by design: nothing here stops the sweep. A rolling window of twenty cases is enough to
notice a deployment degrading and far too little to convict one.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

from partcraft.evaluation import load_cases
from partcraft.monitor import format_snapshot, snapshot


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=Path("data/cases/corpus.jsonl"))
    parser.add_argument("--results-dir", type=Path, default=Path("results/corpus"))
    parser.add_argument(
        "--interval",
        type=float,
        default=30.0,
        help="Seconds between snapshots. Reading the run is cheap; printing is for a human.",
    )
    parser.add_argument(
        "--once", action="store_true", help="Print one snapshot and exit, for a cron or a check."
    )
    parser.add_argument(
        "--hourly-cost",
        type=float,
        default=None,
        help="Dollars per hour for the deployment, so the projection is a number not a ratio.",
    )
    args = parser.parse_args(argv)

    cases = load_cases(args.cases)
    while True:
        state = snapshot(cases, args.results_dir)
        stamp = time.strftime("%H:%M:%S")
        print(f"{stamp}  {format_snapshot(state, hourly_cost=args.hourly_cost)}", flush=True)
        if args.once:
            return 0
        if state.done >= state.total:
            print("all cases have a verdict", flush=True)
            return 0
        time.sleep(args.interval)


if __name__ == "__main__":
    raise SystemExit(main())
