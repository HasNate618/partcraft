"""Deterministic printability signals from a pinned headless PrusaSlicer run."""

from __future__ import annotations

import hashlib
import math
import re
import shutil
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

PROFILE_PATH = Path(__file__).with_name("profiles") / "partcraft-default.ini"

PART_ROLES = {
    "Perimeter",
    "External perimeter",
    "Internal perimeter",
    "Overhang perimeter",
    "Internal infill",
    "Solid infill",
    "Top solid infill",
    "Bottom solid infill",
    "Bridge infill",
    "Internal bridge infill",
    "Gap fill",
    "Thin wall",
}
SUPPORT_ROLES = {
    "Support material",
    "Support material interface",
    "Support for pause",
}
SKIRT_ROLES = {"Skirt/Brim", "Draft shield"}
WIPED_ROLES = {"Wipe tower", "Wipe tower prime"}


def extrusion_roles() -> dict[str, set[str]]:
    return {"part": PART_ROLES, "support": SUPPORT_ROLES, "skirt": SKIRT_ROLES}


def _command_value(line: str, command: str) -> float | None:
    match = re.search(rf"(?:^|\s){command}([-+]?(?:\d+(?:\.\d*)?|\.\d+))", line)
    return float(match.group(1)) if match else None


def _role_bucket(role: str) -> str:
    if role in PART_ROLES:
        return "part"
    if role in SUPPORT_ROLES:
        return "support"
    if role in SKIRT_ROLES:
        return "skirt"
    if role in WIPED_ROLES:
        return "wiped"
    return "other"


def parse_gcode(text: str) -> dict:
    """Integrate positive extrusion by PrusaSlicer's ``;TYPE`` role.

    Handles absolute (M82) and relative (M83) E values, G92 resets, and
    retractions. PrusaSlicer emits an unretract/prime *before* the next TYPE;
    that pending extrusion is attributed to the upcoming role.
    """
    diameter = 1.75
    for line in text.splitlines():
        if line.startswith("; filament_diameter ="):
            diameter = float(line.split("=", 1)[1])
            break

    role = "Custom"
    absolute_e = True
    last_e = 0.0
    pending_filament = 0.0
    pending_prime = False
    filament = {"part": 0.0, "support": 0.0, "skirt": 0.0, "wiped": 0.0, "other": 0.0}
    for raw_line in text.splitlines():
        line = raw_line.split(";", 1)[0].strip()
        comment = raw_line.split(";", 1)[1].strip() if ";" in raw_line else ""
        if comment.startswith("TYPE:"):
            role = comment.removeprefix("TYPE:").strip()
            if pending_filament:
                filament[_role_bucket(role)] += pending_filament
                pending_filament = 0.0
            pending_prime = False
            continue
        if not line:
            continue
        if line == "M82":
            absolute_e = True
            continue
        if line == "M83":
            absolute_e = False
            continue
        if line.startswith("G92"):
            reset = _command_value(line, "E")
            if reset is not None:
                last_e = reset
                pending_prime = True
            continue
        if not (line.startswith("G0 ") or line.startswith("G1 ") or line in {"G0", "G1"}):
            continue
        extrusion = _command_value(line, "E")
        if extrusion is None:
            continue
        delta = extrusion - last_e if absolute_e else extrusion
        last_e = extrusion if absolute_e else last_e + extrusion
        if delta <= 0:
            continue
        # PrusaSlicer unretracts after G92 and before the next TYPE. Hold that
        # positive move until the role is known instead of charging it to the
        # previous feature.
        if pending_prime:
            pending_filament += delta
        else:
            filament[_role_bucket(role)] += delta

    if pending_filament:
        filament[_role_bucket(role)] += pending_filament

    area = math.pi * (diameter / 2) ** 2
    return {
        "filament_diameter_mm": diameter,
        "part_filament_mm": filament["part"],
        "support_filament_mm": filament["support"],
        "skirt_filament_mm": filament["skirt"],
        "part_volume_mm3": filament["part"] * area,
        "support_volume_mm3": filament["support"] * area,
        "support_overhead": (
            filament["support"] / filament["part"] if filament["part"] > 0 else None
        ),
        "extruded_volume_mm3": sum(filament.values()) * area,
        "filament_by_role_mm": filament,
    }


def _duration_seconds(value: str) -> int | None:
    matches = re.findall(r"(\d+)\s*([dhms])", value)
    if not matches:
        return None
    multipliers = {"d": 86400, "h": 3600, "m": 60, "s": 1}
    return sum(int(amount) * multipliers[unit] for amount, unit in matches)


