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

import base64
import json
from dataclasses import dataclass
from pathlib import Path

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

    failed = [name for name, value in checks.items() if value is False]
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

    rest = [f"{name}={_flag(value)}" for name, value in checks.items() if name not in failed]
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


def render_turn(png_path: str) -> dict:
    """The render comes back as a user turn carrying the PNG bytes, not a path to them.

    Tool messages are text-only in the OpenAI shape, so the picture rides as a user turn. It rides
    as bytes because a path is worse than no picture at all: a template that cannot render images
    stringifies the content list, and the student's context then literally contained
    ``{'type': 'image_path', 'path': '/tmp/a.png'}`` -- verified, not guessed. That is a
    machine-specific path pretending to be a picture, and the model has no way to tell the
    difference.

    The wire shape is the one :func:`partcraft.vlm_judge.build_judge_messages` already sends, so a
    render is encoded the same way wherever it enters a conversation. Reading the file is the whole
    of the function's effect on the world: it holds no state, writes nothing, and returns the same
    turn for the same bytes.
    """
    image = base64.b64encode(Path(png_path).read_bytes()).decode("ascii")
    return {
        "role": "user",
        "content": [
            {
                "type": "text",
                "text": (
                    # Wrapped as a tool response on purpose. Qwen3.5 renders assistant reasoning
                    # only for turns after the last *real* user query, and it decides that by
                    # testing whether the user content starts with "<tool_response>". A bare user
                    # turn here silently drops the thinking from every earlier build -- the trace
                    # this project exists to capture -- so the render announces itself as a tool
                    # response and leaves `last_query_index` alone.
                    "<tool_response>\n4-view render of the part you just built: front, right, "
                    "top and isometric. The measurements are in the tool result above.\n"
                    "</tool_response>"
                ),
            },
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image}"}},
        ],
    }


def train_on(conversation: list[dict]) -> list[int]:
    """Every assistant turn is a target: the tool calls are the behaviour being taught.

    A turn that produced neither text nor a call is kept in the transcript because it happened, but
    training on silence teaches silence.
    """
    return [
        index
        for index, message in enumerate(conversation)
        if message.get("role") == "assistant"
        and (str(message.get("content") or "").strip() or message.get("tool_calls"))
    ]


def finished(message: dict) -> bool:
    """The model ends the loop by answering without calling a tool."""
    return not (message.get("tool_calls") or [])


def tool_calls(message: dict) -> list[dict]:
    return list(message.get("tool_calls") or [])
