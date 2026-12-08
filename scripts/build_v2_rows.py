"""Package gate-passing parts and their teacher traces into v2 SFT rows.

This is the dataset half of the trace experiment, and it deliberately does not format messages.
Turning a row into a chat transcript means deciding how the trace is encoded -- a `<think>` block
the template owns, or prose inside the assistant turn -- and that decision can only be checked
against the real tokenizer's masking, which is Invariant I2 in the spec. A row here carries the
three things that decision needs to consume: the prompt, the trace, the program, plus the evidence
that admitted them.

A row exists only when the part cleared the deterministic gate of the run that produced it. The
gate record travels with the row rather than being summarised away, because "it passed" is a claim
and the bbox, wall reading, surface census and slicer result are the evidence for it.

    nix develop -c uv run python scripts/build_v2_rows.py \\
        --run /tmp/pretrial/smoke15-subq-savant-1.4-free \\
        --traces /tmp/pretrial/long-cot --out data/sft/v2-rows.jsonl
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from partcraft.executor import execute
from partcraft.features import analyse
from partcraft.prompts import CAD_SYSTEM_PROMPT_SHA256
from scripts.pretrial_teacher import Attempt, _gate, shape_from_step

TRACE_FILENAMES = ("analysed.md", "visible.md", "plan.md")
TRANSCRIPT = "conversation.json"


def measurement_digest(measurement: dict | None) -> str | None:
    """The same digest the renderer stamps on a card, so a row can be tied to its picture."""
    if not measurement:
        return None
    canonical = json.dumps(measurement, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


def load_prompts(path: Path) -> dict[str, dict]:
    return {
        row["case_id"]: row
        for row in (json.loads(line) for line in path.read_text().splitlines() if line.strip())
    }


def trace_dirs(traces_dir: Path) -> list[Path]:
    """Every directory the CoT probe wrote: a trace plus the program generated beside it."""
    return sorted(
        path
        for path in traces_dir.iterdir()
        if path.is_dir() and any((path / name).is_file() for name in TRACE_FILENAMES)
    )


def rows_from_traces(traces_dir: Path, prompts: dict[str, dict], *, min_trace_words: int):
    """A row per trace directory whose *own* program clears the gate.

    The program and the trace must come from the same generation: a trace describes the part the
    model then wrote, so pairing it with a program from a different call would train the student on
    an explanation of a part that does not exist. That is why this gates the program it finds in
    the trace directory instead of borrowing one from an earlier run.
    """
    rows: list[dict] = []
    skipped: Counter = Counter()

    for directory in trace_dirs(traces_dir):
        name = directory.name
        case_id = next((cid for cid in prompts if name.endswith(cid)), None)
        if case_id is None:
            skipped["unknown_case"] += 1
            continue
        model = name[: -len(case_id)].rstrip("-") or "unknown"

        trace_path = next(
            (directory / candidate for candidate in TRACE_FILENAMES
             if (directory / candidate).is_file() and (directory / candidate).stat().st_size > 0),
            None,
        )
        program_path = directory / "program.py"
        if trace_path is None or not program_path.is_file():
            skipped["no_trace_or_program"] += 1
            continue

        trace = trace_path.read_text().strip()
        words = len(trace.split())
        if words < min_trace_words:
            skipped["trace_too_short"] += 1
            continue

        program = program_path.read_text()
        stl, step, gcode = directory / "gate.stl", directory / "gate.step", directory / "gate.gcode"
        outcome = execute(program, timeout_s=180, export_stl=True, stl_path=stl,
                          step_path=step)
        attempt = Attempt(index=1, prompt_kind="trace_row", latency_s=0.0)
        attempt.measurement = outcome.measurement
        if not outcome.ok:
            skipped["program_does_not_run"] += 1
            continue
        shape = shape_from_step(step)
        if shape is None:
            skipped["no_shape"] += 1
            continue
        attempt.features = analyse(shape, attempt.measurement).to_dict()
        attempt.gate = _gate(attempt, outcome, shape, stl_path=stl, gcode_path=gcode,
                             slice_part=True)
        if not attempt.gate["passes"]:
            skipped["gate_failed"] += 1
            continue

        rows.append(
            {
                "case_id": case_id,
                "teacher_model": model,
                "prompt": prompts[case_id]["prompt"],
                "prompt_style": prompts[case_id].get("prompt_style"),
                "trace": trace,
                "program": program,
                "trace_words": words,
                # Word counts are not tokens; the trainer measures the real number when it
                # templates the row, and this is only for reporting.
                "trace_tokens_estimate": round(words * 1.35),
                "gate": attempt.gate,
                "features": attempt.features,
                "bbox_mm": attempt.bbox_mm,
                "measurement_sha256": measurement_digest(attempt.measurement),
                "system_prompt_sha256": CAD_SYSTEM_PROMPT_SHA256,
                "trace_path": str(trace_path),
                "source_dir": str(directory),
            }
        )
    return rows, skipped


def rows_from_transcripts(
    run_dir: Path, min_trace_words: int = 0
) -> tuple[list[dict], Counter]:
    """One row per case whose conversation ended in a part that cleared the gate.

    This is the carried-context shape: the row is the conversation itself, with ``train_on`` naming
    the assistant turns that produced a program. It costs one full transcript per row, so the gate
    is read from the same run that wrote the conversation -- nothing is re-derived.
    """
    rows: list[dict] = []
    skipped: Counter = Counter()
    manifest = run_dir / "manifest.jsonl"
    if not manifest.is_file():
        return rows, Counter({"no_manifest": 1})

    accepted = {
        row["case_id"]: row
        for row in (json.loads(line) for line in manifest.read_text().splitlines() if line.strip())
        if row.get("passes_gate")
    }
    for path in sorted(run_dir.glob(f"*/{TRANSCRIPT}")):
        record = json.loads(path.read_text())
        case_id = str(record.get("case_id") or path.parent.name)
        if case_id not in accepted:
            skipped["gate_failed"] += 1
            continue
        conversation = record.get("messages") or []
        train_on = list(record.get("train_on") or [])
        if not train_on:
            skipped["no_trained_turn"] += 1
            continue
        reasoning = " ".join(
            str(conversation[index].get("reasoning_content") or "") for index in train_on
        )
        if len(reasoning.split()) < min_trace_words:
            skipped["trace_too_short"] += 1
            continue
        summary = accepted[case_id]
        # The manifest keeps a summary; the digest has to come from the measurement itself, which
        # is why the case record is read here rather than derived from the bbox.
        measurement = None
        case_record = path.parent / "case.json"
        if case_record.is_file():
            attempts = (json.loads(case_record.read_text()).get("case") or {}).get("attempts") or []
            best_index = int(summary.get("best_index") or 0)
            if 0 < best_index <= len(attempts):
                measurement = attempts[best_index - 1].get("measurement")
        if measurement is None:
            skipped["no_measurement"] += 1
            continue
        rows.append(
            {
                "case_id": case_id,
                "teacher_model": summary.get("teacher_model"),
                "prompt": record.get("prompt") or summary.get("prompt"),
                "row_shape": record.get("row_shape") or "transcript",
                "messages": conversation,
                "train_on": train_on,
                "assistant_turns": len(train_on),
                "conversation_tokens_estimate": record.get("conversation_tokens_estimate"),
                "context_capped": record.get("context_capped"),
                "tool_calls": record.get("tool_calls"),
                # Absent means the row predates verdict-first census wording; keep it legible
                # rather than defaulting it to the current version.
                "census_version": record.get("census_version"),
                # The gate scored the best attempt, so the row carries that attempt's program.
                # final_program is what the loop happened to end with, which after a repair that
                # made the part worse is not the program anything accepted.
                "final_program": record.get("best_program") or record.get("final_program"),
                "last_program": record.get("final_program"),
                "best_attempt_index": record.get("best_attempt_index"),
                "gate": summary.get("gate"),
                "bbox_mm": (summary.get("best") or {}).get("bbox_mm"),
                "measurement_sha256": measurement_digest(measurement),
                "system_prompt_sha256": record.get("system_prompt_sha256")
                or summary.get("system_prompt_sha256"),
                "sent_prompt_sha256": summary.get("sent_prompt_sha256"),
                "source_dir": str(path.parent),
            }
        )
    return rows, skipped


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--traces", type=Path, action="append", default=None,
                        help="a CoT probe output directory (repeatable)")
    parser.add_argument("--transcripts", type=Path, action="append", default=None,
                        help="a run directory whose conversation.json files become rows")
    parser.add_argument("--prompts", type=Path, default=Path("data/cases/v2_smoke15.jsonl"))
    parser.add_argument("--out", type=Path, default=Path("data/sft/v2-rows.jsonl"))
    parser.add_argument("--min-trace-words", type=int, default=200,
                        help="below this the 'trace' is a plan, not reasoning")
    parser.add_argument("--held-out", type=Path, action="append", default=None,
                        help="a case file whose prompts must never appear in training rows")
    args = parser.parse_args(argv)
    if not args.traces and not args.transcripts:
        parser.error("give --traces, --transcripts, or both")

    prompts = load_prompts(args.prompts)
    held = set()
    for path in args.held_out or []:
        held |= {row["prompt"].strip().lower() for row in load_prompts(path).values()}

    all_rows: list[dict] = []
    totals: Counter = Counter()
    for run_dir in args.transcripts or []:
        rows, skipped = rows_from_transcripts(run_dir, min_trace_words=args.min_trace_words)
        leaked = [row for row in rows if row["prompt"].strip().lower() in held]
        if leaked:
            skipped["held_out_prompt"] += len(leaked)
            rows = [row for row in rows if row["prompt"].strip().lower() not in held]
        all_rows.extend(rows)
        totals.update(skipped)
        print(f"{run_dir}: {len(rows)} transcript rows  skipped {dict(skipped)}", file=sys.stderr)

    for traces_dir in args.traces or []:
        rows, skipped = rows_from_traces(traces_dir, prompts, min_trace_words=args.min_trace_words)
        leaked = [row for row in rows if row["prompt"].strip().lower() in held]
        if leaked:
            skipped["held_out_prompt"] += len(leaked)
            rows = [row for row in rows if row["prompt"].strip().lower() not in held]
        all_rows.extend(rows)
        totals.update(skipped)
        print(f"{traces_dir}: {len(rows)} rows  skipped {dict(skipped)}", file=sys.stderr)

    seen: set[tuple[str, str]] = set()
    unique = []
    for row in all_rows:
        key = (row["teacher_model"], row["prompt"].strip().lower())
        if key in seen:
            totals["duplicate_prompt"] += 1
            continue
        seen.add(key)
        unique.append(row)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w") as handle:
        for row in unique:
            handle.write(json.dumps(row) + "\n")

    by_model = Counter(row["teacher_model"] for row in unique)
    trace_words = sorted(row["trace_words"] for row in unique if row.get("trace_words"))
    turns = sorted(row.get("assistant_turns") or 0 for row in unique)
    print(f"\n{len(unique)} rows -> {args.out}")
    print(f"  by teacher: {dict(by_model)}")
    if trace_words:
        print(f"  trace words: min {trace_words[0]}  median {trace_words[len(trace_words) // 2]}"
              f"  max {trace_words[-1]}")
    if any(turns):
        print(f"  assistant turns/row: median {turns[len(turns) // 2]}  max {turns[-1]}")
    print(f"  skipped: {dict(totals)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
