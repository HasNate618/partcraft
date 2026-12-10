"""Per-slice results for every arm: the table the writeup quotes, generated rather than typed.

A single execution rate over a mixed bank is not a result. The five slices answer different
questions, and a model that memorised the sampler's template should be visible as a gap between
``sampled-template`` and ``sampled-human`` rather than hidden inside one number.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from partcraft.compare import rate, verdicts_for
from partcraft.evaluation import load_cases

# The bank's files predate the slice names: the parametric slice is written as ``eval.jsonl``.
SLICE_FILES = {
    "parametric": "eval.jsonl",
    "open": "open.jsonl",
    "sampled-template": "sampled-template.jsonl",
    "sampled-human": "sampled-human.jsonl",
    "refusal": "refusal.jsonl",
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arms", nargs="+")
    parser.add_argument("--cases-dir", type=Path, default=Path("data/cases/eval-v2"))
    parser.add_argument("--results-root", type=Path, default=Path("results/arms"))
    parser.add_argument(
        "--slices",
        nargs="+",
        default=list(SLICE_FILES),
        choices=list(SLICE_FILES),
        help="Which slices to score; an arm that did not face a slice must not be asked about it",
    )
    parser.add_argument("--json", type=Path, default=Path("results/slices.json"))
    parser.add_argument("--markdown", type=Path, default=Path("results/slices.md"))
    args = parser.parse_args(argv)

    slices = {
        name: load_cases(args.cases_dir / SLICE_FILES[name]) for name in args.slices
    }
    report: dict[str, dict] = {}
    for arm in args.arms:
        report[arm] = {}
        for name, cases in slices.items():
            verdicts = verdicts_for(args.results_root / arm, cases)
            executed = rate(verdicts, "exec_ok")
            geometry = rate(verdicts, "geometry_pass")
            print_ready = rate(verdicts, "print_ready")
            report[arm][name] = {
                "n": len(verdicts),
                "exec": executed,
                "geometry": geometry,
                "print_ready": print_ready,
            }

    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(report, indent=2) + "\n")

    def cell(value: float | None) -> str:
        return "—" if value is None else f"{value:.1%}"

    lines = [
        "# Results by slice",
        "",
        "`geometry` and `print-ready` are conditional on the case having checks at all: a",
        "case with nothing to check it against is reported as unscored, not as a failure.",
        "",
        "| arm | slice | n | executes | geometry | print-ready |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for arm, by_slice in report.items():
        for name, values in by_slice.items():
            lines.append(
                f"| {arm} | {name} | {values['n']} | {cell(values['exec'])} "
                f"| {cell(values['geometry'])} | {cell(values['print_ready'])} |"
            )
    args.markdown.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
