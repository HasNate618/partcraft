"""Score refusals as a measurement of their own, not as failed executions.

Two numbers, both needed before either means anything:

* **refusal accuracy** — of the requests that cannot be built, how many did the model say so about
  instead of emitting a geometry that cannot exist.
* **false refusal rate** — of the requests that can be built, how many did the model decline. A
  model that refuses everything scores 100% on the first number and is useless.

They are reported together and per arm, because a single "execution rate" that mixes them rewards
sycophancy: building a bogus solid for an impossible request looks like success.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from partcraft.compare import verdicts_for
from partcraft.evaluation import load_cases


def _declined(results_dir: Path, case_id: str) -> bool:
    index = results_dir / "runs" / case_id / "curation.json"
    if not index.is_file():
        return False
    payload = json.loads(index.read_text(encoding="utf-8"))
    attempts = payload.get("attempts") or []
    return any(
        isinstance(attempt.get("refusal"), dict) and attempt["refusal"].get("observed")
        for attempt in attempts
    )


def measure(results_dir: Path, feasible, impossible) -> dict:
    verdicts = verdicts_for(results_dir, list(feasible) + list(impossible))
    refused = [verdicts[case.case_id].exec_ok for case in impossible if case.case_id in verdicts]
    false_refusals = [case.case_id for case in feasible if _declined(results_dir, case.case_id)]
    return {
        "n_impossible": len(refused),
        "refusal_accuracy": (sum(refused) / len(refused)) if refused else None,
        "n_feasible": len(feasible),
        "false_refusal_rate": (len(false_refusals) / len(feasible)) if feasible else None,
        "false_refusal_cases": false_refusals[:20],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arms", nargs="+")
    parser.add_argument("--results-root", type=Path, default=Path("results/arms"))
    parser.add_argument("--feasible", type=Path, nargs="+", required=True)
    parser.add_argument("--impossible", type=Path, nargs="+", required=True)
    parser.add_argument("--json", type=Path, default=Path("results/refusal.json"))
    parser.add_argument("--markdown", type=Path, default=Path("results/refusal.md"))
    args = parser.parse_args(argv)

    feasible = [case for path in args.feasible for case in load_cases(path)]
    impossible = [case for path in args.impossible for case in load_cases(path)]
    report = {
        name: measure(args.results_root / name, feasible, impossible) for name in args.arms
    }
    args.json.write_text(json.dumps(report, indent=2) + "\n")

    lines = [
        "# Refusal accuracy and false refusals",
        "",
        "| arm | refusal accuracy | false refusal rate | impossible | feasible |",
        "| --- | --- | --- | --- | --- |",
    ]
    for name, values in report.items():
        accuracy = values["refusal_accuracy"]
        false_rate = values["false_refusal_rate"]
        lines.append(
            f"| {name} | {'n/a' if accuracy is None else f'{accuracy:.1%}'} "
            f"| {'n/a' if false_rate is None else f'{false_rate:.1%}'} "
            f"| {values['n_impossible']} | {values['n_feasible']} |"
        )
    args.markdown.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
