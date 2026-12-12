"""The agent loop's protocol: two tools, a program the harness holds, and a gate nobody argues with.

The model decides what to try next and when it is finished. It does not decide whether a part is
acceptable: it cannot see that the slice failed, that a wall reading is thin, or that the part no
longer fits the bed, so acceptance stays with the deterministic gate. That split is the whole design
and it is why this module has no model in it -- it is the bookkeeping around one.

The program lives here, not in the model. ``build`` replaces it, ``edit`` changes one passage of it,
and the model reads its own program back through the conversation instead of retyping a hundred
lines to move one hole. A retyped program re-opens every untouched line to a transcription defect,
and the gate can only report that something broke, not that it was a slip of the copy.

    state = ProgramState()
    program, note = resolve(state, "build", {"program": "result = ..."})
    program, note = resolve(state, "edit", {"old": "9.2", "new": "9.6"})

``resolve`` refuses rather than guesses. Those refusals are the reason this is a module and not a
dozen lines inside a loop.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

BUILD = "build"
EDIT = "edit"

# The wording of the tool result. Bumped when the census changed from a flat list to verdict-first:
# a transcript records what the model actually read, so rows written before the change cannot be
# relabelled -- they can only be identified, so nobody pools two teaching signals by accident.
CENSUS_VERSION = 2

TOOL_SPECS: list[dict] = [
    {
        "type": "function",
        "function": {
            "name": BUILD,
            "description": (
                "Build a CadQuery 2.8.0 program. Returns the kernel verdict, the measured "
                "bounding box, the printability checks and a 4-view render. Use it for a first "
                "attempt or a redesign."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "program": {
                        "type": "string",
                        "description": (
                            "Complete CadQuery source, assigning one watertight solid to `result`."
                        ),
                    }
                },
                "required": ["program"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": EDIT,
            "description": (
                "Replace one exact passage of the current program and build again. Use it to "
                "change a dimension or a feature without resending the whole file. The passage "
                "must appear exactly once."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "old": {"type": "string", "description": "Exact text to replace, once."},
                    "new": {"type": "string", "description": "Replacement text."},
                },
                "required": ["old", "new"],
            },
        },
    },
]


class ToolRefused(Exception):
    """The call could not be carried out. Reported to the model, never silently repaired."""


@dataclass
class ProgramState:
    """The one canonical program for a case, plus what happened to it."""

    program: str | None = None
    builds: int = 0
    edits: int = 0

    @property
    def empty(self) -> bool:
        return not (self.program or "").strip()


def strip_fence(text: str) -> str:
    """Accept a program whether the model fenced it or not.

    The tool schema asks for source, and a model that has spent the whole prompt being told to
    answer with a fenced block will sometimes fence the argument too. Rejecting that teaches nothing
    and costs a turn, so the fence comes off and everything else is left alone.
    """
    body = (text or "").strip()
    if not body.startswith("```"):
        return body
    lines = body.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def apply_edit(program: str, old: str, new: str) -> str:
    """One exact replacement, or a refusal.

    Zero matches means the model is editing a program it is not looking at; several matches means
    the passage does not identify one place, and choosing one of them is how a part quietly changes
    somewhere the model did not mean. Both are reported back instead of guessed.
    """
    if not old:
        raise ToolRefused("`old` was empty; give the exact text to replace")
    found = program.count(old)
    if found == 0:
        raise ToolRefused(
            "that passage is not in the current program. Read it above and copy the exact text, "
            "or call build with a complete program."
        )
    if found > 1:
        raise ToolRefused(
            f"that passage appears {found} times, so the edit is ambiguous. Include enough "
            "surrounding text to identify one place."
        )
    return program.replace(old, new, 1)


def parse_arguments(raw: object) -> dict:
    """Tool arguments arrive as a JSON string, and a model can also send them as an object."""
    if isinstance(raw, dict):
        return raw
    text = (raw or "").strip()
    if not text:
        raise ToolRefused("the tool call had no arguments")
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as error:
        raise ToolRefused(f"the tool arguments were not valid JSON: {error}") from error
    if not isinstance(parsed, dict):
        raise ToolRefused("the tool arguments must be a JSON object")
    return parsed


def resolve(state: ProgramState, name: str, arguments: object) -> tuple[str, str]:
    """Carry out one tool call against the harness's program. Returns (program, note)."""
    arguments = parse_arguments(arguments)

    if name == BUILD:
        program = strip_fence(str(arguments.get("program") or ""))
        if not program:
            raise ToolRefused("`program` was empty; send the complete CadQuery source")
        state.program = program
        state.builds += 1
        return program, f"build #{state.builds}"

    if name == EDIT:
        if state.empty:
            raise ToolRefused("there is no program to edit yet; call build first")
        state.program = apply_edit(
            state.program or "", str(arguments.get("old") or ""), str(arguments.get("new") or "")
        )
        state.edits += 1
        state.builds += 1
        return state.program, f"edit #{state.edits}, build #{state.builds}"

    raise ToolRefused(f"unknown tool {name!r}; available: {BUILD}, {EDIT}")


