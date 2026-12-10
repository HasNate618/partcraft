"""Render every case in the merged training corpus from the geometry its run already exported.

``data/sft/corpus-v2.jsonl`` is the merge of 21 teacher runs and carries no geometry: the STEP
files stay in the run trees. This script resolves each row back to its case directory (the local
run first, then the ``results/merged-geometry`` mirror of runs produced on another machine),
picks the attempt whose program is byte-identical to the row's final ``build`` call, and draws
the 4-view card next to nothing at all -- output goes to ``results/merged-renders/<case>/`` so
the corpus view never has to write into a run tree that another process may still be finishing.

Rendering is the expensive part (OpenCascade HLR), so it runs in a process pool and writes a
renderer-version stamp next to each PNG: a re-run skips every current card, which makes the
sweep resumable after a Ctrl-C or a reboot.

Run it inside the dev shell so ``resvg`` is on PATH::

    nix develop -c uv run python scripts/build_merged_corpus_view.py --only-final -j 16
    nix develop -c uv run python scripts/build_merged_corpus_view.py --all-attempts -j 16
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import pathlib
import sys
from collections import Counter

DEFAULT_CORPUS = pathlib.Path("data/sft/corpus-v2.jsonl")
DEFAULT_RUNS = pathlib.Path("results/runs")
DEFAULT_MIRROR = pathlib.Path("results/merged-geometry")
DEFAULT_OUT = pathlib.Path("results/merged-renders")


def final_program(row: dict) -> str | None:
    """The program from the row's last ``build`` tool call, which is what the run kept."""
    program = None
    for message in row.get("messages") or []:
        for call in message.get("tool_calls") or []:
            function = call.get("function") or {}
            if function.get("name") != "build":
                continue
            try:
                arguments = json.loads(function.get("arguments") or "{}")
            except json.JSONDecodeError:
                continue
            if arguments.get("program"):
                program = str(arguments["program"])
    return program


def case_dir(run: str, case_id: str, runs: pathlib.Path, mirror: pathlib.Path):
    for base in (runs, mirror):
        candidate = base / run / case_id
        if candidate.is_dir() and any(candidate.glob("attempt-*.step")):
            return candidate
    return None


def plan(corpus: pathlib.Path, runs: pathlib.Path, mirror: pathlib.Path,
         *, all_attempts: bool) -> list[tuple[str, pathlib.Path, pathlib.Path]]:
    """(case_id, step, png) tasks, the row's own attempt first so the dashboard fills early."""
    primary: list[tuple[str, pathlib.Path, pathlib.Path]] = []
    extra: list[tuple[str, pathlib.Path, pathlib.Path]] = []
    for line in corpus.open():
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        case_id = str(row["case_id"])
        directory = case_dir(row.get("source_run", ""), case_id, runs, mirror)
        if directory is None:
            print(f"  no geometry: {case_id}", file=sys.stderr)
            continue
        target = final_program(row) or ""
        steps = sorted(directory.glob("attempt-*.step"))
        if not steps:
            continue
        # A row's final ``build`` can name an attempt whose STEP was never exported (the build
        # failed, or the agent answered from a good earlier build). Only a program that also has
        # geometry can be drawn, so match inside that set and otherwise take the newest STEP --
        # pointing the sweep at a missing attempt-N.step is what produced every
        # "STEP File could not be loaded" in the first run.
        steps_by_index = {step.stem: step for step in steps}
        chosen: pathlib.Path | None = None
        for script in sorted(directory.glob("attempt-*.py")):
            if script.stem not in steps_by_index:
                continue
            try:
                if script.read_text().strip() == target.strip():
                    chosen = steps_by_index[script.stem]
                    break
            except OSError:
                continue
        if chosen is None:
            chosen = steps[-1]
        primary.append((case_id, chosen,
                        DEFAULT_OUT / case_id / chosen.with_suffix(".png").name))
        if all_attempts:
            for step in steps:
                if step == chosen:
                    continue
                extra.append((case_id, step, DEFAULT_OUT / case_id / step.with_suffix(".png").name))
    return primary + extra


