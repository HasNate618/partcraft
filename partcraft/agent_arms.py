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

# The system prompt the corpus was built with. Kept here as a constant so an eval cannot quietly
# drift from training: a different prompt measures a different model.
AGENT_SYSTEM = (
    "You are an expert CAD engineer writing CadQuery 2.8.0 programs for 3D printing.\n"
    "Use the tools: build(program) returns the kernel verdict; edit(old, new) changes one passage"
    " and rebuilds. Call build before you answer: summarising an unbuilt part is a failure, and fix"
    " what it reports rather than guess."
)

DEFAULT_MAX_CALLS = 4


@dataclass
class AgentResult:
    """What the loop produced, and what it cost."""

    program: str | None
    messages: list[dict] = field(default_factory=list)
    calls: int = 0
    builds: int = 0
    edits: int = 0
    stopped: str = "answered"
    tool_tokens: int = 0


def run_conversation(
    chat: Callable[..., Any],
    prompt: str,
    *,
    system: str = AGENT_SYSTEM,
    max_calls: int = DEFAULT_MAX_CALLS,
    tools: Sequence[dict] = TOOL_SPECS,
    execute: Callable[[str], Any] | None = None,
) -> AgentResult:
    """Drive one case until the model answers, or until it has spent its tool calls.

    A refused tool call is answered with the refusal text rather than ending the case: the corpus
    contains those refusals, and a model that recovers from one is doing what it was trained to do.
    """
    messages: list[dict] = [
        {"role": "system", "content": system},
        {"role": "user", "content": prompt},
    ]
    if execute is None:
        from partcraft.executor import execute as _execute  # noqa: PLC0415 - needs cadquery

        execute = _execute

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
        result.tool_tokens += int((getattr(reply, "usage", None) or {}).get("total_tokens") or 0)

        requested = tool_calls(message)
        if not requested:
            result.stopped = "answered" if finished(message) else "empty_reply"
            break

        for call in requested:
            if result.calls >= max_calls:
                result.stopped = "call_budget"
                break
            name = (call.get("function") or {}).get("name") or ""
            arguments = (call.get("function") or {}).get("arguments")
            try:
                _, note = resolve(state, name, arguments)
                content = verdict_for(state.program, note, execute=execute)
            except ToolRefused as refusal:
                content = f"refused: {refusal}"
            messages.append(tool_turn(str(call.get("id") or ""), content))
            result.calls += 1
    else:
        result.stopped = "call_budget"

    result.program = state.program
    result.builds = state.builds
    result.edits = state.edits
    return result


def verdict_for(program: str | None, note: str, *, execute) -> str:
    """What the model is told after a tool call: the note, then the kernel's verdict.

    ``resolve`` only mutates the program, so the kernel has to run here to say anything true. This
    is the same judge the score is computed with, and the same wording the corpus was built on
    (``agent_loop.census_text`` / ``failure_text``), so the eval turn looks like the training turn.
    """
    if not program:
        return note
    result = execute(program)
    error = getattr(result, "error", None)
    if error is not None:
        return f"{note}\n{failure_text(error if isinstance(error, dict) else error.__dict__)}"
    measurement = getattr(result, "measurement", None)
    gate = getattr(result, "gate", None)
    return f"{note}\n{census_text(measurement, gate)}"
