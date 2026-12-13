"""Score a model through the tool-calling loop it was trained on.

The v2 corpus teaches a two-tool agent: the model calls ``build`` and ``edit``, the harness answers
with the kernel's verdict, and the model keeps going until it writes a summary. The single-turn
runner asks for one fenced program and nothing else, under a different system prompt, so a v2 model
scored through it is being measured on a contract it never saw -- its failures read as
``contract_violation``, not as bad CAD.

This module is the conversation. It owns no transport: ``chat(messages, tools=...)`` returns
anything with ``content`` and ``tool_calls``, which is what ``TeacherClient.chat`` does and what a
fake does in the tests.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from partcraft.agent_loop import (
    TOOL_SPECS,
    ProgramState,
    ToolRefused,
    assistant_turn,
    census_text,
    failure_text,
    finished,
    resolve,
    tool_calls,
    tool_turn,
)

# The system prompt the corpus was built with, imported rather than restated so an eval cannot
# drift from training: a different prompt measures a different model (spec I4).
from partcraft.prompts import CAD_SYSTEM_PROMPT  # noqa: E402

AGENT_SYSTEM = CAD_SYSTEM_PROMPT

DEFAULT_MAX_CALLS = 4


@dataclass
class AgentResult:
    """What the loop produced, and what it cost."""

    program: str | None
    messages: list[dict] = field(default_factory=list)
    # "passing" when a build that cleared the checks is the one being scored, "last" when nothing
    # passed and the final program is all there is.
    scored: str = "last"
    calls: int = 0
    builds: int = 0
    edits: int = 0
    stopped: str = "answered"
    tool_tokens: int = 0
    # One entry per model turn: what the turn cost and how full the slot context was. Without it a
    # case total cannot say whether it died at the thinking cap, the context wall, or the call
    # budget, and those are three different diagnoses of the same failure.
    turns: list[dict] = field(default_factory=list)
    # 1-based index of the first call whose program cleared the checks, or None. With the per-turn
    # outcomes this makes the call-budget curve computable from one unlimited run: a case passes
    # under cap k iff first_pass_call <= k, because scoring keeps the last passing program.
    first_pass_call: int | None = None


def run_conversation(
    chat: Callable[..., Any],
    prompt: str,
    *,
    system: str = AGENT_SYSTEM,
    max_calls: int = DEFAULT_MAX_CALLS,
    tools: Sequence[dict] = TOOL_SPECS,
    execute: Callable[[str], Any] | None = None,
    stop_on_pass: bool = False,
) -> AgentResult:
    """Drive one case until the model answers, or until it has spent its tool calls.

    A refused tool call is answered with the refusal text rather than ending the case: the corpus
    contains those refusals, and a model that recovers from one is doing what it was trained to do.

    ``stop_on_pass`` ends the case at the first build that clears the checks (``stopped`` =
    ``"passed"``) instead of letting the model keep editing a part that already passed. Off by
    default: eval arms must see the loop exactly as trained, rebuilds included. Rollout
    collection for rejection-sampled fine-tuning turns it on, so a trace cannot contain a
    post-PASS rebuild.
    """
    messages: list[dict] = [
        {"role": "system", "content": system},
        {"role": "user", "content": prompt},
    ]
    if execute is None:
        from partcraft.executor import execute as _execute  # noqa: PLC0415 - needs cadquery

        execute = _execute

    passing: str | None = None
    state = ProgramState()
    result = AgentResult(program=None, messages=messages)

    while result.calls < max_calls:
        reply = chat(messages, tools=list(tools))
        message = {
            "role": "assistant",
            "content": getattr(reply, "content", "") or "",
            "tool_calls": getattr(reply, "tool_calls", None),
        }
        messages.append(assistant_turn(message))
        usage = getattr(reply, "usage", None) or {}
        result.tool_tokens += int(usage.get("total_tokens") or 0)
        entry = {
            "turn": len(result.turns) + 1,
            "prompt_tokens": _int_or_none(usage.get("prompt_tokens")),
            "completion_tokens": _int_or_none(usage.get("completion_tokens")),
            "total_tokens": _int_or_none(usage.get("total_tokens")),
            "finish_reason": getattr(reply, "finish_reason", None),
            "tool_calls": len(tool_calls(message)),
            "call_results": [],
        }
        result.turns.append(entry)

        requested = tool_calls(message)
        if not requested:
            result.stopped = "answered" if finished(message) else "empty_reply"
            break

        # Every requested call is answered, even past the budget: a turn that ends with tool calls
        # and no tool results is a shape the model never saw, and some servers reject it outright.
        for index, call in enumerate(requested):
            name = (call.get("function") or {}).get("name") or ""
            if result.calls >= max_calls:
                result.stopped = "call_budget"
                entry["call_results"].append({"name": name, "skipped": "call_budget"})
                messages.append(
                    tool_turn(
                        str(call.get("id") or ""),
                        "not run: this case's tool-call budget is spent; answer with what you have",
                    )
                )
                continue
            arguments = (call.get("function") or {}).get("arguments")
            just_passed = False
            outcome: dict = {"name": name}
            try:
                _, note = resolve(state, name, arguments)
                # One execution per call: verdict_for and the pass/fail decision read the same
                # result. Running it twice doubled the wall clock of every eval, and a build is an
                # OpenCascade kernel plus a raycast DfAM pass in a subprocess.
                built = _build(state.program, execute)
                content = verdict_for(state.program, note, result=built)
                just_passed = bool(state.program and _cleared(built))
                if just_passed:
                    passing = state.program
                outcome["ok"] = bool(getattr(built, "ok", False))
                outcome["passed"] = just_passed
            except ToolRefused as refusal:
                content = f"refused: {refusal}"
                outcome["refused"] = True
            entry["call_results"].append(outcome)
            if just_passed and result.first_pass_call is None:
                result.first_pass_call = result.calls + 1
            messages.append(tool_turn(str(call.get("id") or ""), content))
            result.calls += 1
            if just_passed and stop_on_pass:
                result.stopped = "passed"
                for remaining in requested[index + 1:]:
                    entry["call_results"].append(
                        {
                            "name": (remaining.get("function") or {}).get("name") or "",
                            "skipped": "passed",
                        }
                    )
                    messages.append(
                        tool_turn(
                            str(remaining.get("id") or ""),
                            "not run: the build already passed; the case is complete",
                        )
                    )
                break
        if result.stopped == "passed":
            break
    else:
        result.stopped = "call_budget"

    # Score the last program that cleared the checks, not the last one written. A model that builds
    # a passing part and then follows "fix what it reports" into a worse edit would otherwise be
    # scored on the failure, which penalises exactly the iteration it was trained to do.
    result.program = passing or state.program
    result.scored = "passing" if passing else "last"
    result.builds = state.builds
    result.edits = state.edits
    return result


def _int_or_none(value) -> int | None:
    """A count from a server's usage block, keeping a missing figure distinguishable from zero."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def _build(program: str | None, execute):
    """The execution result, or the exception, so it is run once and reported once."""
    if program is None:
        return None
    try:
        return execute(program)
    except Exception as error:  # noqa: BLE001 - the model is told, exactly as a failed build
        return error