def _flag(value: object) -> str:
    if value is None:
        return "?"
    return "PASS" if value else "FAIL"


def census_text(measurement: dict | None, gate: dict | None, features: dict | None = None) -> str:
    """The observation, written the way its reader needs it: verdict first.

    The model reads this on every turn, and it used to arrive as a full census whose six PASS lines
    outnumbered the one FAIL. So the first line is now the verdict, and a failure names the single
    offending measurement against its threshold -- "0.40mm, needs >= 0.80mm" is actionable, while
    "wall_printable=FAIL" among six PASSes is a scan the model often loses.

    Units are always millimetres and the field order never moves: the model learns to read this
    layout, and reordering it would be a silent distribution change.
    """
    measurement = measurement or {}
    gate = gate or {}
    features = features or {}
    checks = dict(gate.get("checks") or {})
    readings = gate.get("wall_readings_mm") or []
    bbox = measurement.get("bbox_mm") or {}
    box = (
        f"{bbox['x']:.1f}x{bbox['y']:.1f}x{bbox['z']:.1f}mm"
        if {"x", "y", "z"} <= set(bbox)
        else "unknown"
    )

    # Wall and hole size are measured but advisory: they do not decide the gate. Reporting them as
    # failures under a PASS verdict told the model its part had failed, and it spent repair attempts
    # on a number that rejected nothing. They are warnings, and they say what they are.
    # Bed fit joins wall and hole size as advisory: a 520 mm riser is a legitimate request, and a
    # part built at 520 mm is the right answer to it. The model is told the part is too big for the
    # bed, not that it failed -- there is nothing for it to repair.
    advisory = {"wall_printable", "holes_printable", "fits_bed"}
    failed = [
        name for name, value in checks.items() if value is False and name not in advisory
    ]
    warned = [name for name, value in checks.items() if value is False and name in advisory]
    lines: list[str] = []
    if gate.get("passes"):
        lines.append("PASS: printable, all gate checks clear")
    elif failed:
        detail = ", ".join(failed)
        if "wall_printable" in failed and readings:
            detail = (
                f"wall_printable: {min(readings):.2f}mm at the thinnest point, needs >= "
                f"0.80mm; failing: {', '.join(failed)}"
            )
        lines.append(f"FAIL {detail}")
    else:
        lines.append("PARTIAL: not gated (no checks reported)")

    if warned and gate.get("passes"):
        notes = []
        if "fits_bed" in warned:
            notes.append("larger than the bed, so it needs splitting to print")
        if "wall_printable" in warned and readings:
            notes.append(f"thinnest wall {min(readings):.2f}mm")
        if "holes_printable" in warned:
            notes.append(f"smallest hole {float(gate.get('min_hole_diameter_mm') or 0):.2f}mm")
        if notes:
            lines.append(
                f"note (advisory, does not fail the part): {', '.join(notes)}"
            )
    lines.append(
        f"bbox={box} volume={float(measurement.get('volume_mm3') or 0.0):.1f}mm3 "
        f"solid={measurement.get('solid_count', '?')} "
        f"valid={measurement.get('valid')} watertight={measurement.get('watertight')}"
    )
    if (features.get("hole_count") or 0) > 0:
        diameters = features.get("hole_diameters_mm") or []
        shown = ",".join(f"{d:.2f}" for d in diameters[:6])
        lines.append(f"holes={features['hole_count']} diameters={shown}mm")
    if features.get("closed_end"):
        lines.append(f"closed_end=+{features['closed_end']}")
    if features.get("blind_bore"):
        depth = features.get("bore_depth_mm")
        lines.append(f"blind_bore depth={depth:.2f}mm" if depth else "blind_bore")
    if features.get("thread_like"):
        lines.append(f"thread_evidence={features.get('thread_evidence') or 'none'}")

    rest = [
        f"{name}={_flag(value)}"
        for name, value in checks.items()
        if name not in failed and name not in advisory
    ]
    if rest:
        lines.append("other checks: " + " ".join(rest))
    for warning in gate.get("warnings") or []:
        lines.append(f"warning: {warning}")
    return "\n".join(lines)


