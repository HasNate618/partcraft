"""Run untrusted model output in a bounded subprocess and parse its receipt."""

from __future__ import annotations

import json
import os
import resource
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from partcraft.contract import OutputContractError, extract_program
from partcraft.errors import ErrorInfo

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKER = Path(__file__).with_name("worker.py")


@dataclass(frozen=True)
class ExecutionResult:
    ok: bool
    elapsed_s: float
    measurement: dict | None
    dfam: dict | None
    error: dict | None
    stderr: str
    stl_path: str | None
    render_path: str | None = None
    step_path: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def _limits(memory_mb: int, cpu_seconds: int) -> None:
    """Apply conservative OS limits inside the child, before exec."""
    memory_bytes = memory_mb * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (memory_bytes, memory_bytes))
    resource.setrlimit(resource.RLIMIT_CPU, (max(cpu_seconds * 4, cpu_seconds + 10),) * 2)
    resource.setrlimit(resource.RLIMIT_FSIZE, (64 * 1024 * 1024, 64 * 1024 * 1024))
    resource.setrlimit(resource.RLIMIT_NOFILE, (256, 256))


def execute(
    program: str,
    *,
    timeout_s: int = 60,
    memory_mb: int = 4096,
    export_stl: bool = False,
    stl_path: Path | None = None,
    render_path: Path | None = None,
    step_path: Path | None = None,
    model_output: bool = False,
    min_wall_mm: float | None = None,
) -> ExecutionResult:
    """Execute one CadQuery program.

    This is an isolation boundary for accidents, not a sandbox for adversarial
    code. A future hardening step can run this same subprocess under bwrap.
    """
    started = time.monotonic()
    if model_output:
        try:
            program = extract_program(program)
        except OutputContractError as exc:
            error = ErrorInfo(
                code="contract_violation",
                message=str(exc),
                stage="contract",
            )
            return ExecutionResult(
                False, time.monotonic() - started, None, None, error.to_dict(), "", None
            )
    with tempfile.TemporaryDirectory(prefix="partcraft-exec-") as directory:
        workdir = Path(directory)
        stl_path = Path(stl_path).resolve() if stl_path is not None else None
        if export_stl and stl_path is None:
            raise ValueError("export_stl=True requires a persistent stl_path")
        if stl_path is not None and not export_stl:
            raise ValueError("stl_path requires export_stl=True")
        render_path = Path(render_path).resolve() if render_path is not None else None
        step_path = Path(step_path).resolve() if step_path is not None else None
        if step_path is not None:
            step_path.parent.mkdir(parents=True, exist_ok=True)
        receipt_path = workdir / "receipt.json"
        program_path = workdir / "program.py"
        program_path.write_text(program, encoding="utf-8")
        if stl_path is not None:
            stl_path.parent.mkdir(parents=True, exist_ok=True)
        if render_path is not None:
            render_path.parent.mkdir(parents=True, exist_ok=True)

        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(workdir),
            "TMPDIR": str(workdir),
            "LANG": "C.UTF-8",
            "LC_ALL": "C.UTF-8",
            "PYTHONDONTWRITEBYTECODE": "1",
            # OCP's manylinux wheel needs the graphical libraries supplied by
            # shell.nix on NixOS; no ambient Python paths are inherited.
            "LD_LIBRARY_PATH": os.environ.get("LD_LIBRARY_PATH", ""),
            # Font config for the renderer's rasteriser: without these the worker's resvg
            # maps sans-serif to a missing Arial and every view label rasterises blank.
            "PARTCRAFT_FONT_DIR": os.environ.get("PARTCRAFT_FONT_DIR", ""),
            "PARTCRAFT_FONT_FAMILY": os.environ.get("PARTCRAFT_FONT_FAMILY", ""),
        }
        if min_wall_mm is not None:
            # A living hinge is thin by design, so the floor that judges walls would fail it.
            env["PARTCRAFT_MIN_WALL_MM"] = f"{min_wall_mm:g}"
        command = [
            sys.executable,
            "-I",
            str(WORKER),
            str(REPO_ROOT),
            str(program_path),
            str(stl_path) if stl_path else "",
            str(receipt_path),
            str(render_path) if render_path else "",
            str(step_path) if step_path else "",
        ]
        process = subprocess.Popen(
            command,
            cwd=workdir,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
            preexec_fn=lambda: _limits(memory_mb, timeout_s + 1),
        )
        timed_out = False
        try:
            _, stderr = process.communicate(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                # The child completed between the timeout and the kill.
                pass
            _, stderr = process.communicate()

        elapsed = time.monotonic() - started
        payload = None
        if receipt_path.exists():
            try:
                payload = json.loads(receipt_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                payload = None

        if payload is None:
            signal_number = -process.returncode if process.returncode < 0 else None
            if timed_out or signal_number in {signal.SIGKILL, signal.SIGXCPU}:
                message = (
                    f"program exceeded the {timeout_s}s wall-clock limit"
                    if timed_out
                    else f"worker was terminated by signal {signal_number}"
                )
                error = ErrorInfo(code="timeout", message=message, stage="execute")
            elif signal_number in {signal.SIGABRT, signal.SIGSEGV}:
                error = ErrorInfo(
                    code="kernel_exception",
                    message=(
                        f"worker terminated by signal {signal_number}; possible native/kernel "
                        f"failure or the {memory_mb} MB memory limit"
                    ),
                    stage="execute",
                )
            else:
                error = ErrorInfo(
                    code="contract_violation",
                    message="worker exited without writing a valid receipt",
                    stage="protocol",
                )
            return ExecutionResult(False, elapsed, None, None, error.to_dict(), stderr, None)

        return ExecutionResult(
            ok=bool(payload.get("ok")),
            elapsed_s=elapsed,
            measurement=payload.get("measurement"),
            dfam=payload.get("dfam"),
            error=payload.get("error"),
            stderr=stderr,
            stl_path=payload.get("stl"),
            render_path=payload.get("render"),
            step_path=payload.get("step"),
        )
