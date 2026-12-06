"""Re-judge preference pairs against the profile as it stands, and keep the ones that survive.

A print pair says "this program was rejected for a printing defect and that one was not". If the
slicer was reading factory defaults rather than our profile, the complaint that built the pair can
be an artifact: the rejected program may print perfectly well. Training a preference on it teaches
the student to avoid a defect that does not exist, which is worse than dropping the pair.

Non-print pairs -- execution errors, dimension mismatches, wrong archetypes -- are untouched: those
verdicts come from the kernel and from the prompt, and no slicer profile can change them.
"""

from __future__ import annotations

import argparse
import json
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from partcraft.executor import execute
from partcraft.print_judge import judge_print

PRINT_KINDS = ("print", "print_warning")


def print_ready(program: str) -> bool | None:
    """Slice one program with the current profile; None when it cannot even be built."""
    with tempfile.TemporaryDirectory() as scratch:
        stl_path = Path(scratch) / "part.stl"
        execution = execute(program, export_stl=True, stl_path=stl_path)
        if not execution.ok:
            return None
        verdict = judge_print(stl_path, execution.dfam, Path(scratch) / "part.gcode")
    ready = verdict.get("print_ready")
    return ready if isinstance(ready, bool) else None


def is_print_pair(pair: dict) -> bool:
    return any(kind in PRINT_KINDS for kind in pair.get("kinds") or ())


def rejudge_pair(pair: dict) -> dict:
    rejected_ready = print_ready(pair["rejected"])
    chosen_ready = print_ready(pair["chosen"])
    if rejected_ready is False and chosen_ready is True:
        return {**pair, "rejudged": "kept, complaint holds"}
    if rejected_ready is True:
        return {**pair, "rejudged": "dropped, rejected program prints"}
    if chosen_ready is False:
        return {**pair, "rejudged": "dropped, chosen program does not print"}
    return {**pair, "rejudged": f"dropped, undecided ({rejected_ready}/{chosen_ready})"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    arguments = parser.parse_args()

    pairs = [json.loads(line) for line in arguments.pairs.read_text().splitlines() if line.strip()]
    print_pairs = [pair for pair in pairs if is_print_pair(pair)]
    others = [pair for pair in pairs if not is_print_pair(pair)]
    print(f"{len(pairs)} pairs: {len(print_pairs)} print-judged, {len(others)} untouched")

    kept: list[dict] = []
    verdicts: list[dict] = []
    with ThreadPoolExecutor(arguments.workers) as pool:
        futures = {pool.submit(rejudge_pair, pair): pair for pair in print_pairs}
        for done, future in enumerate(futures, start=1):
            try:
                result = future.result()
            except Exception as error:  # one unbuildable program must not end the sweep
                result = {**futures[future], "rejudged": f"dropped, {error!r}"[:120]}
            verdicts.append(result)
            if result["rejudged"].startswith("kept"):
                kept.append(result)
            if done % 10 == 0:
                print(f"  {done}/{len(print_pairs)} judged, {len(kept)} kept")

    arguments.out.parent.mkdir(parents=True, exist_ok=True)
    with arguments.out.open("w") as sink:
        for pair in kept + others:
            sink.write(json.dumps(pair) + "\n")
    tally: dict[str, int] = {}
    for result in verdicts:
        reason = result["rejudged"].split(",")[0]
        tally[reason] = tally.get(reason, 0) + 1
    print(f"kept {len(kept)} of {len(print_pairs)} print pairs: {tally}")
    print(f"wrote {len(kept) + len(others)} pairs to {arguments.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
