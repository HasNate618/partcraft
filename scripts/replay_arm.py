"""Judge a model arm from answers generated elsewhere.

Generation needs a GPU; judging needs the kernel and the slicer. Keeping them apart means the
benchmark is scored by exactly the code that judged the training corpus, and a rented box needs no
CAD stack, no oracle, and no credentials.

The input is the JSONL written by ``generate_on_box.py``: one recorded answer per case, verbatim.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from partcraft.arms import Arm, run_case
from partcraft.evaluation import load_cases
from partcraft.teacher import TeacherResponse


def load_answers(path: Path) -> dict[str, dict]:
    answers: dict[str, dict] = {}
    for line in Path(path).read_text().splitlines():
        if line.strip():
            row = json.loads(line)
            answers[row["case_id"]] = row
    return answers


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, nargs="+", required=True)
    parser.add_argument("--responses", type=Path, required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--endpoint", default="recorded")
    parser.add_argument("--model", default="recorded")
    parser.add_argument("--results-root", type=Path, default=Path("results/arms"))
    parser.add_argument(
        "--split",
        default="eval",
        choices=("eval", "dev"),
        help="which frozen bank the responses answer; checkpoint selection uses dev, never eval",
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument(
        "--allow-partial",
        action="store_true",
        help="judge the cases that have answers, so a run still in flight can be inspected",
    )
    arguments = parser.parse_args(argv)

    cases = []
    for path in arguments.cases:
        cases.extend(load_cases(path))
    if arguments.limit:
        cases = cases[: arguments.limit]
    unknown = [case.case_id for case in cases if case.split != arguments.split]
    if unknown:
        parser.error(f"{len(unknown)} cases are not in the {arguments.split} split")

    answers = load_answers(arguments.responses)
    missing = [case.case_id for case in cases if case.case_id not in answers]
    if missing and not arguments.allow_partial:
        parser.error(f"{len(missing)} cases have no recorded answer (first: {missing[0]})")
    if missing:
        print(f"judging {len(cases) - len(missing)} cases; {len(missing)} still generating")
        cases = [case for case in cases if case.case_id in answers]

    arm = Arm(name=arguments.name, endpoint=arguments.endpoint, model=arguments.model)
    settings = {**arm.settings(), "responses": str(arguments.responses)}
    results_dir = arguments.results_root / arguments.name
    print(f"arm {arm.name}: {len(cases)} cases, answers from {arguments.responses}")

    tallies: dict[str, int] = {}
    for count, case in enumerate(cases, start=1):
        row = answers[case.case_id]
        response = TeacherResponse(
            content=row.get("content") or "",
            usage=row.get("usage") or {},
            latency_s=float(row.get("latency_s") or 0.0),
            finish_reason=row.get("finish_reason"),
            seed_sent=row.get("seed_sent"),
        )
        payload = run_case(
            case,
            lambda prompt, response=response: response,
            results_dir,
            settings=settings,
            resume=True,
        )
        status = str(payload.get("status", "unknown"))
        tallies[status] = tallies.get(status, 0) + 1
        if count % 25 == 0 or count == len(cases):
            print(f"  {count}/{len(cases)} {status}")
    (results_dir / "arm.json").write_text(json.dumps(settings, indent=2, sort_keys=True) + "\n")
    print("tallies:", dict(sorted(tallies.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
