"""Generate the dashboard's measured mounting-plate sample.

This is a UI fixture, not an eval fixture. Run from the repository root:
    nix develop -c uv run python prototypes/cad-viewer/samples/mounting-plate.py
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import cadquery as cq

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from partcraft.dfam import check_dfam  # noqa: E402
from partcraft.measure import measure_solid  # noqa: E402
from partcraft.print_judge import judge_print  # noqa: E402
from partcraft.render import render_labelled_svg  # noqa: E402

OUT = Path(__file__).resolve().parent
RUN_ID = "a" * 32
PROMPT = (
    "Mounting plate, 40 by 40 by 6 mm. Four 4 mm through holes on a 20 mm "
    "square pattern, R2 fillet on the top edges."
)


def repository_relative(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def portable_slicer_output(text: str) -> str:
    """Remove generation-host paths while preserving the slicer's evidence."""
    return text.replace(f"{ROOT}{os.sep}", "").replace(f"{ROOT.as_posix()}/", "")


def build_shape() -> cq.Shape:
    part = (
        cq.Workplane("XY")
        .box(40, 40, 6, centered=(True, True, False))
        .faces(">Z")
        .edges()
        .fillet(2)
        .faces(">Z")
        .workplane()
        .pushPoints([(-10, -10), (-10, 10), (10, -10), (10, 10)])
        .hole(4)
    )
    return part.val()


def main() -> None:
    shape = build_shape()
    measurement = measure_solid(shape)
    dfam = check_dfam(shape)

    step_path = OUT / "part.step"
    stl_path = OUT / "part.stl"
    svg_path = OUT / "part.svg"
    gcode_path = OUT / "part.gcode"

    shape.exportStep(str(step_path))
    shape.exportStl(str(stl_path), tolerance=0.05, angularTolerance=0.1)
    render_labelled_svg(shape, measurement, svg_path)
    verdict = judge_print(stl_path, dfam, gcode_path)
    if verdict:
        for stream in ("stdout", "stderr"):
            verdict["slicer"][stream] = portable_slicer_output(verdict["slicer"][stream])

    execution = {
        "ok": True,
        "elapsed_s": 0.0,
        "measurement": measurement,
        "dfam": dfam,
        "error": None,
        "stderr": "",
        "stl_path": repository_relative(stl_path),
        "render_path": repository_relative(svg_path),
        "step_path": repository_relative(step_path),
    }
    receipt = {
        "schema_version": 3,
        "run_id": RUN_ID,
        "created_at": "2026-11-26T00:00:00Z",
        "prompt": PROMPT,
        "metadata": {
            "source": "dashboard-mock",
            "title": "Mounting plate",
            "messages": [{"role": "user", "content": PROMPT}],
            "parent_run_id": None,
        },
        "execution": execution,
        "attempts": [execution],
        "attempt_transcripts": [
            {
                "program": Path(__file__).read_text(encoding="utf-8"),
                "feedback": None,
            }
        ],
        "retry": None,
        "print_verdict": verdict,
    }
    (OUT / "receipt.json").write_text(
        json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )

    print(f"wrote {step_path}")
    print(f"bbox_mm={measurement['bbox_mm']}")
    print(f"holes={measurement['hole_count']} faces={measurement['face_count']}")
    print(f"print_ready={verdict['print_ready']}")


if __name__ == "__main__":
    main()
