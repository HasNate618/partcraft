"""Run one model arm over the frozen eval bank, once per case, and report how it did.

This is the base side of base-versus-tuned. By default it is not curation: one answer per case, so
the only thing that differs between arms is the model. ``--max-attempts 3`` turns it into a repair
arm, where a failed answer is handed back with the kernel's own complaint; the loop is identical for
base and tuned models, which is what makes "loop alone" a control rather than a claim.

The frozen eval split is read here and written only as evidence. Nothing produced by this command
may reach training data.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
from pathlib import Path

from partcraft.arms import (
    Arm,
    generate_with,
    generate_with_agent,
    generate_with_agent_pool,
    generate_with_pool,
    run_arm,
    teacher_for,
)
from partcraft.evaluation import load_cases


def _extra_body(arguments) -> dict:
    """Sampling settings the OpenAI request body carries beyond temperature and max_tokens.

    These must reach the server, not just the record: an arm whose settings are written down but
    never sent is an arm that quietly ran under different decoding from the arm it is compared to.
    """
    body: dict = {"top_p": arguments.top_p}
    if arguments.repetition_penalty is not None:
        body["repetition_penalty"] = arguments.repetition_penalty
    if arguments.top_k is not None:
        body["top_k"] = arguments.top_k
    if arguments.presence_penalty is not None:
        body["presence_penalty"] = arguments.presence_penalty
    if arguments.disable_thinking:
        body["chat_template_kwargs"] = {"enable_thinking": False}
    return body


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, nargs="+", required=True)
    parser.add_argument("--name", required=True, help="arm name, used for the results directory")
    parser.add_argument(
        "--endpoint",
        nargs="+",
        required=True,
        help="one or more identical endpoints; with several, cases dispatch to the least busy, "
        "so a faster server takes the next case instead of idling at the end of a static split",
    )
    parser.add_argument("--model", required=True)
    parser.add_argument("--results-root", type=Path, default=Path("results/arms"))
    parser.add_argument("--max-tokens", type=int, default=65536)
    parser.add_argument("--reasoning-effort", default=None)
    # These four are read below and were missing from the parser, so the command raised
    # AttributeError before sending a single request. Defaults mirror partcraft.arms.Arm, which
    # is what an arm that never passes them would have used anyway.
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--top-p", type=float, default=1.0)
    # Spec I5 (docs/specs/partcraft-v2-freeform-thinking.md): evaluation arms run thinking-safe
    # sampling -- temperature 0.6, top_p 0.95, top_k 20, presence_penalty 0.0 -- because greedy
    # decoding loops in thinking mode. These flags exist so that contract can be sent, not just
    # recorded; defaults stay unset so an arm that never passes them omits the fields entirely.
    parser.add_argument("--top-k", type=int, default=None)
    parser.add_argument("--presence-penalty", type=float, default=None)
    # None rather than 1.05: an arm that never passes the flag should send the body Arm describes,
    # and Arm omits the field when it is None. Both arms must still be given the same value, which
    # is why the flag exists -- greedy decoding loops on this model.
    parser.add_argument("--repetition-penalty", type=float, default=None)
    parser.add_argument(
        "--max-attempts",
        type=int,
        default=1,
        help="1 is single-shot; 3 is repair@3, where a failure returns with its complaint",
    )
    parser.add_argument(
        "--agent-loop",
        action="store_true",
        help="let the model call build/edit, as the v2 corpus trains it to",
    )
    parser.add_argument("--max-calls", type=int, default=4)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--split", default="eval", choices=("eval", "dev"), help="which frozen bank this arm scores"
    )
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
    wanted = arguments.split
    frozen = [case for case in cases if case.split == wanted]
    if len(frozen) != len(cases):
        parser.error(f"{len(cases) - len(frozen)} cases are not in the {wanted} split")
    results_dir = arguments.results_root / arguments.name

    arm = Arm(
        name=arguments.name,
        endpoint=arguments.endpoint[0],
        model=arguments.model,
        max_tokens=arguments.max_tokens,
        reasoning_effort=arguments.reasoning_effort,
        temperature=arguments.temperature,
        top_p=arguments.top_p,
        repetition_penalty=arguments.repetition_penalty,
        enable_thinking=not arguments.disable_thinking,
        max_attempts=arguments.max_attempts,
        extra_body=_extra_body(arguments),
    )
    settings = arm.settings()
    print(f"arm {arm.name}: {len(cases)} frozen eval cases -> {results_dir}")

    def progress(done: int, total: int, payload: dict) -> None:
        if done % 25 == 0 or done == total:
            print(f"  {done}/{total}  last={payload.get('status')}")

    api_key = os.environ.get("COHERE_API_KEY")
    # One client per endpoint, identical settings: the pool may choose *where* a case runs,
    # never how it is answered. arm.json carries the whole list so the dispatch is auditable.
    teachers = [
        teacher_for(dataclasses.replace(arm, endpoint=endpoint), api_key)
        for endpoint in arguments.endpoint
    ]
    if len(teachers) > 1:
        settings["endpoints"] = list(arguments.endpoint)
        settings["dispatch"] = "least-busy endpoint per case (next free server takes next case)"
    if arguments.agent_loop:
        generate = (
            generate_with_agent_pool(teachers, max_calls=arguments.max_calls)
            if len(teachers) > 1
            else generate_with_agent(teachers[0], max_calls=arguments.max_calls)
        )
        settings["agent_loop"] = True
        settings["max_calls"] = arguments.max_calls
    else:
        generate = (
            generate_with_pool(teachers) if len(teachers) > 1 else generate_with(teachers[0])
        )
        settings["agent_loop"] = False
    repair = None
    if arguments.max_attempts > 1:
        from partcraft.repair import repair_prompt

        repair = repair_prompt
    tallies = run_arm(
        cases,
        generate,
        results_dir,
        settings=settings,
        workers=arguments.workers,
        resume=arguments.resume,
        max_attempts=arguments.max_attempts,
        repair=repair,
        on_done=progress,
    )
    (results_dir / "arm.json").write_text(json.dumps(settings, indent=2, sort_keys=True) + "\n")
    print("tallies:", dict(sorted(tallies.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
