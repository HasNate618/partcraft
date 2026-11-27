"""One-call phase-1 interface: execute, judge, render, and persist."""

from __future__ import annotations

import json
import uuid
from collections.abc import Callable
from pathlib import Path

from harness.executor import execute
from harness.print_judge import judge_print
from harness.receipt import load_receipt, save_receipt
from harness.retry import execute_with_retry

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
        "export_stl": True,
        "stl_path": artifact_dir / "part.stl",
        "step_path": artifact_dir / "part.step",
        "render_path": artifact_dir / "part.svg",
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


def slice_existing_run(results_dir: Path, run_id: str) -> dict:
    """Slice a previously executed run and atomically update its receipt."""
    receipt = load_receipt(Path(results_dir), run_id)
    execution = receipt.get("execution") or {}
    if not execution.get("ok"):
        raise ValueError("run has no successful execution")
    stl_value = execution.get("stl_path")
    dfam = execution.get("dfam")
    if not stl_value or not dfam:
        raise ValueError("run has no STL or DfAM evidence")

    receipt_path = Path(results_dir) / "runs" / run_id / "receipt.json"
    verdict = judge_print(Path(stl_value), dfam, receipt_path.with_name("part.gcode"))
    receipt["print_verdict"] = verdict
    temporary = receipt_path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    temporary.replace(receipt_path)
    return receipt
