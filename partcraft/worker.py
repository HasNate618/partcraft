"""Private subprocess entry point: execute one program and emit one JSON object."""

from __future__ import annotations

import ast
import contextlib
import json
import os
import re
import sys
import tempfile
import traceback
from pathlib import Path

# The parent launches this file with -I and passes the repository root explicitly.
REPO_ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(REPO_ROOT))

from partcraft.dfam import check_dfam  # noqa: E402
from partcraft.errors import ErrorInfo  # noqa: E402
from partcraft.measure import measure_solid, result_shape  # noqa: E402
from partcraft.render import render_labelled_svg, render_views_png  # noqa: E402

RECEIPT_PATH = Path(sys.argv[4])


def _emit(payload: dict) -> None:
    """Write the private receipt; model stdout can never corrupt the protocol."""
    try:
        serialized = json.dumps(payload, allow_nan=False)
    except (TypeError, ValueError) as exc:
        serialized = json.dumps(_failure("invalid_solid", "measure", exc), allow_nan=False)
    RECEIPT_PATH.write_text(serialized + "\n", encoding="utf-8")


def _failure(code: str, stage: str, exc: BaseException) -> dict:
    return {
        "ok": False,
        "error": ErrorInfo(
            code=code,
            message=f"{type(exc).__name__}: {exc}",
            stage=stage,
            traceback="".join(traceback.format_exception(exc)),
        ).to_dict(),
    }


def _is_cadquery_value(value: object) -> bool:
    return type(value).__module__.startswith(("cadquery", "OCP"))


def _call_receiver_is_cadquery(source_line: str, local_values: dict) -> bool:
    """Inspect call receivers only, never assignment targets or unrelated locals."""
    try:
        tree = ast.parse(source_line)
    except SyntaxError:
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        receiver = node.func
        while isinstance(receiver, (ast.Attribute, ast.Subscript, ast.Call)):
            if isinstance(receiver, (ast.Attribute, ast.Subscript)):
                receiver = receiver.value
            else:
                receiver = receiver.func
        if isinstance(receiver, ast.Name) and receiver.id in local_values:
            if _is_cadquery_value(local_values[receiver.id]):
                return True
    return False


def _execution_error_code(exc: BaseException) -> str:
    """Classify by traceback evidence, not exception type alone.

    The fixed seven-class taxonomy has no generic "model Python bug" class.
    Such failures fall back to contract_violation at the execute stage: the
    program did not fulfill the executable-output contract. They are not charged
    to CadQuery API or kernel statistics.
    """
    frames = traceback.extract_tb(exc.__traceback__)
    non_harness = [frame for frame in frames if Path(frame.filename) != Path(__file__)]
    deepest = non_harness[-1] if non_harness else None
    deepest_path = deepest.filename if deepest else ""
    in_cadquery = "/cadquery/" in deepest_path or "/OCP/" in deepest_path
    exception_module = type(exc).__module__
    if exception_module.startswith("OCP.") or "/OCP/" in deepest_path:
        return "kernel_exception"
    if isinstance(exc, (AttributeError, TypeError)):
        source_line = deepest.line if deepest else ""
        if in_cadquery or re.search(r"\b(?:cq|cadquery)\s*\.", source_line or ""):
            return "api_hallucination"
        receiver = getattr(exc, "obj", None)
        if receiver is not None and _is_cadquery_value(receiver):
            return "api_hallucination"
        model_frames = [
            frame
            for frame, _ in traceback.walk_tb(exc.__traceback__)
            if Path(frame.f_code.co_filename) != Path(__file__)
        ]
        if model_frames:
            local_values = model_frames[-1].f_locals
            if _call_receiver_is_cadquery(source_line or "", local_values):
                return "api_hallucination"
    return "contract_violation"


