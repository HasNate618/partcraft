"""One-call phase-1 interface: execute, judge, render, and persist."""

from __future__ import annotations

import json
import uuid
from collections.abc import Callable
from pathlib import Path

from partcraft.executor import execute
from partcraft.print_judge import judge_print
from partcraft.receipt import load_receipt, save_receipt
from partcraft.retry import execute_with_retry

Generate = Callable[[str, dict | None], str]


def run_program(
    program: str | None,
    *,
    prompt: str,
    results_dir: Path,
    metadata: dict | None = None,
    slice_part: bool = True,
    generate: Generate | None = None,
    max_attempts: int = 3,
    typed: bool = True,
    model_output: bool = True,
    run_id: str | None = None,
    min_wall_mm: float | None = None,
) -> dict:
    """Run a program through every applicable judge and save one receipt.

    Pass either a concrete ``program`` for a single-shot arm or a ``generate``
    callback for a baseline/SFT retry arm. Model-facing calls require exactly one
    fenced Python block by default; hand-written fixtures may opt into raw Python
    with ``model_output=False``. Retry receipts preserve every model response,
    feedback packet, and execution result.
    """
    if (program is None) == (generate is None):
        raise ValueError("provide exactly one of program or generate")
    run_id = run_id or uuid.uuid4().hex
    artifact_dir = Path(results_dir) / "runs" / run_id
    artifact_dir.mkdir(parents=True, exist_ok=True)
    execute_kwargs = {
        "min_wall_mm": min_wall_mm,
        "export_stl": True,
        "stl_path": artifact_dir / "part.stl",
        "step_path": artifact_dir / "part.step",
        "render_path": artifact_dir / "part.png",
    }
    attempts = []
    transcripts = []
    retry_info = None
    if generate is not None:
        retried = execute_with_retry(
            prompt,
            generate,
            max_attempts=max_attempts,
            typed=typed,
            model_output=model_output,
            **execute_kwargs,
        )
        execution = retried.final
        attempts = retried.attempts
        transcripts = retried.transcripts
        retry_info = {"mode": "typed" if typed else "naive", "max_attempts": max_attempts}
    else:
        execution = execute(program, model_output=model_output, **execute_kwargs)
        attempts = [execution]
        transcripts = [{"program": program, "feedback": None}]

    verdict = None
    if slice_part and execution.ok and execution.stl_path and execution.dfam:
        verdict = judge_print(
            Path(execution.stl_path), execution.dfam, artifact_dir / "part.gcode"
        )
    saved = save_receipt(
        results_dir,
        prompt=prompt,
        execution=execution,
        print_verdict=verdict,
        metadata=metadata,
        run_id=run_id,
        attempts=attempts,
        attempt_transcripts=transcripts,
        retry=retry_info,
    )
    return {**saved, "execution": execution, "print_verdict": verdict}


def validate_slice_inputs(execution: dict) -> tuple[Path, dict]:
    """Return the persisted STL and DfAM evidence required for slicing."""
    if execution.get("ok") is not True:
        raise ValueError("run has no successful execution")
    stl_value = execution.get("stl_path")
    dfam = execution.get("dfam")
    if not isinstance(stl_value, str) or not stl_value:
        raise ValueError("run has no STL or DfAM evidence")
    stl_path = Path(stl_value)
    if not stl_path.is_file() or not isinstance(dfam, dict) or not dfam:
        raise ValueError("run has no STL or DfAM evidence")
    return stl_path, dfam


def slice_existing_run(results_dir: Path, run_id: str) -> dict:
    """Slice a previously executed run and atomically update its receipt."""
    receipt = load_receipt(Path(results_dir), run_id)
    execution = receipt.get("execution") or {}
    stl_path, dfam = validate_slice_inputs(execution)

    run_dir = Path(results_dir) / "runs" / run_id
    receipt_path = run_dir / "receipt.json"
    final_gcode_path = run_dir / "part.gcode"
    temporary_gcode_path = run_dir / f".part-{uuid.uuid4().hex}.gcode"
    temporary_receipt_path = receipt_path.with_suffix(".tmp")
    try:
        verdict = judge_print(stl_path, dfam, temporary_gcode_path)
        if not isinstance(verdict, dict) or not isinstance(
            verdict.get("print_ready"), bool
        ):
            raise ValueError("slicer returned no usable verdict")
        if not temporary_gcode_path.is_file() or temporary_gcode_path.stat().st_size == 0:
            raise ValueError("slicer produced no G-code")

        receipt["print_verdict"] = verdict
        temporary_receipt_path.write_text(
            json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        temporary_gcode_path.replace(final_gcode_path)
        temporary_receipt_path.replace(receipt_path)
        return receipt
    finally:
        temporary_gcode_path.unlink(missing_ok=True)
        temporary_receipt_path.unlink(missing_ok=True)