def parse_summary(text: str) -> dict:
    """Parse slicer-owned time, filament, and warning lines verbatim."""
    time_match = re.search(r"estimated printing time \(normal mode\)\s*=\s*([^\n]+)", text)
    filament_match = re.search(r"filament used \[cm3\]\s*=\s*([\d.]+)", text)
    warnings = []
    for line in text.splitlines():
        stripped = line.strip().lstrip(";").strip()
        if stripped.upper().startswith("WARNING:"):
            warnings.append(stripped.removeprefix("WARNING:").removeprefix("warning:").strip())
    return {
        "print_time_seconds": _duration_seconds(time_match.group(1)) if time_match else None,
        "filament_volume_mm3": float(filament_match.group(1)) * 1000 if filament_match else None,
        "warnings": warnings,
    }


def parse_stability_warnings(text: str) -> list[str]:
    """Extract issue names from PrusaSlicer's print-stability warning block."""
    lines = text.splitlines()
    warnings: list[str] = []
    in_block = False
    for raw_line in lines:
        line = raw_line.strip()
        lowered = line.lower()
        if "detected print stability issues" in lowered:
            in_block = True
            continue
        if not in_block:
            continue
        if lowered.startswith("consider enabling supports"):
            break
        if not line or lowered.endswith(".stl"):
            continue
        for issue in line.split(","):
            issue = issue.strip()
            if issue and issue not in warnings:
                warnings.append(issue)
    return warnings


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@lru_cache(maxsize=1)
def slicer_version() -> str:
    executable = shutil.which("prusa-slicer")
    if executable is None:
        raise RuntimeError("prusa-slicer is not on PATH; enter `nix-shell shell.nix`")
    completed = subprocess.run([executable, "--help"], capture_output=True, text=True, timeout=10)
    first_line = (completed.stdout or completed.stderr).splitlines()[0]
    return first_line.removeprefix("PrusaSlicer-").split(" based on", 1)[0]


def slice_stl(stl_path: Path, output_gcode: Path, *, timeout_s: int = 120) -> dict:
    """Slice one STL with the checked-in profile and an isolated user config."""
    executable = shutil.which("prusa-slicer")
    if executable is None:
        raise RuntimeError("prusa-slicer is not on PATH; enter `nix-shell shell.nix`")
    output_gcode.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="partcraft-slicer-") as directory:
        config_home = Path(directory)
        command = [
            executable,
            # One thread per slicer: with several slicing at once the default "use every core"
            # behaviour puts every instance on the same CPUs and turns slicing into the bottleneck
            # for the whole pool.
            "--threads",
            "1",
            "--load",
            str(PROFILE_PATH),
            "--export-gcode",
            "--output",
            str(output_gcode),
            str(stl_path),
        ]
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            env={
                "HOME": str(config_home),
                "XDG_CONFIG_HOME": str(config_home),
                "PATH": "/usr/bin:/bin",
            },
        )
    return {
        "returncode": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
        "gcode_path": str(output_gcode),
    }


def judge_print(stl_path: Path, dfam: dict, output_gcode: Path) -> dict:
    """Combine DfAM and slicer evidence into one conservative verdict."""
    sliced = slice_stl(stl_path, output_gcode)
    warnings = list(dfam.get("hard_warnings", []))
    if sliced["returncode"] != 0:
        warnings.append(f"PrusaSlicer exited with status {sliced['returncode']}")
    gcode_exists = output_gcode.is_file() and output_gcode.stat().st_size > 0
    if not gcode_exists:
        warnings.append("PrusaSlicer produced no G-code")

    metrics = parse_gcode(output_gcode.read_text()) if gcode_exists else {}
    summary = parse_summary(output_gcode.read_text()) if gcode_exists else {}
    warnings.extend(summary.get("warnings", []))
    stability_warnings = []
    for stream_name in ("stdout", "stderr"):
        for line in sliced[stream_name].splitlines():
            if "outside of the print volume" in line.lower():
                warnings.append(line.strip())
        for issue in parse_stability_warnings(sliced[stream_name]):
            if issue not in stability_warnings:
                stability_warnings.append(issue)
    warnings.extend(f"PrusaSlicer stability: {issue}" for issue in stability_warnings)

    return {
        "print_ready": (
            sliced["returncode"] == 0 and gcode_exists and dfam.get("dfam_pass", False)
        ) and not warnings,
        "hard_warnings": warnings,
        "stability_warnings": stability_warnings,
        "gcode_bytes": output_gcode.stat().st_size if gcode_exists else 0,
        "dfam": dfam,
        "metrics": metrics,
        "print_time_seconds": summary.get("print_time_seconds"),
        "filament_volume_mm3": summary.get("filament_volume_mm3"),
        "support_overhead": metrics.get("support_overhead"),
        "slicer": {
            "version": slicer_version(),
            "profile_sha256": _sha256(PROFILE_PATH),
            "stl_sha256": _sha256(stl_path),
            "gcode_sha256": _sha256(output_gcode) if gcode_exists else None,
            "returncode": sliced["returncode"],
            "stdout": sliced["stdout"],
            "stderr": sliced["stderr"],
        },
    }
