"""Execution rate by tool-call cap, simulated from one unlimited run per arm.

A case passes under cap k iff its first passing call (``metadata.agent.first_pass_call``,
recorded by the agent loop) is at or before k, because scoring keeps the last passing
program. One unlimited run therefore answers every cap without re-running the eval.

Only cases recorded with per-call outcomes (post-instrumentation runs) can be used;
older records are counted and reported as uninstrumented rather than silently dropped
from the denominator.

Usage:
    python scripts/exec_by_calls.py results/arms/<arm> [<arm2>]

With two arms, prints delta(k) = arm1(k) - arm2(k) and the argmax. Choosing the cap
that maximises the delta after seeing the curve is post-hoc selection: report the
whole curve and pick k by a stated rule (smallest k within noise of the max, or the
elbow), not the spike alone.
"""
from __future__ import annotations

import glob
import json
import sys
from pathlib import Path


def first_pass_calls(arm_dir: Path) -> tuple[list[int | None], int]:
    """(first_pass_call per instrumented case, uninstrumented case count)."""
    seen: list[int | None] = []
    uninstrumented = 0
    for path in sorted(glob.glob(str(arm_dir / "runs" / "*" / "attempts.jsonl"))):
        record = json.loads(open(path).readline())
        agent = (record.get("metadata") or {}).get("agent") or {}
        if "first_pass_call" not in agent:
            uninstrumented += 1
            continue
        seen.append(agent["first_pass_call"])
    return seen, uninstrumented


def curve(values: list[int | None], caps: list[int]) -> dict[int, float]:
    n = len(values)
    return {k: sum(1 for v in values if v is not None and v <= k) / n for k in caps} if n else {}


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    caps = [1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 32, 48, 64]
    arms = []
    for arg in argv:
        values, missing = first_pass_calls(Path(arg))
        arms.append((arg, values))
        state = f"instrumented={len(values)} uninstrumented={missing}"
        print(f"{arg}: {state}")
        if not values:
            print("  no per-call outcomes recorded; this arm predates the instrumentation")
    if any(not values for _, values in arms):
        return 1
    curves = [curve(values, caps) for _, values in arms]
    header = "k    " + "".join(f"{Path(a).name[:18]:>20}" for a, _ in arms)
    if len(arms) == 2:
        header += f"{'delta':>10}"
    print(header)
    best_k, best_delta = None, None
    for k in caps:
        row = f"{k:<5}" + "".join(f"{c[k]:>20.1%}" for c in curves)
        if len(arms) == 2:
            delta = curves[0][k] - curves[1][k]
            row += f"{delta:>10.1%}"
            if best_delta is None or delta > best_delta:
                best_k, best_delta = k, delta
        print(row)
    if len(arms) == 2:
        print(f"\nargmax delta at k={best_k} ({best_delta:.1%}); treat as post-hoc, "
              "prefer the smallest k within noise of it")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
