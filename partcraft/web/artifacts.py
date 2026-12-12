"""Validated, allowlisted run artifact access."""

from __future__ import annotations

import copy
import re
from pathlib import Path

RUN_ID_PATTERN = re.compile(r"^[0-9a-f]{32}$")
ALLOWED_ARTIFACTS = {
    "part.step": "application/step",
    "part.stl": "model/stl",
    "part.svg": "image/svg+xml",
    "part.png": "image/png",
    "part.gcode": "text/plain",
    "receipt.json": "application/json",
}


def valid_run_id(run_id: str) -> bool:
    return bool(RUN_ID_PATTERN.fullmatch(run_id))


def artifact_path(results_dir: Path, run_id: str, name: str) -> Path | None:
    if not valid_run_id(run_id) or name not in ALLOWED_ARTIFACTS:
        return None
    path = Path(results_dir) / "runs" / run_id / name
    return path if path.is_file() else None


def artifact_url(run_id: str, name: str) -> str:
    return f"/api/runs/{run_id}/artifacts/{name}"


def sanitize_receipt(receipt: dict, run_id: str, results_dir: Path) -> dict:
    """Return a browser-safe receipt without host filesystem paths."""
    safe = copy.deepcopy(receipt)
    path_fields = (
        ("step_path", "part.step"),
        ("stl_path", "part.stl"),
    )
    executions = [safe.get("execution") or {}]
    executions.extend(safe.get("attempts") or [])
    for execution in executions:
        for field, name in path_fields:
            if execution.get(field):
                execution[field] = artifact_url(run_id, name)
        if execution.get("render_path"):
            # Runs before the renderer switch point at the labelled SVG; current runs at the
            # PNG montage. Keying the artifact name off the recorded suffix keeps both servable.
            render_name = ("part.png" if str(execution["render_path"]).endswith(".png")
                           else "part.svg")
            execution["render_path"] = artifact_url(run_id, render_name)
    verdict = safe.get("print_verdict") or {}
    slicer = verdict.get("slicer") or {}
    configured_root = str(results_dir)
    resolved_root = str(Path(results_dir).resolve())
    roots = sorted(
        (
            value
            for value in {configured_root, resolved_root}
            if value not in {"", ".", ".."} and Path(value).parent != Path(value)
        ),
        key=len,
        reverse=True,
    )
    for field in ("stdout", "stderr"):
        if isinstance(slicer.get(field), str) and roots:
            pattern = "|".join(re.escape(root) for root in roots)
            slicer[field] = re.sub(pattern, "[partcraft-results]", slicer[field])
    return safe
