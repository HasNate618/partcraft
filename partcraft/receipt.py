"""Durable run receipts, cross-request measurements, and evidence tables."""

from __future__ import annotations

import json
import uuid
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from partcraft.executor import ExecutionResult

SCHEMA_VERSION = 3


def _receipt_path(results_dir: Path, run_id: str) -> Path:
    return Path(results_dir) / "runs" / run_id / "receipt.json"


def save_receipt(
    results_dir: Path,
    *,
    prompt: str,
    execution: ExecutionResult,
    print_verdict: dict | None = None,
    metadata: dict | None = None,
    run_id: str | None = None,
    attempts: list[ExecutionResult] | None = None,
    attempt_transcripts: list[dict] | None = None,
    retry: dict | None = None,
) -> dict:
    """Persist one complete run and return its reference."""
    run_id = run_id or uuid.uuid4().hex
    path = _receipt_path(Path(results_dir), run_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    receipt = {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id,
        "created_at": datetime.now(UTC).isoformat(),
        "prompt": prompt,
        "metadata": metadata or {},
        "execution": asdict(execution),
        "attempts": [asdict(attempt) for attempt in attempts] if attempts else [],
        "attempt_transcripts": attempt_transcripts or [],
        "retry": retry,
        "print_verdict": print_verdict,
    }
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False) + "\n")
    temporary.replace(path)
    return {"run_id": run_id, "path": str(path), "receipt": receipt}


def load_receipt(results_dir: Path, run_id: str) -> dict:
    path = _receipt_path(Path(results_dir), run_id)
    try:
        return json.loads(path.read_text())
    except FileNotFoundError as exc:
        raise KeyError(f"unknown run: {run_id}") from exc


def load_measurement(results_dir: Path, run_id: str) -> dict:
    """Return a prior run's measurements for a follow-up part request."""
    receipt = load_receipt(results_dir, run_id)
    measurement = receipt.get("execution", {}).get("measurement")
    if measurement is None:
        raise KeyError(f"run has no measurement: {run_id}")
    return measurement


def carryover_prompt(results_dir: Path, run_id: str, instruction: str) -> str:
    """Build a follow-up prompt with measured facts, never inferred intent."""
    measurement = load_measurement(results_dir, run_id)
    return (
        f"{instruction}\n"
        "Measurements from the previous part (JSON; use these as construction inputs):\n"
        f"{json.dumps(measurement, sort_keys=True)}"
    )


def _rate(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def dump_evidence(results_dir: Path) -> list[Path]:
    """Regenerate summary JSON and Markdown solely from persisted receipts."""
    results_dir = Path(results_dir)
    receipts = []
    for path in sorted((results_dir / "runs").glob("*/receipt.json")):
        try:
            receipt = json.loads(path.read_text())
            execution = receipt["execution"]
            if not isinstance(execution, dict) or "ok" not in execution:
                raise TypeError("execution must be an object with an ok field")
            metadata = receipt.get("metadata", {})
            if not isinstance(metadata, dict):
                raise TypeError("metadata must be an object")
            verdict = receipt.get("print_verdict")
            if verdict is not None and (
                not isinstance(verdict, dict) or "print_ready" not in verdict
            ):
                raise TypeError("print_verdict must contain print_ready")
            error = execution.get("error")
            if error is not None and (not isinstance(error, dict) or "code" not in error):
                raise TypeError("execution error must contain a code")
            receipts.append(receipt)
        except (json.JSONDecodeError, OSError, KeyError, TypeError) as exc:
            raise ValueError(f"corrupt receipt: {path}") from exc
    total = len(receipts)
    executed = sum(bool(receipt["execution"]["ok"]) for receipt in receipts)
    judged = [receipt for receipt in receipts if receipt.get("print_verdict") is not None]
    ready = sum(bool(receipt["print_verdict"]["print_ready"]) for receipt in judged)
    errors: dict[str, int] = {}
    arms: dict[str, dict[str, int]] = {}
    for receipt in receipts:
        arm = str(receipt.get("metadata", {}).get("arm", "unlabelled"))
        arm_counts = arms.setdefault(arm, {"runs": 0, "exec": 0, "print_ready": 0, "judged": 0})
        arm_counts["runs"] += 1
        arm_counts["exec"] += bool(receipt["execution"]["ok"])
        if receipt.get("print_verdict") is not None:
            arm_counts["judged"] += 1
            arm_counts["print_ready"] += bool(receipt["print_verdict"]["print_ready"])
        error = receipt["execution"].get("error")
        if error:
            code = error["code"]
            errors[code] = errors.get(code, 0) + 1

    summary = {
        "schema_version": SCHEMA_VERSION,
        "runs": total,
        "executed": executed,
        "exec_rate": _rate(executed, total),
        "judged": len(judged),
        "print_ready": ready,
        "print_ready_rate": _rate(ready, len(judged)),
        "errors": dict(sorted(errors.items())),
        "arms": dict(sorted(arms.items())),
    }
    json_path = results_dir / "summary.json"
    markdown_path = results_dir / "summary.md"
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    lines = [
        "# PartCraft evidence",
        "",
        f"Runs: {total}  ",
        f"Execution rate: {summary['exec_rate']}  ",
        f"Print-ready rate (judged only): {summary['print_ready_rate']}",
        "",
        "| Arm | Runs | Executed | Judged | Print-ready |",
        "|---|---:|---:|---:|---:|",
    ]
    for arm, counts in sorted(arms.items()):
        lines.append(
            f"| {arm} | {counts['runs']} | {counts['exec']} | "
            f"{counts['judged']} | {counts['print_ready']} |"
        )
    markdown_path.write_text("\n".join(lines) + "\n")
    return [json_path, markdown_path]
