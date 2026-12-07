"""Bounded generation retries using deterministic executor feedback."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from partcraft.executor import ExecutionResult, execute

# Syntax/import/API/kernel/invalid-solid/timeout errors are repairable. A broken
# output contract or an eval-only spec mismatch is not feedback for regeneration.
RETRYABLE = {
    "syntax_error",
    "import_error",
    "api_hallucination",
    "kernel_exception",
    "invalid_solid",
    "timeout",
}

# A contract violation is two different failures wearing one name. At the contract and protocol
# stages the program never became something that can run -- no fenced block, no `result`, no
# receipt -- and feeding that back only teaches the model to argue with the harness. At the
# execute stage the program did run and threw: the worker has no generic "model Python bug" class,
# so a plain ValueError about a fillet lands here. That one is repairable feedback.
NON_RETRYABLE_CONTRACT_STAGES = frozenset({"contract", "protocol"})


def is_retryable(error: dict) -> bool:
    code = error.get("code")
    if code in RETRYABLE:
        return True
    return code == "contract_violation" and error.get("stage") not in NON_RETRYABLE_CONTRACT_STAGES

Generate = Callable[[str, dict | None], str]


@dataclass(frozen=True)
class RetryResult:
    ok: bool
    attempts: list[ExecutionResult]
    final: ExecutionResult
    transcripts: list[dict]


def _failure_line(error: dict) -> int | None:
    traceback_text = error.get("traceback") or ""
    frames = re.findall(r'File "([^"]+)", line (\d+), in', traceback_text)
    program_lines = [int(line) for path, line in frames if Path(path).name == "program.py"]
    if program_lines:
        return program_lines[-1]
    # SyntaxError has no frame list; traceback.format_exception prints this form.
    syntax_lines = [
        int(line)
        for path, line in re.findall(r'File "([^"]+)", line (\d+)', traceback_text)
        if Path(path).name == "program.py"
    ]
    return syntax_lines[-1] if syntax_lines else None


def execute_with_retry(
    prompt: str,
    generate: Generate,
    *,
    max_attempts: int = 3,
    typed: bool = True,
    model_output: bool = True,
    **execute_kwargs,
) -> RetryResult:
    """Generate and execute up to ``max_attempts`` total programs.

    ``generate(prompt, feedback)`` receives None on the first attempt. Generated
    responses must be exactly one fenced Python block unless ``model_output=False``
    is explicitly requested for raw fixture programs. Typed feedback carries class,
    message, stage, and the failing source line when available; naive feedback
    carries only the class, matching eval arms 6 and 5 respectively.
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")

    attempts: list[ExecutionResult] = []
    transcripts: list[dict] = []
    feedback = None
    for _ in range(max_attempts):
        program = generate(prompt, feedback)
        outcome = execute(program, model_output=model_output, **execute_kwargs)
        attempts.append(outcome)
        transcripts.append({"program": program, "feedback": feedback})
        if outcome.ok or outcome.error is None or not is_retryable(outcome.error):
            break
        if typed:
            feedback = {
                key: outcome.error[key] for key in ("code", "message", "stage")
            }
            line = _failure_line(outcome.error)
            if line is not None:
                feedback["line"] = line
        else:
            feedback = {"code": outcome.error["code"]}

    return RetryResult(
        ok=attempts[-1].ok,
        attempts=attempts,
        final=attempts[-1],
        transcripts=transcripts,
    )
