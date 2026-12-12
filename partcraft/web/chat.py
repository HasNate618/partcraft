"""The conversation turn, in two deployments.

Default (``direct_turn``): the user's brief goes straight into the trained CAD agent loop
(``partcraft/web/runs.py``) -- the fine-tuned model was never trained to interview (spec I6).

Optional (``run_turn``): when a *separate* general chat model is configured, it interviews the
user in prose and calls ``build_part``/``edit_part``; it never emits code. A tool call runs the
same CAD agent loop and hands the chat model back a structured result -- including its own
program and the exact kernel error when execution failed, so the next attempt repairs instead
of restarting.

Two guards matter here. A reply that contains CadQuery code is a protocol violation, not a build:
it is withdrawn, the model is told so once, and nothing is executed. And the prose the user sees
never includes the discarded code, because a fence suppresses streaming from its first backtick.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from typing import Any

from partcraft.retry import _failure_line
from partcraft.web.model import CHAT_SYSTEM, CHAT_TOOL_NAMES, CHAT_TOOLS, ModelError
from partcraft.web.runs import ModelClient, RunManager

# One initial build plus one repair. Each of those may itself retry inside the executor.
MAX_TOOL_CALLS = 2
# A refusal does not build anything, so it must not spend the build budget -- but it must not loop
# forever either. Rounds are capped a little above the build budget.
MAX_ROUNDS = MAX_TOOL_CALLS + 3
MAX_TRACEBACK_CHARS = 1200

# A fence is only code if it actually looks like CadQuery; a dimensions table is not a build.
CAD_FENCE = re.compile(
    r"```[A-Za-z]*\s*[^`]*(?:import\s+cadquery|cq\.|result\s*=)", re.IGNORECASE
)
JSON_FENCE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)

# A greeting is not a part request. This is a denylist on purpose: the first version was an
# allowlist of part nouns, and it refused "make an coat hanger" and "just build it" -- a user
# naming a part the list had never heard of is a much worse failure than letting one odd
# conversational turn through. Nothing is extracted from the text and no dimension is asserted;
# the only job here is stopping "hi" from starting an invented build.
CONVERSATIONAL = re.compile(
    r"^(?:"
    r"hi|hey|hello|yo|sup|howdy|greetings|thanks|thank you|cheers|"
    r"good (?:morning|afternoon|evening)|"
    r"what can you do|what do you do|who are you|what are you|"
    r"what is this|how does this work|help"
    r")(?:[\s,]+(?:there|again|all|everyone))?[\s!.?,]*$",
    re.IGNORECASE,
)

CODE_CORRECTION = (
    "That reply contained CadQuery code and was not run. Do not write code; this interface only "
    "builds through tools. Reply in prose, or call build_part when the request is specific "
    "enough, or edit_part to change an existing part."
)


def _visible_part(text: str) -> str:
    """Everything before the first code fence, which is what a user should see streaming."""
    return text.split("```", 1)[0]


def looks_like_code(content: str) -> bool:
    return bool(CAD_FENCE.search(content or ""))


def parse_tool_calls(content: str) -> list[dict[str, str]]:
    """Read a tool call out of prose, for models whose server has no tool_calls field."""
    calls: list[dict[str, str]] = []
    for match in JSON_FENCE.finditer(content or ""):
        try:
            payload = json.loads(match.group(1))
        except ValueError:
            continue
        if not isinstance(payload, dict):
            continue
        name = payload.get("tool") or payload.get("name")
        if name not in CHAT_TOOL_NAMES:
            continue
        arguments = payload.get("arguments", payload.get("args", {}))
        calls.append(
            {
                "id": f"text-{len(calls)}",
                "name": name,
                "arguments": arguments if isinstance(arguments, str) else json.dumps(arguments),
            }
        )
    return calls


def _parse_arguments(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if not isinstance(raw, str) or not raw.strip():
        return {}
    try:
        parsed = json.loads(raw)
    except ValueError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def looks_like_part_request(messages: list[dict[str, str]]) -> bool:
    """Whether this conversation turn is asking for something to be built.

    Everything that is not small talk counts, because "just build it" and "an coat hanger" are
    both requests. Only a purely conversational latest turn is refused, so that a greeting cannot
    revive a finished part or start an invented one.
    """
    user_turns = [
        (message.get("content") or "").strip()
        for message in messages
        if message.get("role") == "user"
    ]
    if not user_turns or not user_turns[-1]:
        return False
    return not CONVERSATIONAL.match(user_turns[-1])


def _plan_tool(
    name: str,
    arguments: dict[str, Any],
    messages: list[dict[str, str]],
    current_program: str | None,
) -> tuple[list[dict[str, str]] | None, str | None, dict[str, Any] | None]:
    """Return (messages to build from, program to revise, immediate tool error)."""
    build_messages = [dict(message) for message in messages]
    if name == "build_part":
        if not looks_like_part_request(messages):
            return None, None, _tool_error(
                "not_a_request",
                "the user has not asked for a part yet; reply in prose and ask what to build",
            )
        notes = arguments.get("notes")
        if isinstance(notes, str) and notes.strip():
            build_messages.append(
                {"role": "user", "content": f"Defaults I announced: {notes.strip()}"}
            )
        return build_messages, None, None

    instruction = arguments.get("instruction")
    if not isinstance(instruction, str) or not instruction.strip():
        return None, None, _tool_error("invalid_arguments", "edit_part needs an instruction")
    if current_program is None:
        return None, None, _tool_error(
            "no_part", "there is no part to edit yet; call build_part first"
        )
    build_messages.append(
        {
            "role": "user",
            "content": f"Apply this change to the existing program: {instruction.strip()}",
        }
    )
    return build_messages, current_program, None


def _tool_error(code: str, message: str) -> dict[str, Any]:
    return {"ok": False, "error": {"code": code, "message": message, "stage": "tool"}}


def _tool_result(outcome: dict[str, Any]) -> dict[str, Any]:
    """Turn one run outcome into the packet the model is allowed to read back."""
    execution = outcome.get("execution")
    measurement = getattr(execution, "measurement", None)
    if not isinstance(measurement, dict):
        measurement = {}
    error = outcome.get("error")
    if not isinstance(error, dict):
        error = {}
    if outcome.get("ok"):
        return {
            "ok": True,
            "run_id": outcome.get("run_id"),
            "bbox_mm": measurement.get("bbox_mm"),
            "volume_mm3": measurement.get("volume_mm3"),
            "attempts": outcome.get("attempts"),
        }
    failed = {
        "ok": False,
        "run_id": outcome.get("run_id"),
        "program": outcome.get("program"),
        "attempts": outcome.get("attempts"),
        "error": {key: error.get(key) for key in ("code", "message", "stage")},
    }
    line = _failure_line(error) if error.get("traceback") else None
    if line is not None:
        failed["error"]["line"] = line
    traceback_text = error.get("traceback")
    if isinstance(traceback_text, str) and traceback_text.strip():
        failed["traceback"] = traceback_text.strip()[-MAX_TRACEBACK_CHARS:]
    return failed


def _describe(result: dict[str, Any]) -> str:
    if result.get("ok"):
        box = result.get("bbox_mm")
        dims = ""
        if isinstance(box, dict):
            try:
                dims = f" ({box['x']:g} x {box['y']:g} x {box['z']:g} mm)"
            except (KeyError, TypeError, ValueError):
                dims = ""
        return f"Built part.step{dims}."
    error = result.get("error") or {}
    return f"Build failed: {error.get('code', 'run_failed')}: {error.get('message', '')}".strip()


def run_turn(
    *,
    client: ModelClient,
    manager: RunManager,
    messages: list[dict[str, str]],
    parent_run_id: str | None = None,
    max_tool_calls: int = MAX_TOOL_CALLS,
    reasoning_effort: str | None = None,
) -> Iterator[dict[str, Any]]:
    """Stream one conversation turn, yielding SSE-shaped payloads.

    ``delta`` carries assistant prose, ``run`` announces a run the client may subscribe to, and
    ``done`` closes the turn with the final text and the id of the last run built.
    """
    chat_stream = getattr(client, "chat_stream", None)
    if chat_stream is None:
        yield {
            "stage": "failed",
            "message": "this model endpoint cannot drive chat tools",
            "code": "model_no_tools",
        }
        return

    conversation: list[dict[str, Any]] = [
        {"role": "system", "content": CHAT_SYSTEM},
        *[dict(message) for message in messages],
    ]
    current_program = manager.current_program(parent_run_id)
    last_run_id = parent_run_id
    turn_parent = parent_run_id
    last_usage: dict | None = None
    tool_calls_used = 0
    corrected = False
    rounds = 0
    last_visible = ""

    while rounds < MAX_ROUNDS:
        rounds += 1
        parts: list[str] = []
        final: dict[str, Any] = {}
        emitted = 0
        try:
            for event in chat_stream(conversation, tools=CHAT_TOOLS):
                if event.get("type") == "reasoning":
                    piece = event.get("content") or ""
                    if piece:
                        yield {"stage": "reasoning", "message": piece}
                    continue
                if event.get("type") != "delta":
                    final = event
                    continue
                piece = event.get("content") or ""
                parts.append(piece)
                visible = _visible_part("".join(parts))[emitted:]
                if visible:
                    emitted += len(visible)
                    yield {"stage": "delta", "message": visible}
        except ModelError as exc:
            yield {"stage": "failed", "message": str(exc), "code": exc.code}
            return

        content = final.get("content") or "".join(parts)
        visible = _visible_part(content).strip()
        last_visible = visible or last_visible
        calls = final.get("tool_calls") or parse_tool_calls(content)

        if not calls:
            if looks_like_code(content) and not corrected:
                corrected = True
                conversation.append({"role": "assistant", "content": content})
                conversation.append({"role": "user", "content": CODE_CORRECTION})
                continue
            done = {"stage": "done", "message": visible, "run_id": last_run_id}
            if last_usage is not None:
                done["usage"] = last_usage
            yield done
            return

        if tool_calls_used >= max_tool_calls:
            done = {
                "stage": "done",
                "message": visible or "Stopping after several build attempts.",
                "run_id": last_run_id,
            }
            if last_usage is not None:
                done["usage"] = last_usage
            yield done
            return

        calls = calls[: max_tool_calls - tool_calls_used]
        for call in calls:
            name = call.get("name") or ""
            arguments = _parse_arguments(call.get("arguments"))
            build_messages, previous, immediate = _plan_tool(
                name, arguments, messages, current_program
            )
            if immediate is not None:
                conversation.append(
                    {
                        "role": "user",
                        "content": (
                            f"Tool {name} refused the call:\n"
                            f"{json.dumps(immediate, sort_keys=True)}"
                        ),
                    }
                )
                continue

            label = "Editing the part" if previous else "Building the part"
            yield {"stage": "stage", "message": label}
            tool_calls_used += 1
            run_id = manager.start(build_messages, turn_parent)
            yield {"stage": "run", "run_id": run_id}
            outcome = manager.run_now(
                run_id=run_id,
                messages=build_messages,
                parent_run_id=turn_parent,
                previous_program=previous,
                reasoning_effort=reasoning_effort,
            )
            last_run_id = run_id
            turn_parent = run_id
            if isinstance(outcome.get("usage"), dict):
                last_usage = outcome["usage"]
            result = _tool_result(outcome)
            if result.get("ok"):
                current_program = outcome.get("program") or current_program
            elif outcome.get("program"):
                current_program = outcome.get("program")
            conversation.append(
                {
                    "role": "user",
                    "content": f"Tool {name} result:\n{json.dumps(result, sort_keys=True)}",
                }
            )
            yield {"stage": "tool", "message": _describe(result), "run_id": run_id}

    done = {
        "stage": "done",
        "message": last_visible or "Stopping after several attempts without a usable part.",
        "run_id": last_run_id,
    }
    if last_usage is not None:
        done["usage"] = last_usage
    yield done


def direct_turn(
    *,
    manager: RunManager,
    messages: list[dict[str, str]],
    parent_run_id: str | None = None,
    reasoning_effort: str | None = None,
) -> Iterator[dict[str, Any]]:
    """The default chat turn: the user's words go straight to the CAD agent loop.

    The fine-tuned CAD model was trained to choose sensible dimensions and build, never to
    interview (spec I6), so by default no model sits between the user and that loop.
    ``run_turn`` above remains for deployments that configure a *separate* general chat model
    to interview first and hand the CAD model a clean brief. A follow-up turn seeds the
    harness-held program from the parent run, so an edit lands on the same text.
    """
    if not looks_like_part_request(messages):
        # Conversational turns are answered by the model itself (tool-free chat reply),
        # never by a canned string and never by the CAD build loop, which would try to
        # build something nobody asked for. No run is created.
        try:
            reply = manager.chat_reply(messages, reasoning_effort=reasoning_effort)
        except ModelError as exc:
            yield {"stage": "failed", "message": str(exc), "code": exc.code}
            return
        except Exception as exc:  # noqa: BLE001 - a broken turn must still close honestly
            yield {"stage": "failed", "message": str(exc), "code": "chat_failed"}
            return
        yield {"stage": "done", "message": reply, "run_id": parent_run_id}
        return
    current_program = manager.current_program(parent_run_id)
    yield {
        "stage": "stage",
        "message": "Editing the part" if current_program else "Building the part",
    }
    run_id = manager.start(messages, parent_run_id)
    yield {"stage": "run", "run_id": run_id}
    outcome = manager.run_now(
        run_id=run_id,
        messages=messages,
        parent_run_id=parent_run_id,
        previous_program=current_program,
        reasoning_effort=reasoning_effort,
    )
    result = _tool_result(outcome)
    yield {"stage": "tool", "message": _describe(result), "run_id": run_id}
    summary = str(outcome.get("summary") or "").strip()
    done = {"stage": "done", "message": summary or _describe(result), "run_id": run_id}
    if isinstance(outcome.get("usage"), dict):
        done["usage"] = outcome["usage"]
    yield done


def direct_sse_events(**kwargs: Any) -> Iterator[str]:
    """Wrap ``direct_turn`` as a text/event-stream body."""
    try:
        for event in direct_turn(**kwargs):
            yield f"data: {json.dumps(event, sort_keys=True, allow_nan=False)}\n\n"
    except Exception as exc:  # a broken turn must still close the stream honestly
        payload = {"stage": "failed", "message": str(exc), "code": "chat_failed"}
        yield f"data: {json.dumps(payload, sort_keys=True)}\n\n"


def sse_events(**kwargs: Any) -> Iterator[str]:
    """Wrap ``run_turn`` as a text/event-stream body."""
    try:
        for event in run_turn(**kwargs):
            yield f"data: {json.dumps(event, sort_keys=True, allow_nan=False)}\n\n"
    except Exception as exc:  # a broken turn must still close the stream honestly
        payload = {"stage": "failed", "message": str(exc), "code": "chat_failed"}
        yield f"data: {json.dumps(payload, sort_keys=True)}\n\n"