def main() -> int:
    program_path = Path(sys.argv[2])
    stl_path = Path(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] else None
    render_path = Path(sys.argv[5]) if len(sys.argv) > 5 and sys.argv[5] else None
    step_path = Path(sys.argv[6]) if len(sys.argv) > 6 and sys.argv[6] else None
    source = program_path.read_text(encoding="utf-8")

    try:
        code = compile(source, str(program_path), "exec")
    except SyntaxError as exc:
        _emit(_failure("syntax_error", "compile", exc))
        return 0

    namespace = {"__name__": "__main__", "__file__": str(program_path)}
    # Model-written print() calls must not corrupt the JSON protocol.
    with contextlib.redirect_stdout(sys.stderr):
        try:
            exec(code, namespace)
        except ImportError as exc:
            _emit(_failure("import_error", "execute", exc))
            return 0
        except (AttributeError, TypeError) as exc:
            _emit(_failure(_execution_error_code(exc), "execute", exc))
            return 0
        except SystemExit as exc:
            _emit(_failure("contract_violation", "execute", exc))
            return 0
        except Exception as exc:
            _emit(_failure(_execution_error_code(exc), "execute", exc))
            return 0

    if "result" not in namespace:
        _emit(
            _failure(
                "contract_violation",
                "contract",
                ValueError("program must assign its final object to `result`"),
            )
        )
        return 0

    try:
        shape = result_shape(namespace["result"])
        measurement = measure_solid(shape)
        if not measurement["valid"] or not measurement["watertight"]:
            raise ValueError(
                "result is not a valid watertight solid "
                f"(valid={measurement['valid']}, watertight={measurement['watertight']})"
            )
        if measurement["volume_mm3"] <= 1e-9:
            raise ValueError(
                "result must have positive volume; "
                f"measured {measurement['volume_mm3']:.12g} mm^3"
            )
        if any(measurement["bbox_mm"][axis] <= 1e-9 for axis in ("x", "y", "z")):
            raise ValueError(
                "result must have nonzero thickness on every axis; "
                f"measured bbox {measurement['bbox_mm']}"
            )
        wall_floor = os.environ.get("PARTCRAFT_MIN_WALL_MM")
        dfam = check_dfam(shape, min_wall_mm=float(wall_floor)) if wall_floor else check_dfam(shape)
    except Exception as exc:
        _emit(_failure("invalid_solid", "measure", exc))
        return 0

    if stl_path is not None:
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix=f".{stl_path.name}.", suffix=".tmp", dir=stl_path.parent, delete=False
            ) as temporary:
                temporary_path = Path(temporary.name)
            shape.exportStl(str(temporary_path), tolerance=0.1, angularTolerance=0.1)
            os.replace(temporary_path, stl_path)
        except Exception as exc:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
            _emit(_failure("kernel_exception", "export", exc))
            return 0

    if step_path is not None:
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix=f".{step_path.name}.", suffix=".tmp", dir=step_path.parent, delete=False
            ) as temporary:
                temporary_path = Path(temporary.name)
            shape.exportStep(str(temporary_path))
            os.replace(temporary_path, step_path)
        except Exception as exc:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
            _emit(_failure("kernel_exception", "export", exc))
            return 0

    if render_path is not None:
        try:
            # A .png path gets the montage the agent loop and judge actually grade; a .svg
            # path is a caller built before the switch (a long-running harness holds its
            # paths in memory across the deploy), and PNG bytes in a .svg file would corrupt
            # every consumer that keys content-type off the suffix.
            if render_path.suffix == ".png":
                render_views_png(shape, measurement, render_path)
            else:
                render_labelled_svg(shape, measurement, render_path)
        except Exception as exc:
            _emit(_failure("kernel_exception", "render", exc))
            return 0

    _emit(
        {
            "ok": True,
            "measurement": measurement,
            "dfam": dfam,
            "stl": str(stl_path) if stl_path is not None else None,
            "render": str(render_path) if render_path is not None else None,
            "step": str(step_path) if step_path is not None else None,
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