def failure_text(error: dict | None) -> str:
    """A kernel failure, which is the observation the model most needs to be exact about."""
    error = error or {}
    parts = [
        f"ok=False stage={error.get('stage', 'execute')} code={error.get('code', 'unknown')}",
        f"message: {(error.get('message') or 'no message').strip()[:600]}",
    ]
    traceback_text = (error.get("traceback") or "").strip()
    if traceback_text:
        parts.append("traceback:\n" + "\n".join(traceback_text.splitlines()[-15:]))
    return "\n".join(parts)


def assistant_turn(message: dict) -> dict:
    """The assistant message, keeping the tool calls and the reasoning it came with.

    The reasoning is kept because it is the trace this project exists to train on; a transcript
    that drops it produces rows with nothing to learn from.
    """
    turn: dict = {"role": "assistant", "content": message.get("content") or ""}
    reasoning = message.get("reasoning_content") or message.get("reasoning") or ""
    if reasoning:
        turn["reasoning_content"] = reasoning
    calls = message.get("tool_calls") or []
    if calls:
        turn["tool_calls"] = [
            {
                "id": call.get("id"),
                "type": "function",
                "function": {
                    "name": (call.get("function") or {}).get("name"),
                    "arguments": (call.get("function") or {}).get("arguments"),
                },
            }
            for call in calls
        ]
    return turn


def tool_turn(call_id: str, content: str) -> dict:
    return {"role": "tool", "tool_call_id": call_id, "content": content}


def nudge_turn(text: str) -> dict:
    """A harness prompt that does not read as a new user request.

    Wrapped in <tool_response> for the same reason the render turn was: Qwen3.5 decides whether to
    keep prior reasoning by whether the last user turn starts with <tool_response>. A bare user turn
    here would silently drop every thinking block before it -- the trace this corpus exists to
    keep. (Mirrors scripts/pretrial_teacher.py:nudge_turn, which adds its prompt_kind there.)
    """
    return {"role": "user", "content": f"<tool_response>\n{text}\n</tool_response>"}


def finished(message: dict) -> bool:
    """The model ends the loop by answering without calling a tool.

    Answering means saying something. A tool-free reply with no content is a reply that was cut off
    at the token limit, not a decision to stop: treating the two the same ended 20 of 50 pilot cases
    with no build attempted, discarding designs that were already complete in the reasoning trace.
    """
    if message.get("tool_calls"):
        return False
    return bool(str(message.get("content") or "").strip())


def tool_calls(message: dict) -> list[dict]:
    return list(message.get("tool_calls") or [])
