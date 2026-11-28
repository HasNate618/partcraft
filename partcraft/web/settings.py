"""Atomic persistence for non-secret dashboard model settings."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

SETTINGS_FILENAME = "dashboard-settings.json"


def load_model_settings(results_dir: Path) -> dict[str, str]:
    path = Path(results_dir) / SETTINGS_FILENAME
    try:
        payload: Any = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(payload, dict):
        return {}
    base_url = payload.get("base_url")
    model = payload.get("model")
    if not isinstance(base_url, str) or not base_url.strip():
        return {}
    if not isinstance(model, str) or not model.strip():
        return {}
    return {"base_url": base_url.strip().rstrip("/"), "model": model.strip()}


def save_model_settings(results_dir: Path, *, base_url: str, model: str) -> None:
    path = Path(results_dir) / SETTINGS_FILENAME
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("w", encoding="utf-8") as handle:
            json.dump({"base_url": base_url, "model": model}, handle, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
        temporary.chmod(0o600)
        temporary.replace(path)
        path.chmod(0o600)
    finally:
        temporary.unlink(missing_ok=True)
