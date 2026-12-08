"""Rebuild a run's manifest from the attempts it left on disk.

A run writes manifest.jsonl and every case.json only after its last case finishes, so a run that is
killed at case 127 of 196 leaves 127 complete conversations and no manifest at all -- and the row
builder reads the manifest to learn which cases passed. This re-derives that record from the
artefacts instead of trusting a transcript: each attempt is executed in the worker, gated by the
same deterministic checks as the run, and scored the way the run scores it.

The winner is the *best-scoring* attempt, not the last one. A case that built again after passing
would otherwise be recorded against a later, worse part.

    nix develop -c uv run python scripts/rebuild_manifest.py --run results/runs/v2-overnight
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from partcraft.executor import execute
from partcraft.features import analyse
from scripts.pretrial_teacher import Attempt, _gate, shape_from_step


def score(attempt: Attempt) -> tuple:
    """The run's own ordering: executable, then gated, then the earliest index wins ties."""
    return (1 if attempt.executable else 0, 1 if attempt.passes_gate else 0, -attempt.index)


def regrade(case_dir: Path, *, slice_part: bool) -> tuple[list[Attempt], dict]:
    """Execute and gate every attempt this case left behind."""
    attempts: list[Attempt] = []
    for path in sorted(case_dir.glob("attempt-*.py"), key=lambda p: int(p.stem.split("-")[1])):
        index = int(path.stem.split("-")[1])
        attempt = Attempt(index=index, prompt_kind="regraded", latency_s=0.0)
        attempt.program = path.read_text()
        stl, step, gcode = (case_dir / f"attempt-{index}.{ext}" for ext in ("stl", "step", "gcode"))
        outcome = execute(
            attempt.program, timeout_s=120, export_stl=True, stl_path=stl, step_path=step
        )
        attempt.executable = outcome.ok
        attempt.measurement = outcome.measurement
        if not outcome.ok:
            attempt.execution_error = outcome.error
            attempts.append(attempt)
            continue
        shape = shape_from_step(step)
        if shape is None:
            attempts.append(attempt)
            continue
        attempt.features = analyse(shape, attempt.measurement).to_dict()
        attempt.gate = _gate(
            attempt, outcome, shape, stl_path=stl, gcode_path=gcode, slice_part=slice_part
        )
        attempts.append(attempt)
    best = max(attempts, key=score) if attempts else None
    return attempts, ({"best": best} if best else {})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--no-slice", action="store_true")
    parser.add_argument(
        "--only-printable",
        action="store_true",
        help=(
            "grade only the cases whose transcript claimed printable and record the rest as not "
            "accepted without a second look: faster, with one known bias worth stating"
        ),
    )
    args = parser.parse_args(argv)

    cases = sorted(path.parent for path in args.run.glob("*/conversation.json"))
    if not cases:
        print(f"no conversations under {args.run}", file=sys.stderr)
        return 2

    rows: list[dict] = []
    skipped: Counter = Counter()
    for case_dir in cases:
        record = json.loads((case_dir / "conversation.json").read_text())
        if args.only_printable:
            readable = [str(m.get("content")) for m in record.get("messages") or []
                        if m.get("role") == "tool"]
            if not any("PASS: printable" in t or "verdict: printable" in t for t in readable):
                skipped["not_claimed_printable"] += 1
                continue
        attempts, picked = regrade(case_dir, slice_part=not args.no_slice)
        if not attempts:
            skipped["no_attempts"] += 1
            continue
        best = picked.get("best")
        rows.append(
            {
                "case_id": record.get("case_id") or case_dir.name,
                "prompt": record.get("prompt"),
                "teacher_model": "qwen4-35b-a3b",
                "attempts": [a.prompt_kind for a in attempts],
                "attempt_count": len(attempts),
                "best_index": best.index if best else None,
                "passes_gate": bool(best and best.passes_gate),
                "gate": best.gate if best else None,
                "best": {
                    "executable": best.executable if best else False,
                    "bbox_mm": best.bbox_mm if best else None,
                    "solid_count": (best.measurement or {}).get("solid_count") if best else None,
                    "montage_png": best.montage_png if best else None,
                    "execution_error": best.execution_error if best else None,
                    "features": best.features if best else None,
                },
                "row_shape": record.get("row_shape"),
                "tool_calls": record.get("tool_calls"),
                "system_prompt_sha256": record.get("system_prompt_sha256"),
                "regraded": True,
            }
        )
        print(
            f"{rows[-1]['case_id']:<14} attempts={len(attempts)} "
            f"best={rows[-1]['best_index']} gate={'y' if rows[-1]['passes_gate'] else 'n'}",
            file=sys.stderr,
        )

    manifest = args.run / "manifest.jsonl"
    with manifest.open("w") as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")
    passed = sum(1 for row in rows if row["passes_gate"])
    print(f"\n{len(rows)} cases -> {manifest}")
    print(f"  passing the gate: {passed} ({100 * passed / max(len(rows), 1):.0f}%)")
    print(f"  skipped: {dict(skipped)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
