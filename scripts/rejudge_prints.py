"""Re-slice a finished run against the current profile and report what changes.

The profile shipped with a preset header, which PrusaSlicer's ``--load`` silently ignores, so a
whole run can be measured against factory defaults (200x200 bed, 20% infill, supports off) while
claiming to be measured against ours. Nothing about that is visible in a verdict, because the
verdict looks like an ordinary slice.

This script does not touch the run. It re-executes each program whose verdict was recorded,
slices it again with the profile as it stands now, and writes old-versus-new side by side, so the
correction can be reported instead of asserted.
"""

from __future__ import annotations

import argparse
import json
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from partcraft.executor import execute
from partcraft.print_judge import judge_print

ATTEMPTS = "attempts.jsonl"
VERDICT = "print_verdict"


def judged_attempts(runs: Path) -> list[tuple[str, int, str, dict]]:
    """Every recorded attempt that has both a program and a verdict, in case order."""
    found = []
    for case_dir in sorted(runs.iterdir()):
        path = case_dir / ATTEMPTS
        if not path.is_file():
            continue
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            if record.get("program") and record.get(VERDICT):
                found.append(
                    (case_dir.name, int(record["attempt"]), record["program"], record[VERDICT])
                )
    return found


def rejudge(program: str, old: dict) -> dict:
    """Slice the program again with the profile as it is now, and say what changed."""
    with tempfile.TemporaryDirectory() as scratch:
        stl_path = Path(scratch) / "part.stl"
        execution = execute(program, export_stl=True, stl_path=stl_path)
        if not execution.ok:
            return {
                "old_ready": old.get("print_ready"),
                "new_ready": None,
                "error": (execution.error or {}).get("kind"),
            }
        verdict = judge_print(stl_path, execution.dfam, Path(scratch) / "part.gcode")
    return {
        "old_ready": old.get("print_ready"),
        "new_ready": verdict.get("print_ready"),
        "old_warnings": list(old.get("hard_warnings") or []),
        "new_warnings": list(verdict.get("hard_warnings") or []),
        "old_slicer_bed": (old.get("dfam") or {}).get("bed_mm"),
        "new_min_wall": (verdict.get("dfam") or {}).get("min_wall_mm"),
        "new_support_overhead": verdict.get("support_overhead"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, required=True, help="directory of case dirs")
    parser.add_argument("--out", type=Path, required=True, help="JSONL of old-versus-new")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--limit", type=int, default=None, help="stop after this many attempts")
    arguments = parser.parse_args()

    work = judged_attempts(arguments.runs)
    if arguments.limit:
        work = work[: arguments.limit]
    print(f"re-judging {len(work)} attempts from {arguments.runs}")

    done = set()
    if arguments.out.is_file():
        for line in arguments.out.read_text().splitlines():
            if line.strip():
                row = json.loads(line)
                done.add((row["case_id"], row["attempt"]))
    todo = [item for item in work if (item[0], item[1]) not in done]
    print(f"{len(todo)} to go, {len(done)} already judged")

    written = 0
    with arguments.out.open("a") as sink, ThreadPoolExecutor(arguments.workers) as pool:
        futures = {
            pool.submit(rejudge, program, old): (case, attempt)
            for case, attempt, program, old in todo
        }
        for future in futures:
            case_id, attempt = futures[future]
            try:
                result = future.result()
            except Exception as error:  # a single bad attempt must not end the sweep
                result = {"old_ready": None, "new_ready": None, "error": repr(error)[:200]}
            sink.write(json.dumps({"case_id": case_id, "attempt": attempt, **result}) + "\n")
            written += 1
            if written % 25 == 0:
                sink.flush()
                print(f"  {written}/{len(todo)}")
    print(f"wrote {written} rows to {arguments.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
