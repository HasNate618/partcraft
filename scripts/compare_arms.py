"""Assemble the ladder: every arm on the same frozen bank, compared to one baseline.

One arm's score is an anecdote. Four arms scored on the same 235 cases, each compared to the base
model on the cases they both answered, is an argument -- and it is the artifact the write-up and the
model card are built from.

Two rules the output obeys, both learned the hard way:

* Every rate carries its `n`. A conditional rate measured on eleven cases is not the same claim as
  one measured on 235, and printing them identically is how a benchmark lies without lying.
* End-to-end and conditional rows are both printed. The first says whether the product works; the
  second says whether it works for the cases where it can be judged. A model can win one and lose
  the other, and that is the interesting case.

Usage:

    python scripts/compare_arms.py --baseline base-qwen35-4b \
        sft-v2-qwen35-4b sft-dpo-qwen35-4b tuned-qwen35-4b-repair3
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from partcraft.compare import (
    CaseVerdict,
    Comparison,
    compare,
    end_to_end,
    failure_breakdown,
    rate,
    verdicts_for,
    write_markdown,
)
from partcraft.evaluation import load_cases

# The v2 bank, which is held out from the v2 corpus. The Run 1 files are still on disk and still
# scored by their own scripts, but defaulting to them compared a v2 model against v1 cases. The 11
# refusal cases inside this file are reported by refusal_report.py; they are not wins or losses.
DEFAULT_CASES = ("data/cases/eval-v2/prompts.jsonl",)


def metrics_of(verdicts: dict[str, CaseVerdict]) -> dict[str, float | None]:
    return {
        "exec_ok": rate(verdicts, "exec_ok"),
        "geometry_pass": rate(verdicts, "geometry_pass"),
        "print_ready": rate(verdicts, "print_ready"),
    }


def ladder_lines(arms: dict[str, dict[str, CaseVerdict]], baseline: str, cases) -> list[str]:
    """The summary table: one row per arm, unconditional and conditional rates side by side."""
    lines = [
        "| arm | executes | geometry (scored cases) | print-ready (scored cases) | unscored |",
        "| --- | --- | --- | --- | --- |",
    ]
    ordered = [baseline] + sorted(name for name in arms if name != baseline)
    for name in ordered:
        verdicts = arms[name]
        total = len(verdicts)
        executed = sum(1 for verdict in verdicts.values() if verdict.exec_ok)
        geometry, geometry_n, _ = end_to_end(verdicts, "geometry_pass")
        printable, printable_n, unscored = end_to_end(verdicts, "print_ready")
        lines.append(
            f"| {name}{' (baseline)' if name == baseline else ''} "
            f"| {executed / total:.1%} ({executed}/{total}) "
            f"| {geometry / geometry_n:.1%} ({geometry}/{geometry_n}) "
            f"| {printable / printable_n:.1%} ({printable}/{printable_n}) "
            f"| {unscored} |"
        )
    return lines


def failure_lines(results_root: Path, arms: dict[str, dict[str, CaseVerdict]], cases) -> list[str]:
    codes: dict[str, int] = {}
    table: dict[str, dict[str, int]] = {}
    for name in arms:
        breakdown = failure_breakdown(results_root / name, cases)
        table[name] = {f"{code}@{stage}": count for (code, stage), count in breakdown.items()}
        for key in table[name]:
            codes[key] = 0
    lines = ["| failure (code@stage) | " + " | ".join(table) + " |"]
    lines.append("| --- | " + " | ".join("---:" for _ in table) + " |")
    for key in sorted(codes, key=lambda k: -sum(row.get(k, 0) for row in table.values())):
        cells = " | ".join(str(table[name].get(key, 0)) for name in table)
        lines.append(f"| {key} | {cells} |")
    return lines


def covers_whole_bank(results_root: Path, name: str, cases) -> bool:
    """An arm belongs in the ladder only if it answered the whole frozen bank.

    A dev-selected checkpoint leaves a directory full of dev answers and none for eval; scoring it
    against the eval bank fails outright, and counting its missing cases as failures would smear a
    selection run into the headline table.
    """
    runs = results_root / name / "runs"
    if not runs.is_dir():
        return False
    # Counting directories was not the question: 72 dev answers are more than 48 eval cases, so a
    # dev-selection run passed the count and then crashed on the first missing eval case. The arm
    # has to have answered *these* cases.
    present = {path.parent.name for path in runs.glob("*/curation.json")}
    return {case.case_id for case in cases}.issubset(present)


def build_report(names: list[str], baseline: str, results_root: Path, cases) -> tuple[str, dict]:
    arms: dict[str, dict[str, CaseVerdict]] = {
        name: verdicts_for(results_root / name, cases) for name in names
    }
    lines = ["# PartCraft benchmark", ""]
    lines.append(
        f"Frozen bank: {len(cases)} cases. Every arm answers the same prompts under the same "
        "decoding settings; only the model differs."
    )
    lines.append("")
    lines.extend(ladder_lines(arms, baseline, cases))
    lines.append("")
    lines.append("## Failure shape")
    lines.append("")
    lines.append(
        "`code@stage` separates a reply that broke the output contract (`contract@contract`) from "
        "a program that called CadQuery wrongly (`contract_violation@execute`). Different causes, "
        "different fixes."
    )
    lines.append("")
    lines.extend(failure_lines(results_root, arms, cases))
    lines.append("")

    comparisons: list[Comparison] = []
    for name in names:
        if name == baseline:
            continue
        comparisons.append(compare(arms[baseline], arms[name], a_name=baseline, b_name=name))
    temporary = Path(results_root) / ".comparison.tmp.md"
    write_markdown(comparisons, temporary)
    body = temporary.read_text().split("\n", 2)[2]
    temporary.unlink()
    lines.append("## Paired comparisons")
    lines.append("")
    lines.extend(body.strip().splitlines())
    lines.append("")
    return "\n".join(lines) + "\n", {
        "baseline": baseline,
        "cases": len(cases),
        "arms": {
            name: {
                "metrics": metrics_of(arms[name]),
                "failures": {
                    f"{code}@{stage}": count
                    for (code, stage), count in failure_breakdown(
                        results_root / name, cases
                    ).items()
                },
            }
            for name in names
        },
        "comparisons": [comparison.to_dict() for comparison in comparisons],
    }


def cases_of(paths) -> list:
    cases = []
    for path in paths:
        cases.extend(load_cases(path))
    return cases


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arms", nargs="+", help="arm directory names under --results-root")
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--results-root", type=Path, default=Path("results/arms"))
    parser.add_argument("--cases", type=Path, nargs="+", default=[Path(p) for p in DEFAULT_CASES])
    parser.add_argument("--markdown", type=Path, default=Path("results/benchmark.md"))
    parser.add_argument("--json", type=Path, default=Path("results/benchmark.json"))
    arguments = parser.parse_args(argv)

    if arguments.baseline not in arguments.arms:
        parser.error(f"the baseline {arguments.baseline} must be one of the arms")
    arguments.arms = [
        name
        for name in arguments.arms
        if covers_whole_bank(arguments.results_root, name, cases_of(arguments.cases))
    ]
    if arguments.baseline not in arguments.arms:
        parser.error("the baseline directory has no eval answers")
    cases = cases_of(arguments.cases)
    text, payload = build_report(arguments.arms, arguments.baseline, arguments.results_root, cases)
    arguments.markdown.parent.mkdir(parents=True, exist_ok=True)
    arguments.markdown.write_text(text)
    arguments.json.write_text(json.dumps(payload, indent=2) + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