def _shape_as_mesh(step: pathlib.Path):
    """Rebuild an attempt as a compound of triangles when HLR rejects its B-splines.

    A handful of exports contain spline knots OpenCascade's hidden-line projector refuses
    (``BSpline curve: Knots interval values too close``). The same attempt always has an STL
    beside it, and triangles project without that failure; the card is slightly faceted but it
    is the actual geometry, not a substitute drawing.
    """
    import cadquery as cq
    from OCP.BRep import BRep_Builder
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon
    from OCP.gp import gp_Pnt
    from OCP.RWStl import RWStl
    from OCP.TopoDS import TopoDS_Compound

    stl = step.with_suffix(".stl")
    if not stl.is_file():
        return None
    triangulation = RWStl.ReadFile_s(str(stl))
    builder = BRep_Builder()
    compound = TopoDS_Compound()
    builder.MakeCompound(compound)

    def point(index: int) -> gp_Pnt:
        node = triangulation.Node(index)
        return gp_Pnt(node.X(), node.Y(), node.Z())

    for index in range(1, triangulation.NbTriangles() + 1):
        a, b, c = triangulation.Triangle(index).Get()
        polygon = BRepBuilderAPI_MakePolygon()
        for node in (a, b, c):
            polygon.Add(point(node))
        polygon.Close()
        builder.Add(compound, BRepBuilderAPI_MakeFace(polygon.Wire()).Face())
    return cq.Shape.cast(compound)


def render_one(task: tuple[str, pathlib.Path, pathlib.Path]) -> str:
    """Draw one card; returns a short outcome word for the tally."""
    import cadquery as cq

    from partcraft.render import MONTAGE_VERSION, render_views_png

    _case_id, step, png = task
    stamp = png.with_suffix(".png.render")
    try:
        if (
            png.is_file()
            and stamp.is_file()
            and stamp.read_text().strip() == str(MONTAGE_VERSION)
            and png.stat().st_mtime >= step.stat().st_mtime
        ):
            return "current"
    except OSError:
        pass
    png.parent.mkdir(parents=True, exist_ok=True)
    outcome = "rendered"
    try:
        shape = cq.importers.importStep(str(step)).val()
        box = shape.BoundingBox()
        render_views_png(shape, {"bbox_mm": {"x": box.xlen, "y": box.ylen, "z": box.zlen}}, png)
    except Exception as error:  # noqa: BLE001 - fall back to the mesh before giving up
        try:
            shape = _shape_as_mesh(step)
            if shape is None:
                return f"failed: {type(error).__name__}: {str(error)[:100]}"
            box = shape.BoundingBox()
            render_views_png(shape, {"bbox_mm": {"x": box.xlen, "y": box.ylen, "z": box.zlen}}, png)
            outcome = "rendered-mesh"
        except Exception as mesh_error:  # noqa: BLE001 - one bad export must not stop the sweep
            return f"failed: {type(mesh_error).__name__}: {str(mesh_error)[:100]}"
    stamp.write_text(f"{MONTAGE_VERSION}\n")
    return outcome


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=pathlib.Path, default=DEFAULT_CORPUS)
    parser.add_argument("--runs", type=pathlib.Path, default=DEFAULT_RUNS)
    parser.add_argument("--mirror", type=pathlib.Path, default=DEFAULT_MIRROR)
    parser.add_argument("--out", type=pathlib.Path, default=DEFAULT_OUT)
    parser.add_argument("--only-final", action="store_true",
                        help="render only the attempt each training row was built from")
    parser.add_argument("--all-attempts", action="store_true",
                        help="also render every other attempt in the case directory")
    parser.add_argument("-j", "--jobs", type=int, default=min(16, mp.cpu_count()))
    args = parser.parse_args(argv)

    tasks = plan(args.corpus, args.runs, args.mirror, all_attempts=args.all_attempts
                 and not args.only_final)
    print(f"{len(tasks)} cards to draw with {args.jobs} workers", flush=True)
    counts: Counter = Counter()
    done = 0
    with mp.Pool(args.jobs) as pool:
        for outcome in pool.imap_unordered(render_one, tasks, chunksize=1):
            counts[outcome] += 1
            done += 1
            if done % 50 == 0 or done == len(tasks):
                print(f"  {done}/{len(tasks)}  {dict(counts)}", flush=True)
    for outcome, count in counts.most_common():
        print(f"{outcome:<28} {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