def _cleared(result) -> bool:
    """Whether this build cleared the checks, by the same judge the score uses."""
    if result is None or isinstance(result, Exception):
        return False
    if not getattr(result, "ok", False):
        return False
    return bool((getattr(result, "dfam", None) or {}).get("dfam_pass", True))


def gate_from(result) -> dict | None:
    """A gate in the shape ``census_text`` reads, built from what the executor measured.

    The corpus's gate came from the kernel, DfAM and the pinned slicer together. This harness runs
    the kernel and DfAM; it has no slicer, so the verdict it reports is the DfAM verdict in the
    gate's shape. It is a weaker claim than the training rows carried, and the alternative was
    telling the model "not gated" on every turn -- which is not a message it was trained on and
    would make it keep repairing parts that had already passed.
    """
    dfam = getattr(result, "dfam", None)
    if not dfam:
        return None
    wall = dfam.get("min_wall_mm")
    hole = dfam.get("min_hole_diameter_mm")
    # "printable" carries the DfAM verdict, and it is the only check here that is *not* advisory:
    # census_text ignores advisory checks when it decides PASS from FAIL, so a gate made only of
    # fits_bed/wall_printable/holes_printable reported "PARTIAL: not gated" on every failure and
    # told the model nothing about the thin wall or the small hole it had just built.
    checks = {
        "printable": bool(dfam.get("dfam_pass")),
        "fits_bed": dfam.get("fits_bed"),
        "wall_printable": None if wall is None else wall >= 0.8,
        "holes_printable": None if hole is None else hole >= 2.0,
    }
    return {
        "passes": bool(dfam.get("dfam_pass")),
        "checks": {name: value for name, value in checks.items() if value is not None},
        "wall_readings_mm": [wall] if wall is not None else [],
        "min_hole_diameter_mm": hole,
        # The measured numbers, so the failure says what to change rather than only that it failed.
        "warnings": list(dfam.get("hard_warnings") or []),
    }


def verdict_for(program: str | None, note: str, *, result=None, execute=None) -> str:
    """What the model is told after a tool call: the note, then the kernel's verdict.

    ``resolve`` only mutates the program, so the kernel has to run here to say anything true. This
    is the same judge the score is computed with, and the same wording the corpus was built on
    (``agent_loop.census_text`` / ``failure_text``), so the eval turn looks like the training turn.
    """
    if not program:
        return note
    if result is None and execute is not None:
        result = _build(program, execute)
    if isinstance(result, Exception):
        return f"{note}\nfailed: {type(result).__name__}: {result}"
    if result is None:
        return note
    error = getattr(result, "error", None)
    if error is not None:
        payload = error if isinstance(error, dict) else getattr(error, "__dict__", {})
        return f"{note}\n{failure_text(payload)}"
    measurement = getattr(result, "measurement", None)
    return f"{note}\n{census_text(measurement, gate_from(result))}"
