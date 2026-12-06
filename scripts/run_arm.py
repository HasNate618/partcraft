"""Run one model arm over the frozen eval bank, once per case, and report how it did.

This is the base side of base-versus-tuned. It is not curation: no feedback, no repair, one answer
per case, so the only thing that differs between arms is the model. The frozen eval split is read
here and written only as evidence -- nothing produced by this command may reach training data.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from partcraft.arms import Arm, generate_with, run_arm, teacher_for
from partcraft.evaluation import load_cases


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, nargs="+", required=True)
    parser.add_argument("--name", required=True, help="arm name, used for the results directory")
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--results-root", type=Path, default=Path("results/arms"))
    parser.add_argument("--max-tokens", type=int, default=65536)
    parser.add_argument("--reasoning-effort", default=None)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--disable-thinking",
        action="store_true",
        help="send chat_template_kwargs enable_thinking=false; base and tuned must match",
    )
    arguments = parser.parse_args(argv)

    cases = []
    for path in arguments.cases:
        cases.extend(load_cases(path))
    if arguments.limit:
        cases = cases[: arguments.limit]
    frozen = [case for case in cases if case.split == "eval"]
    if len(frozen) != len(cases):
        parser.error(
            f"{len(cases) - len(frozen)} cases are not in the eval split; an arm scores eval only"
        )
    results_dir = arguments.results_root / arguments.name

    arm = Arm(
        name=arguments.name,
        endpoint=arguments.endpoint,
        model=arguments.model,
        max_tokens=arguments.max_tokens,
        reasoning_effort=arguments.reasoning_effort,
        extra_body=(
            {"chat_template_kwargs": {"enable_thinking": False}}
            if arguments.disable_thinking
            else None
        ),
    )
    settings = arm.settings()
    print(f"arm {arm.name}: {len(cases)} frozen eval cases -> {results_dir}")

    def progress(done: int, total: int, payload: dict) -> None:
        if done % 25 == 0 or done == total:
            print(f"  {done}/{total}  last={payload.get('status')}")

    teacher = teacher_for(arm, os.environ.get("COHERE_API_KEY"))
    tallies = run_arm(
        cases,
        generate_with(teacher),
        results_dir,
        settings=settings,
        workers=arguments.workers,
        resume=arguments.resume,
        on_done=progress,
    )
    (results_dir / "arm.json").write_text(json.dumps(settings, indent=2, sort_keys=True) + "\n")
    print("tallies:", dict(sorted(tallies.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
