"""Stage-0 pre-trial: one teacher, a few freeform prompts, a bounded repair loop.

Three questions have to be answered before a teacher bake-off means anything, and each is
cheaper to answer on five prompts than on fifteen:

1. **Does the teacher emit a program at all, and does it stop thinking?** A reasoning model whose
   thinking outruns the token budget returns an empty string that looks like a refusal and is not
   one. Every attempt records ``finish_reason``, reasoning tokens and output length so that
   failure is named, and a truncated reply is retried once with the plan already assumed done.
2. **Is the thinking readable?** ``reasoning_chars`` against ``encrypted_reasoning_blobs`` is the
   direct I1 probe. A teacher that returns only encrypted reasoning can be a judge or a repairer,
   but it cannot be the source of a trained-in trace.
3. **Does the repair loop converge?** Two feedback channels, both bounded: the kernel's typed
   error packet when the program does not run, and the judge's critique when it runs and does not
   look like the request. Attempts are scored and the best one is kept, because a "repair" round
   can make a part worse and a loop that keeps the last answer instead of the best one ships it.

What this script is not: a benchmark. n=5 with a hand-checked card is a screen. Nothing here
computes a rate with a confidence interval, and no number it prints should be quoted as one.

Run it where cadquery and an SVG rasteriser are installed::

    nix develop -c uv run python scripts/pretrial_teacher.py \\
        --model opencode-go/deepseek-v4.1-flash \\
        --prompts /tmp/pretrial/prompts.jsonl --out /tmp/pretrial/run-x

The prompt file is JSONL with ``{"case_id": ..., "prompt": ...}`` per line.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from partcraft.agent_loop import (
    CENSUS_VERSION,
    TOOL_SPECS,
    ProgramState,
    ToolRefused,
    assistant_turn,
    census_text,
    failure_text,
    finished,
    resolve,
    strip_fence,
    tool_calls,
    tool_turn,
)
from partcraft.contract import OutputContractError, extract_program
from partcraft.dfam import minimum_wall
from partcraft.features import analyse as analyse_features
from partcraft.print_judge import slice_stl
from partcraft.prompts import CAD_SYSTEM_PROMPT, CAD_SYSTEM_PROMPT_SHA256
from partcraft.retry import _failure_line, is_retryable
from partcraft.vlm_judge import (
    build_judge_messages,
    judge_satisfied,
    parse_verdict,
)

KERNEL_REPAIR = """The program you wrote did not build a part.

Failure: {code} at the {stage} stage
Message: {message}
{line_block}
Kernel output:
```
{detail}
```

Fix the cause and reply with one complete corrected program in a fenced python block. Keep every
feature the request asked for: a program that runs because it dropped the hard part is a worse
answer than one that fails honestly.
"""

FORMAT_REPAIR = """Your reply did not contain a program I can execute as-is: {reason}

Reply with exactly one fenced python code block and nothing else, starting with ```python.
"""

TRUNCATED_RECOVERY = """{prompt}

You have already thought this through. Write the program now: one fenced python code block, and
nothing outside it.
"""

VISUAL_REPAIR = """A reviewer looked at a 4-view render of the part your last program built and
rejected it.

{critique}

Here is the program that produced it:

```python
{program}```

Fix the part so it passes. Keep everything the reviewer did not complain about, and reply with the
complete corrected program.
"""

# The gate enforces bed fit, so the model has to be told the bed. Without this the teacher draws a
# realistic 405 mm coat hanger for a 250 mm printer, the gate rejects it as unprintable, and the
# repair turn shrinks it into something that is no longer a hanger. The repo's own teacher.py keeps
# a print-constraint appendix opt-in for the same reason it exists here: it changes what is drawn.
PRINT_CONSTRAINTS = (
    "\nThe printer bed is {x} x {y} x {z} mm. The whole part must fit inside it in the orientation "
    "it prints in. If the everyday object you would make is larger than that, redesign it to fit "
    "rather than leaving it oversized."
)

THINKING_BUDGET = (
    "\nSpend at most {words} words of reasoning, then write the code. Do not keep planning past "
    "that point; a workable program now beats a perfect one that is never written."
)


@dataclass
class Attempt:
    index: int
    prompt_kind: str
    latency_s: float
    finish_reason: str | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    reasoning_tokens: int | None = None
    reasoning_chars: int = 0
    encrypted_reasoning_blobs: int = 0
    content_chars: int = 0
    contract_error: str | None = None
    program: str | None = None
    executable: bool = False
    execution_error: dict | None = None
    measurement: dict | None = None
    features: dict | None = None
    montage_png: str | None = None
    gate: dict | None = None
    judge: dict | None = None
    judge_error: str | None = None
    # The reply verbatim: a carried conversation is replayed from these, so counting characters
    # was never enough.
    reply_content: str = ""
    reply_reasoning: str = ""

    @property
    def bbox_mm(self) -> dict | None:
        return (self.measurement or {}).get("bbox_mm")

    @property
    def passes_gate(self) -> bool:
        """Whether the row may enter a dataset: kernel, DfAM and slicer, no model involved."""
        return bool((self.gate or {}).get("passes"))

    @property
    def score(self) -> tuple:
        """Ordering used to keep the best attempt, not the last one.

        The determinants come first and the judge's opinion last, so a part that clears the
        deterministic gate always outranks one that merely looks better to a model.
        """
        verdict = self.judge or {}
        return (
            1 if self.executable else 0,
            1 if self.passes_gate else 0,
            float(verdict.get("overall_score") or 0.0),
            -self.index,
        )


@dataclass
class Case:
    case_id: str
    prompt: str
    attempts: list[Attempt] = field(default_factory=list)
    # "transcript" once a run carries one conversation; "single_turn" for the stateless path.
    row_shape: str = "single_turn"

    @property
    def best(self) -> Attempt:
        return max(self.attempts, key=lambda attempt: attempt.score)

    @property
    def passes_gate(self) -> bool:
        return self.best.passes_gate

    @property
    def regressed(self) -> bool:
        """True when keeping the first attempt beat keeping the last one."""
        return len(self.attempts) > 1 and self.best is not self.attempts[-1]


_RATE_LOCK = threading.Lock()
_RATE_NEXT = [0.0]


def _wait_for_rate_slot(rpm: float) -> None:
    """Keep the whole process under a requests-per-minute ceiling.

    A free tier is cheap in money and expensive in time, and its limits are per minute and per
    concurrency, not per token. Sleeping here is the difference between a 4-hour free run and an
    account throttled into failures that look like model defects.
    """
    if rpm <= 0:
        return
    interval = 60.0 / rpm
    with _RATE_LOCK:
        now = time.monotonic()
        wait = _RATE_NEXT[0] - now
        _RATE_NEXT[0] = max(now, _RATE_NEXT[0]) + interval
    if wait > 0:
        time.sleep(wait)


def post_json(base_url: str, payload: dict, *, timeout_s: int, api_key: str | None,
              rpm: float = 0) -> dict:
    import httpx

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    _wait_for_rate_slot(rpm)
    url = f"{base_url.rstrip('/')}/chat/completions"
    response = httpx.post(url, json=payload, headers=headers, timeout=timeout_s)
    response.raise_for_status()
    return response.json()


class Teacher:
    """One OpenAI-compatible endpoint, with the sampling knobs optional on purpose.

    ``temperature`` is omitted rather than defaulted: some reasoning endpoints reject any value
    other than 1, and a pre-trial that 400s on turn one learns nothing about the geometry.
    """

    def __init__(
        self,
        base_url: str,
        model: str,
        *,
        max_tokens: int,
        temperature: float | None,
        top_p: float | None,
        reasoning_effort: str | None,
        timeout_s: int,
        api_key: str | None,
        rpm: float = 0,
    ) -> None:
        self.base_url = base_url
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.top_p = top_p
        self.reasoning_effort = reasoning_effort
        self.timeout_s = timeout_s
        self.api_key = api_key
        self.rpm = float(rpm or 0)

    def child(self, model: str, *, max_tokens: int) -> Teacher:
        return Teacher(
            self.base_url,
            model,
            max_tokens=max_tokens,
            temperature=None,
            top_p=None,
            reasoning_effort=self.reasoning_effort,
            timeout_s=self.timeout_s,
            api_key=self.api_key,
        )

    def chat(
        self,
        messages: list[dict],
        *,
        effort: str | None = None,
        tools: list[dict] | None = None,
    ) -> tuple[dict, float]:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "max_tokens": self.max_tokens,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        for key, value in (
            ("temperature", self.temperature),
            ("top_p", self.top_p),
            ("reasoning_effort", effort if effort is not None else self.reasoning_effort),
        ):
            if value is not None:
                payload[key] = value
        started = time.monotonic()
        reply = post_json(
            self.base_url,
            payload,
            timeout_s=self.timeout_s,
            api_key=self.api_key,
            rpm=self.rpm,
        )
        return reply, time.monotonic() - started


def record_reasoning(attempt: Attempt, message: dict, usage: dict) -> None:
    """Capture what arrived, and refuse to call encrypted reasoning an absent answer."""
    details = message.get("reasoning_details") or []
    encrypted = [item for item in details if str(item.get("type", "")).endswith("encrypted")]
    readable = message.get("reasoning_content") or message.get("reasoning") or ""
    attempt.reasoning_chars = len(readable.strip())
    attempt.reply_reasoning = readable.strip()
    attempt.encrypted_reasoning_blobs = len(encrypted)
    attempt.prompt_tokens = usage.get("prompt_tokens")
    attempt.completion_tokens = usage.get("completion_tokens")
    attempt.reasoning_tokens = (usage.get("completion_tokens_details") or {}).get(
        "reasoning_tokens"
    )


def shape_from_step(step_path: Path):
    """The shape the worker exported, so rendering and the predicates read what was measured.

    Re-executing the program here was a second chance to disagree with the kernel: one attempt in
    fifteen ran in the worker and failed in this process, and the row was discarded for a difference
    between two ways of building the same part.
    """
    import cadquery as cq

    if not step_path.exists() or step_path.stat().st_size == 0:
        return None
    try:
        return cq.importers.importStep(str(step_path)).val()
    except Exception:
        return None


def run_attempt(
    teacher: Teacher,
    case: Case,
    messages: list[dict],
    case_dir: Path,
    *,
    index: int,
    prompt_kind: str,
    effort: str | None,
    judge: Teacher | None,
    slice_part: bool = True,
    judge_effort: str | None = None,
) -> Attempt:
    attempt = Attempt(index=index, prompt_kind=prompt_kind, latency_s=0.0)
    try:
        reply, elapsed = teacher.chat(messages, effort=effort)
    except Exception as error:  # transport, or a rejected sampling knob
        attempt.contract_error = f"request failed: {error}"
        return attempt
    attempt.latency_s = elapsed

    choice = (reply.get("choices") or [{}])[0]
    attempt.finish_reason = choice.get("finish_reason")
    message = choice.get("message") or {}
    record_reasoning(attempt, message, reply.get("usage") or {})

    content = message.get("content") or ""
    attempt.reply_content = content
    attempt.content_chars = len(content)
    if not content.strip():
        attempt.contract_error = (
            f"empty content after {attempt.completion_tokens} tokens "
            f"({attempt.reasoning_tokens} reasoning) with finish_reason={attempt.finish_reason}"
        )
        return attempt

    try:
        program = extract_program(content)
    except OutputContractError as error:
        attempt.contract_error = f"{error}: {content[:200]!r}"
        return attempt
    attempt.program = program
    (case_dir / f"attempt-{index}.py").write_text(program)
    return evaluate_program(
        attempt,
        program,
        case,
        case_dir,
        index=index,
        slice_part=slice_part,
        judge=judge,
        judge_effort=judge_effort,
    )


def evaluate_program(
    attempt: Attempt,
    program: str,
    case: Case,
    case_dir: Path,
    *,
    index: int,
    slice_part: bool,
    judge: Teacher | None,
    judge_effort: str | None,
    skip_montage: bool = False,
) -> Attempt:
    """Execute one program, gate it, render it, and optionally ask the judge.

    Shared by the scripted loop and the agent loop on purpose: both must produce the same evidence
    for the same program, or two rows that look alike in the manifest were accepted differently.
    """
    from partcraft.executor import execute
    from partcraft.render import render_views_png

    stl_path = case_dir / f"attempt-{index}.stl"
    step_path = case_dir / f"attempt-{index}.step"
    outcome = execute(
        program, timeout_s=120, export_stl=True, stl_path=stl_path, step_path=step_path
    )
    attempt.executable = outcome.ok
    if not outcome.ok:
        attempt.execution_error = outcome.error
        return attempt
    attempt.measurement = outcome.measurement

    if (attempt.measurement or {}).get("solid_count") != 1 or attempt.bbox_mm is None:
        attempt.executable = False
        attempt.execution_error = {"stage": "measure", "message": "not one solid to render"}
        return attempt

    # Rendering and the predicates read the worker's own export rather than a local re-run, so
    # there is exactly one kernel answer per attempt.
    shape = shape_from_step(step_path)
    if shape is None:
        attempt.execution_error = {"stage": "render", "message": "could not rebuild shape"}
        attempt.executable = False
        return attempt

    attempt.gate = _gate(
        attempt,
        outcome,
        shape,
        stl_path=stl_path,
        gcode_path=case_dir / f"attempt-{index}.gcode",
        slice_part=slice_part,
    )

    montage = case_dir / f"attempt-{index}.png"
    try:
        # Features are measured, never inferred from the picture: blind bore, closed end and a
        # helical ridge are predicates here so the judge is not asked to confirm them.
        attempt.features = analyse_features(shape, attempt.measurement).to_dict()
        # The montage is for a human reading a failure, not for the row, and PIL rendering holds the
        # GIL: with a wide pool the renders serialise onto one core, which stalls every worker's
        # next request and leaves the deployment idle between bursts.
        if not skip_montage:
            render_views_png(shape, attempt.measurement, montage)
            attempt.montage_png = str(montage)
    except Exception as error:
        attempt.execution_error = {"stage": "render", "message": str(error)}
        attempt.executable = False
        return attempt

    if judge is None:
        return attempt
    try:
        verdict_reply, _ = judge.chat(
            build_judge_messages(case.prompt, montage, attempt.measurement, attempt.features),
            # Not hardcoded: `none` is valid for some models and a 400 for others (savant accepts
            # only low/high/max), and a fixed value silently loses every verdict.
            effort=judge_effort,
        )
        verdict_text = ((verdict_reply.get("choices") or [{}])[0].get("message") or {}).get(
            "content"
        ) or ""
        attempt.judge = parse_verdict(verdict_text)
        (case_dir / f"attempt-{index}.verdict.json").write_text(
            json.dumps(attempt.judge, indent=2) + "\n"
        )
    except Exception as error:
        attempt.judge_error = str(error)
    return attempt


def _gate(
    attempt: Attempt,
    outcome,
    shape,
    *,
    stl_path: Path,
    gcode_path: Path,
    slice_part: bool,
) -> dict:
    """The deterministic acceptance gate: kernel, DfAM and the pinned slicer.

    A row's acceptance is decided here and nowhere else. Every check is reproducible from the
    program and the pinned profile, so a number reported over a dataset is one somebody else can
    re-derive. The judge's opinion is recorded beside this block and is never read by it.

    The wall check deliberately needs two independent sample densities to agree. ``minimum_wall``
    casts rays from sampled points on each face, so its answer depends on how many points it takes:
    on one correct threaded cap it reported 1.45, 1.37, 1.32, 1.30 and 0.13 mm as the sample count
    rose, against a true minimum near 1.3 mm. A single reading therefore is not evidence that a
    wall is thin, and failing a row on one rejects every threaded part in the corpus.
    """
    measurement = attempt.measurement or {}
    dfam = outcome.dfam or {}
    threshold = float(dfam.get("minimum_wall_threshold_mm") or 0.8)

    sparse = dfam.get("min_wall_mm")
    dense = minimum_wall(shape, samples_per_face=13) if shape is not None else None
    readings = [wall for wall in (sparse, dense) if wall is not None]
    wall_thin = all(wall < threshold for wall in readings) if readings else None
    wall_disagreed = len(readings) == 2 and (readings[0] < threshold) != (readings[1] < threshold)

    hole_diameter = dfam.get("min_hole_diameter_mm")
    hole_threshold = float(dfam.get("minimum_hole_threshold_mm") or 2.0)
    checks: dict[str, bool | None] = {
        "one_solid": measurement.get("solid_count") == 1,
        "valid": measurement.get("valid") is True,
        "watertight": measurement.get("watertight") is True,
        "volume_positive": float(measurement.get("volume_mm3") or 0.0) > 0.0,
        "fits_bed": dfam.get("fits_bed") is True,
        "holes_printable": None if hole_diameter is None else hole_diameter >= hole_threshold,
        "wall_printable": None if wall_thin is None else not wall_thin,
    }

    slicer: dict | None = None
    if slice_part and stl_path.exists():
        try:
            slicer = slice_stl(stl_path, gcode_path)
            gcode_exists = gcode_path.is_file() and gcode_path.stat().st_size > 0
            checks["sliced"] = slicer["returncode"] == 0 and gcode_exists
            # The slice is the check; the G-code is not evidence anyone reads. Keeping it costs
            # 5-40 MB per attempt, which at 2592 cases is tens of gigabytes -- and a full disk turns
            # into an OSError inside execute, i.e. a dead case.
            try:
                gcode_path.unlink(missing_ok=True)
            except OSError:
                pass
        except Exception as error:
            # A slicer that cannot run is unmeasured, not failed: recording it as a failure would
            # reject every row on a machine without PrusaSlicer.
            checks["sliced"] = None
            attempt.judge_error = attempt.judge_error or f"slicer unavailable: {error}"

    # Wall and hole size are advisory. Both are sampled measurements of features that make a part
    # look credible -- chamfers, knurling, thread crests, small drain holes -- and a rejection here
    # removes exactly those from the corpus, at the price the reviewer measured: a flat 5 mm plate
    # reported as 0.04 mm thick, and the model thickening it to satisfy a wrong number. They stay in
    # the census so the student sees them, and the four checks that are exact decide the row.
    # Bed fit is advisory for the same reason wall thickness is: it measures the printer, not the
    # answer. A request for a 520 mm monitor riser is a correct request, and a part built to that
    # size is the correct answer -- rejecting it punishes the model for following instructions.
    # Because such a part cannot be plated, the slice result says nothing about it either, so it is
    # recorded as unmeasured rather than failed.
    over_bed = checks.get("fits_bed") is False
    if over_bed:
        checks["sliced"] = None

    advisory = {"wall_printable", "holes_printable", "fits_bed"}
    decided = {
        name: value
        for name, value in checks.items()
        if value is not None and name not in advisory
    }
    warnings = list(dfam.get("hard_warnings") or [])
    if over_bed:
        warnings.append(
            "part is larger than the bed, so the slice check does not apply; "
            "print it in pieces or on a bigger printer"
        )
    if wall_disagreed:
        warnings.append(
            f"wall readings disagree ({readings[0]:.2f} mm at one density, {readings[1]:.2f} mm "
            f"at another), so the thin-wall check did not fail the row"
        )
    return {
        "checks": checks,
        "passes": all(decided.values()),
        "warnings": warnings,
        "wall_readings_mm": readings,
        "min_hole_diameter_mm": hole_diameter,
        "unmeasured": [name for name, value in checks.items() if value is None],
    }


def gate_repair_messages(prompt: str, attempt: Attempt) -> list[dict]:
    """Hand back the deterministic complaints, which are the ones worth fixing first."""
    gate = attempt.gate or {}
    complaints = [str(item) for item in gate.get("warnings") or []]
    for name, value in (gate.get("checks") or {}).items():
        if value is False:
            complaints.append(name.replace("_", " "))
    body = "This part fails the printability gate:\n" + "\n".join(
        f"- {item}" for item in complaints or ["unspecified gate failure"]
    )
    return [
        {"role": "system", "content": base_system_prompt()},
        {
            "role": "user",
            "content": f"{prompt}\n\n{body}\n\n"
            "Fix exactly these faults and reply with the complete corrected program. "
            "Keep every feature the request asked for.",
        },
    ]


def kernel_repair_messages(prompt: str, attempt: Attempt) -> list[dict]:
    error = attempt.execution_error or {}
    line = _failure_line(error) if error.get("traceback") else None
    detail = (error.get("traceback") or error.get("message") or "").strip().splitlines()
    body = KERNEL_REPAIR.format(
        code=error.get("code", "unknown"),
        stage=error.get("stage", "execute"),
        message=(error.get("message") or "no message").strip()[:600],
        line_block=f"At line {line} of your program.\n" if line else "",
        detail="\n".join(detail[-15:]),
    )
    return [
        {"role": "system", "content": base_system_prompt()},
        {"role": "user", "content": f"{prompt}\n\n{body}"},
    ]


def format_repair_messages(prompt: str, attempt: Attempt) -> list[dict]:
    reason = attempt.contract_error or "no fenced python block"
    return [
        {"role": "system", "content": base_system_prompt()},
        {"role": "user", "content": f"{prompt}\n\n" + FORMAT_REPAIR.format(reason=reason)},
    ]


def recovery_messages(prompt: str) -> list[dict]:
    return [
        {"role": "system", "content": base_system_prompt()},
        {"role": "user", "content": TRUNCATED_RECOVERY.format(prompt=prompt)},
    ]


def visual_repair_messages(prompt: str, attempt: Attempt) -> list[dict]:
    verdict = attempt.judge or {}
    complaint = str(verdict.get("brief_critique") or "").strip()
    defects = verdict.get("fatal_defects") or []
    if defects:
        complaint += "\nDefects:\n" + "\n".join(f"- {item}" for item in defects)
    return [
        {"role": "system", "content": base_system_prompt()},
        {
            "role": "user",
            "content": f"{prompt}\n\n"
            + VISUAL_REPAIR.format(critique=complaint, program=attempt.program or ""),
        },
    ]


def repair_bodies(attempt: Attempt, case_prompt: str, *, carried: bool) -> dict[str, str]:
    """The text of every repair turn, keyed by the action that asks for it.

    In a carried conversation the request and the failing program are already above the new turn,
    so repeating them spends context on what the model can read. The stateless path passes
    ``carried=False`` and gets today's fully self-contained text back.
    """
    error = attempt.execution_error or {}
    line = _failure_line(error) if error.get("traceback") else None
    detail = (error.get("traceback") or error.get("message") or "").strip().splitlines()
    gate = attempt.gate or {}
    complaints = [str(item) for item in gate.get("warnings") or []]
    for name, value in (gate.get("checks") or {}).items():
        if value is False:
            complaints.append(name.replace("_", " "))
    verdict = attempt.judge or {}
    critique = str(verdict.get("brief_critique") or "").strip()
    defects = verdict.get("fatal_defects") or []
    if defects:
        critique += "\nDefects:\n" + "\n".join(f"- {item}" for item in defects)

    return {
        "format_repair": FORMAT_REPAIR.format(
            reason=attempt.contract_error or "no fenced python block"
        ),
        "truncated_recovery": TRUNCATED_RECOVERY.format(prompt=case_prompt),
        "kernel_repair": KERNEL_REPAIR.format(
            code=error.get("code", "unknown"),
            stage=error.get("stage", "execute"),
            message=(error.get("message") or "no message").strip()[:600],
            line_block=f"At line {line} of your program.\n" if line else "",
            detail="\n".join(detail[-15:]),
        ),
        "gate_repair": "This part fails the printability gate:\n"
        + "\n".join(f"- {item}" for item in complaints or ["unspecified gate failure"])
        + "\n\nFix exactly these faults and reply with the complete corrected program. "
        "Keep every feature the request asked for.",
        "visual_repair": VISUAL_REPAIR.format(
            critique=critique,
            program="the program above" if carried else f"```python\n{attempt.program or ''}```",
        ),
    }


def append_turn(conversation: list[dict], attempt: Attempt, body: str | None) -> None:
    """Append the reply, then the observation answering it, into one growing conversation."""
    conversation.append(
        {
            "role": "assistant",
            "content": attempt.reply_content,
            "reasoning_content": attempt.reply_reasoning,
            "prompt_kind": attempt.prompt_kind,
        }
    )
    if body is not None:
        conversation.append({"role": "user", "content": body, "prompt_kind": "observation"})


def transcript_turns(conversation: list[dict]) -> list[int]:
    """Which turns carry loss: the assistant turns that produced a program.

    A turn that emitted nothing, or prose with no program, is kept because it happened, but
    training on it teaches the shape of a failure rather than an answer.
    """
    return [
        index
        for index, message in enumerate(conversation)
        if message.get("role") == "assistant" and str(message.get("content") or "").strip()
    ]


def conversation_tokens(conversation: list[dict]) -> int:
    """A cheap upper bound on the conversation, so a loop stops before overrunning a window.

    Deliberately rough: the trainer measures the real count with the tokenizer, and all this has to
    decide is whether another turn fits.
    """
    chars = sum(
        len(str(message.get("content") or "")) + len(str(message.get("reasoning_content") or ""))
        for message in conversation
    )
    return int(chars / 3.0)


_THINKING_BUDGET_WORDS = 0
_BED_MM: tuple[int, int, int] | None = None


def base_system_prompt() -> str:
    """The spec's prompt, plus whatever this run has to tell the model to be judged fairly.

    A run that appends anything records the digest of what it actually sent, because a digest of a
    prompt the model never saw would make every comparison in the manifest meaningless.
    """
    prompt = CAD_SYSTEM_PROMPT
    if _THINKING_BUDGET_WORDS:
        prompt += THINKING_BUDGET.format(words=_THINKING_BUDGET_WORDS)
    if _BED_MM is not None:
        prompt += PRINT_CONSTRAINTS.format(x=_BED_MM[0], y=_BED_MM[1], z=_BED_MM[2])
    return prompt


def system_prompt_digest() -> str:
    import hashlib

    return hashlib.sha256(base_system_prompt().encode("utf-8")).hexdigest()


def next_action(case: Case, args: argparse.Namespace, counts: dict[str, int]) -> str | None:
    """Which repair, if any, this case earns next.

    Kernels, gates and formats repair the *failing* program. A judge's complaint repairs the *best*
    program so far, because repairing the last one is how a loop compounds its own regression.

    The judge drives repair and nothing else. Its verdict never accepts or rejects a row: a part it
    mislikes is still a usable training row if the kernel, DfAM and slicer pass it, and deleting
    those rows would bias the corpus toward whatever the census happened to say.
    """
    last = case.attempts[-1]
    if len(case.attempts) >= args.max_attempts:
        return None

    truncated = last.finish_reason == "length" and last.content_chars == 0
    if truncated and counts["recovery"] < 1:
        return "truncated_recovery"
    if last.contract_error and counts["format"] < 1:
        return "format_repair"
    if not last.executable:
        error = last.execution_error or {}
        if error and is_retryable(error) and counts["kernel"] < args.max_kernel_repairs:
            return "kernel_repair"
        return None
    if not last.passes_gate:
        if last.gate is not None and counts["gate"] < args.max_gate_repairs:
            return "gate_repair"
        return None
    if last.judge is not None and not judge_satisfied(last.judge):
        if counts["visual"] < args.max_visual_repairs:
            return "visual_repair"
    return None


def run_agent_case(
    teacher: Teacher, case: Case, out_dir: Path, args: argparse.Namespace
) -> Case:
    """The tool loop: the model calls build/edit, the harness executes and answers.

    The model decides what to try and when it is finished. It never decides acceptance: a build that
    fails the gate is reported as failing, and the case keeps its best-scoring build whatever the
    model concludes about its own work. The program is held here, so an edit lands on the same text
    the kernel last saw and nothing has to be retyped.
    """
    case_dir = out_dir / case.case_id
    case_dir.mkdir(parents=True, exist_ok=True)
    judge = teacher if args.judge_model in (None, teacher.model) else teacher.child(
        args.judge_model, max_tokens=args.judge_max_tokens
    )
    budget = int(getattr(args, "max_context_tokens", 0) or 0)
    max_calls = int(getattr(args, "max_tool_calls", 4) or 4)
    max_truncations = int(getattr(args, "max_truncations", 2) or 0)

    state = ProgramState()
    # Which conversation turn carried which attempt, so loss can be decided by what the build did
    # rather than by a turn having any text in it.
    attempt_turns: list[tuple[Attempt, int]] = []
    conversation: list[dict] = [
        {"role": "system", "content": base_system_prompt()},
        {"role": "user", "content": case.prompt},
    ]
    capped = False
    calls_made = 0
    # A truncated reply is not a finished one. The model spent its whole budget reasoning and never
    # reached the tool call -- 20 of 50 in one run, each ending mid-word. Ending the case there
    # throws away the design work and records a failure the model never had the chance to make.
    truncations = 0
    refusals = 0

    while calls_made < max_calls:
        try:
            reply, elapsed = teacher.chat(conversation, effort=args.effort, tools=TOOL_SPECS)
        except Exception as error:
            case.attempts.append(
                Attempt(
                    index=len(case.attempts) + 1,
                    prompt_kind="transport",
                    latency_s=0.0,
                    contract_error=f"request failed: {error}",
                )
            )
            break
        choice = (reply.get("choices") or [{}])[0] or {}
        message = choice.get("message") or {}
        conversation.append(assistant_turn(message))
        reply_turn = len(conversation) - 1
        # Either the provider says the reply hit the cap, or it did not and the reply is empty --
        # both are the same failure and both deserve the nudge rather than the end of the case.
        truncated = choice.get("finish_reason") == "length" or (
            not message.get("tool_calls") and not str(message.get("content") or "").strip()
        )
        if truncated and tool_calls(message) and not all_calls_parse(message):
            # A cut-off call can carry half a program. Keeping it leaves an assistant turn whose
            # tool_calls no tool message answers -- a transcript the chat template refuses -- and
            # executing the half it carries grades a program the model never finished.
            # The call is dropped and the turn kept as prose, so the nudge has somewhere to go.
            message = dict(message)
            message["tool_calls"] = []
            conversation[reply_turn] = assistant_turn(message)
        if truncated and truncations < max_truncations:
            truncations += 1
            conversation.append(nudge_turn(
                "You ran out of output space before calling a tool. Do not restart: call build now "
                "with the program you have already designed."
            ))
            continue
        if finished(message):
            break

        for call in tool_calls(message):
            name = (call.get("function") or {}).get("name") or ""
            arguments = (call.get("function") or {}).get("arguments")
            call_id = str(call.get("id") or f"call-{calls_made}")
            try:
                program, note = resolve(state, name, arguments)
            except ToolRefused as refusal:
                # A refused call never reached the kernel, so it does not spend a build slot: three
                # fumbled arguments would otherwise end a case with nothing attempted -- the
                # zero-attempt failure through another door. It is bounded separately so a model
                # that only refuses cannot loop.
                refusals += 1
                conversation.append(tool_turn(call_id, f"refused: {refusal}"))
                if refusals > max_calls:
                    break
                continue
            calls_made += 1

            attempt = Attempt(
                index=len(case.attempts) + 1,
                prompt_kind=name,
                latency_s=elapsed,
                reply_content=str(message.get("content") or ""),
                reply_reasoning=str(
                    message.get("reasoning_content") or message.get("reasoning") or ""
                ).strip(),
            )
            attempt.program = program
            (case_dir / f"attempt-{attempt.index}.py").write_text(program)
            evaluate_program(
                attempt,
                program,
                case,
                case_dir,
                index=attempt.index,
                slice_part=not args.no_slice,
                judge=judge,
                judge_effort=args.judge_effort,
                skip_montage=getattr(args, "no_montage", False),
            )
            case.attempts.append(attempt)
            attempt_turns.append((attempt, reply_turn))

            if not attempt.executable:
                conversation.append(
                    tool_turn(call_id, failure_text(attempt.execution_error))
                )
            else:
                conversation.append(
                    tool_turn(
                        call_id,
                        note
                        + "\n"
                        + census_text(attempt.measurement, attempt.gate, attempt.features),
                    )
                )


            if budget and conversation_tokens(conversation) >= budget:
                capped = True
                break
        if capped or calls_made >= max_calls:
            break

    # The transcript has to end with the artefact the app would execute, so a run that stopped
    # mid-call gets one last answer with no tools offered. Without this the row ends on a tool
    # result and the student never sees how to finish.
    if conversation and conversation[-1].get("role") in ("tool", "user") \
            and not (conversation[-1].get("role") == "user"
                     and conversation[-1].get("prompt_kind") is None and len(conversation) == 2):
        try:
            reply, _ = teacher.chat(conversation, effort=args.effort, tools=None)
            message = (reply.get("choices") or [{}])[0].get("message") or {}
            conversation.append(assistant_turn(message))
        except Exception:  # noqa: BLE001 - a missing closing turn is recorded, not fatal
            pass

    if not any(message.get("role") == "assistant" for message in conversation[2:]):
        # The endpoint never answered. Writing a transcript here would record the case as finished,
        # and a queue that skips finished cases would never retry it -- one dead request would
        # silently delete a prompt from the corpus.
        case.row_shape = "dead_endpoint"
        return case

    case.row_shape = "tool_transcript"
    record = {
        "case_id": case.case_id,
        "prompt": case.prompt,
        "messages": conversation,
        "train_on": trained_turns(conversation, attempt_turns),
        "tool_calls": calls_made,
        "context_capped": capped,
        "conversation_tokens_estimate": conversation_tokens(conversation),
        "row_shape": "tool_transcript",
        "system_prompt_sha256": system_prompt_digest(),
        "census_version": CENSUS_VERSION,
        # The gate score comes from the best attempt, so the program a row carries has to come from
        # the same attempt. `final_program` is whatever the loop ended holding, which after a repair
        # round that made the part worse is not the program anyone accepted.
        "final_program": state.program,
        "best_attempt_index": case.best.index if case.attempts else None,
        # `case.best` is the highest-scoring attempt, and on a case where every attempt failed that
        # is still a failure. Recording it as a program made every case look gated, which inflated
        # pass rates by reading any program as a pass. The program is carried only when the attempt
        # actually cleared the gate; `gate_summary` still records what each attempt did.
        "best_program": (
            case.best.program if case.attempts and case.best.passes_gate else None
        ),
        # Why each attempt failed, so a corpus can be triaged without re-running it. Without this
        # a 22% failure rate is a number; with it, it is a list of things to fix.
        "truncations": truncations,
        "gate_summary": [
            {
                "index": attempt.index,
                "executable": attempt.executable,
                "passes": attempt.passes_gate,
                # The verdicts live under the gate's own "checks" key; flattening them is the
                # whole point, and the first version of this filtered them out and recorded {}.
                "checks": dict((attempt.gate or {}).get("checks") or {}),
                "unmeasured": list((attempt.gate or {}).get("unmeasured") or []),
            }
            for attempt in case.attempts
        ],
    }
    (case_dir / "conversation.json").write_text(json.dumps(record, indent=2) + "\n")
    return case


def all_calls_parse(message: dict) -> bool:
    """True when every tool call in the reply carries complete JSON arguments."""
    for call in tool_calls(message):
        arguments = (call.get("function") or {}).get("arguments")
        if isinstance(arguments, str) and arguments.strip():
            try:
                json.loads(arguments)
            except json.JSONDecodeError:
                return False
    return True


def nudge_turn(text: str) -> dict:
    """A harness prompt that does not read as a new user request.

    Wrapped in <tool_response> for the same reason the render turn was: Qwen3.5 decides whether to
    keep prior reasoning by whether the last user turn starts with <tool_response>. A bare user turn
    here would silently drop every  thinking block before it -- the trace this corpus exists to
    keep.
    """
    return {"role": "user", "content": f"<tool_response>\n{text}\n</tool_response>",
            "prompt_kind": "nudge"}


def carried_turns(
    conversation: list[dict], attempts: list[Attempt]
) -> list[int]:
    """The carried path appends one assistant turn per attempt, in order, then an observation.

    Pairing them lets the same rule apply as in the agent loop: a turn is trained when the build it
    produced passed. Without the pairing this path trained every assistant turn, including the ones
    whose programs the gate refused.
    """
    pairs: list[tuple[Attempt, int]] = []
    for index, message in enumerate(conversation):
        if message.get("role") == "assistant" and len(pairs) < len(attempts):
            pairs.append((attempts[len(pairs)], index))
    return trained_turns(conversation, pairs)


def trained_turns(
    conversation: list[dict], attempt_turns: list[tuple[Attempt, int]]
) -> list[int]:
    """Only the turns that produced a part the gate accepted.

    A turn that writes a broken program in answer to a clean prompt has, in its input, exactly the
    shape of a first-try pass: the model is shown a request and nothing about failure. Training it
    teaches the student to write that program. Measured on the pilot, 181 of 339 trained turns
    followed a failed build, so this is most of the harm in the corpus.

    The closing tool-free turn is trained only when it reproduces a gated program. A model that
    retypes from memory usually does not -- 31 of 40 sampled cases differed -- and that retyped
    program was never executed by anything.
    """
    gated = {attempt.index: attempt for attempt, _ in attempt_turns if attempt.passes_gate}
    # One assistant message can carry several calls. If any of them failed, the message contains
    # the failing program and there is no turn-level mask that can separate the two halves -- so the
    # whole message is out. Keeping it retrains a build the gate refused.
    by_turn: dict[int, list[Attempt]] = {}
    for attempt, turn in attempt_turns:
        by_turn.setdefault(turn, []).append(attempt)
    keep = {turn for turn, group in by_turn.items() if all(a.passes_gate for a in group)}
    # Re-sending an accepted program is the behaviour the prompt tells the model to avoid; training
    # it back in is the one thing that would make it stick. Keep the first turn per program.
    first_for_program: dict[str, int] = {}
    for attempt, turn in sorted(attempt_turns, key=lambda pair: pair[1]):
        if attempt.passes_gate and turn in keep:
            key = strip_fence(attempt.program or "")
            if key in first_for_program:
                keep.discard(turn)
            else:
                first_for_program[key] = turn
    if gated and conversation and conversation[-1].get("role") == "assistant":
        text = str(conversation[-1].get("content") or "")
        closing = strip_fence(text)
        if closing and any(
            closing == strip_fence(attempt.program or "") for attempt in gated.values()
        ):
            keep.add(len(conversation) - 1)
        elif "```" not in text and len(text.split()) >= 3:
            # The prompt asks for a short summary in whatever shape reads naturally. Three words is
            # the floor that separates a summary ("Done - 90 mm bracket.") from a fragment, and a
            # retype is still trained only when it matches, since it was never executed by anything.
            keep.add(len(conversation) - 1)
    return sorted(keep)


def one_case(teacher: Teacher, case: Case, out_dir: Path, args: argparse.Namespace) -> Case:
    """One case, either as independent attempts or as a single conversation that grows.

    The stateless path rebuilds a self-contained prompt for every repair, so the model never sees
    the program it wrote or the error it caused -- it is told about them. The carried path appends
    its own reply and then the observation that answers it, which is the loop the app runs and the
    only way a repair transcript can later be trained on.

    The harness still decides when the loop ends. Acceptance is the deterministic gate, not the
    model's opinion of its own work, so a case stops when the gate passes and the judge has nothing
    worth saying, or when the bounded budget runs out.
    """
    if getattr(args, "agent", False):
        return run_agent_case(teacher, case, out_dir, args)

    case_dir = out_dir / case.case_id
    case_dir.mkdir(parents=True, exist_ok=True)
    judge = teacher if args.judge_model in (None, teacher.model) else teacher.child(
        args.judge_model, max_tokens=args.judge_max_tokens
    )
    carried = bool(getattr(args, "carry_context", True))
    budget = int(getattr(args, "max_context_tokens", 0) or 0)

    conversation: list[dict] = [
        {"role": "system", "content": base_system_prompt()},
        {"role": "user", "content": case.prompt},
    ]
    counts = {"recovery": 0, "format": 0, "kernel": 0, "gate": 0, "visual": 0}
    capped = False
    action: str | None = "generate"

    while action is not None:
        if carried:
            messages = list(conversation)
        else:
            body = repair_bodies(
                case.best if action == "visual_repair" else case.attempts[-1],
                case.prompt,
                carried=False,
            )[action] if case.attempts else None
            joiner = "" if action == "truncated_recovery" else "\n\n"
            user = case.prompt if body is None else f"{case.prompt}{joiner}{body}"
            messages = [
                {"role": "system", "content": base_system_prompt()},
                {"role": "user", "content": user},
            ]

        attempt = run_attempt(
            teacher,
            case,
            messages,
            case_dir,
            index=len(case.attempts) + 1,
            prompt_kind=action,
            effort=args.effort if not case.attempts else args.effort_repair,
            judge=judge,
            slice_part=not args.no_slice,
            judge_effort=args.judge_effort,
        )
        case.attempts.append(attempt)
        if carried:
            append_turn(conversation, attempt, None)

        action = next_action(case, args, counts)
        if action is None:
            break
        counts[_COUNTS_KEY[action]] += 1
        if carried:
            if budget and conversation_tokens(conversation) >= budget:
                # Another turn would overrun the window. Stop here rather than truncate later: a
                # row that does not fit is dropped by the trainer, so it is worth no more calls.
                capped = True
                break
            source = case.best if action == "visual_repair" else case.attempts[-1]
            body = repair_bodies(source, case.prompt, carried=True)[action]
            conversation.append(
                {"role": "user", "content": body, "prompt_kind": "observation"}
            )

    if carried:
        case.row_shape = "transcript"
        record = {
            "case_id": case.case_id,
            "prompt": case.prompt,
            "messages": conversation,
            "train_on": carried_turns(conversation, case.attempts),
            "context_capped": capped,
            "conversation_tokens_estimate": conversation_tokens(conversation),
            "row_shape": "transcript",
            "system_prompt_sha256": system_prompt_digest(),
        }
        (case_dir / "conversation.json").write_text(json.dumps(record, indent=2) + "\n")
    return case


_COUNTS_KEY = {
    "truncated_recovery": "recovery",
    "format_repair": "format",
    "kernel_repair": "kernel",
    "gate_repair": "gate",
    "visual_repair": "visual",
}


def load_prompts(path: Path) -> list[Case]:
    cases = []
    for index, line in enumerate(Path(path).read_text().splitlines(), start=1):
        if not line.strip():
            continue
        row = json.loads(line)
        cases.append(
            Case(case_id=str(row.get("case_id") or f"case-{index:02d}"), prompt=row["prompt"])
        )
    return cases


def summarise(case: Case, model: str) -> dict:
    # A case can end with no attempts: every reply truncated, or no tool ever called. Indexing
    # attempts[0] raised IndexError there and took the whole manifest with it, after every case had
    # been paid for, because the manifest used to be written at the end.
    best = case.best if case.attempts else None
    first = case.attempts[0] if case.attempts else None
    verdict = (best.judge or {}) if best else {}
    return {
        "case_id": case.case_id,
        "prompt": case.prompt,
        "teacher_model": model,
        "attempts": [attempt.prompt_kind for attempt in case.attempts],
        "attempt_count": len(case.attempts),
        "best_index": best.index if best else None,
        "passes_gate": case.passes_gate,
        "gate": best.gate if best else None,
        "judge_advisory": {
            "satisfied": judge_satisfied(verdict) if best and best.judge else None,
            "overall_score": verdict.get("overall_score"),
            "matches_object_intent": verdict.get("matches_object_intent"),
            "note": "advisory only: never read when deciding whether a row is accepted",
        },
        "regressed": case.regressed,
        "best": {
            "executable": best.executable,
            "brief_critique": verdict.get("brief_critique"),
            "bbox_mm": best.bbox_mm,
            "solid_count": (best.measurement or {}).get("solid_count"),
            "montage_png": best.montage_png,
            "judge_error": best.judge_error,
            "execution_error": best.execution_error if best else None,
            "features": best.features if best else None,
        },
        "first": {
            "executable": first.executable if first else None,
            "reasoning_chars": first.reasoning_chars if first else None,
            "encrypted_reasoning_blobs": first.encrypted_reasoning_blobs if first else None,
            "reasoning_tokens": first.reasoning_tokens if first else None,
            "latency_s": round(first.latency_s, 1) if first else None,
            "finish_reason": first.finish_reason if first else None,
            "contract_error": first.contract_error,
        },
        "row_shape": case.row_shape,
        "wall_s": round(sum(attempt.latency_s for attempt in case.attempts), 1),
        "system_prompt_sha256": CAD_SYSTEM_PROMPT_SHA256,
        "sent_prompt_sha256": system_prompt_digest(),
        "bed_mm": list(_BED_MM) if _BED_MM else None,
    }


class AbortRun(RuntimeError):
    """The teacher stopped answering, so the run stops instead of burning the queue."""


def _install_stack_dump() -> None:
    """`kill -USR1` dumps every thread's stack, which is how a pool that looks idle is diagnosed."""
    try:
        import faulthandler
        import signal

        faulthandler.register(signal.SIGUSR1, all_threads=True)
    except (ImportError, AttributeError, ValueError):
        pass


def main(argv: list[str] | None = None) -> int:
    _install_stack_dump()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://bifrost.home.lab/v1")
    parser.add_argument("--model", required=True)
    parser.add_argument("--judge-model", default=None, help="defaults to --model")
    parser.add_argument("--prompts", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=12000,
        help="per reply; the case budget below is several times this on purpose",
    )
    parser.add_argument("--judge-max-tokens", type=int, default=8000)
    parser.add_argument(
        "--judge-effort", default=None, help="omitted by default: not every model accepts 'none'"
    )
    parser.add_argument("--temperature", type=float, default=None)
    parser.add_argument("--top-p", type=float, default=None)
    parser.add_argument("--effort", default=None, help="generation effort, e.g. low")
    parser.add_argument("--effort-repair", default=None, help="effort for repair turns")
    parser.add_argument("--thinking-budget-words", type=int, default=0)
    parser.add_argument(
        "--bed",
        default="250x210x210",
        help="printer bed told to the model, or 'none' to say nothing about it",
    )
    parser.add_argument("--max-attempts", type=int, default=4)
    parser.add_argument("--max-kernel-repairs", type=int, default=1)
    parser.add_argument("--max-gate-repairs", type=int, default=1)
    parser.add_argument(
        "--no-slice",
        action="store_true",
        help="skip the PrusaSlicer check; print_ready is then recorded as unmeasured",
    )
    parser.add_argument("--max-visual-repairs", type=int, default=1)
    parser.add_argument("--timeout-s", type=int, default=1200)
    parser.add_argument(
        "--no-montage",
        action="store_true",
        help=(
            "skip the per-attempt render montage; PIL rendering holds the GIL and serialises a "
            "wide pool onto one core, which shows up as the deployment idling between bursts"
        ),
    )
    parser.add_argument(
        "--jitter-s",
        type=float,
        default=0.0,
        help=(
            "spread case starts over up to this many seconds; a synchronised pool alternates "
            "between a generation burst and an idle build phase"
        ),
    )
    parser.add_argument(
        "--abort-after-dead",
        type=int,
        default=3,
        help=(
            "stop the run after this many consecutive cases got no reply at all; a paused or "
            "mistyped endpoint otherwise fails through the whole queue in minutes"
        ),
    )
    parser.add_argument(
        "--max-truncations",
        type=int,
        default=2,
        help="how many times a reply cut off at max_tokens is nudged rather than ending the case",
    )
    parser.add_argument(
        "--rpm",
        type=float,
        default=0,
        help="requests per minute across the whole process; free tiers limit this, not tokens",
    )
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--no-repair", action="store_true")
    parser.add_argument(
        "--stateless",
        dest="carry_context",
        action="store_false",
        help="rebuild a self-contained prompt per repair instead of carrying one conversation",
    )
    parser.add_argument(
        "--agent",
        action="store_true",
        help="offer build/edit tools and let the model drive the loop (A5)",
    )
    parser.add_argument(
        "--max-tool-calls", type=int, default=4, help="build/edit calls per case in --agent mode"
    )
    parser.add_argument(
        "--max-context-tokens",
        type=int,
        default=64000,
        help="stop repairing before a carried conversation overruns this; 0 disables the guard",
    )
    parser.add_argument("--api-key", default=None)
    args = parser.parse_args(argv)

    global _THINKING_BUDGET_WORDS
    _THINKING_BUDGET_WORDS = args.thinking_budget_words
    if args.bed and args.bed.lower() != "none":
        _BED_MM = tuple(int(part) for part in args.bed.lower().split("x"))
    if args.no_repair:
        args.max_attempts = 1

    api_key = args.api_key
    if api_key is None:
        import os

        api_key = os.environ.get("PARTCRAFT_MODEL_API_KEY")

    teacher = Teacher(
        args.base_url,
        args.model,
        rpm=args.rpm,
        max_tokens=args.max_tokens,
        temperature=args.temperature,
        top_p=args.top_p,
        reasoning_effort=args.effort,
        timeout_s=args.timeout_s,
        api_key=api_key,
    )
    cases = load_prompts(args.prompts)
    if not cases:
        print("no prompts loaded", file=sys.stderr)
        return 2
    args.out.mkdir(parents=True, exist_ok=True)

    print(
        f"{len(cases)} cases, model={args.model}, max_tokens={args.max_tokens}, "
        f"effort={args.effort}/repair={args.effort_repair}, "
        f"budget_words={args.thinking_budget_words}, bed={args.bed}, "
        f"max_attempts={args.max_attempts}, prompt_sha256={CAD_SYSTEM_PROMPT_SHA256[:12]}",
        file=sys.stderr,
    )
    started = time.monotonic()
    dead_streak = {"count": 0, "stop": False}

    def guarded(case: Case) -> Case:
        if dead_streak["stop"]:
            return case
        if args.jitter_s:
            # Without this the pool runs in lockstep: every worker sends its request at the same
            # moment, the deployment answers in one burst, and then every worker is building at the
            # same time with the deployment idle. The average is the same work at a lower, steadier
            # rate instead of a sawtooth between the burst limit and nothing.
            time.sleep(random.uniform(0.0, args.jitter_s))
        try:
            result = one_case(teacher, case, args.out, args)
        except Exception as error:  # noqa: BLE001 - one bad case must not lose the other 2591
            case.attempts.append(
                Attempt(
                    index=len(case.attempts) + 1,
                    prompt_kind="harness",
                    latency_s=0.0,
                    contract_error=f"case failed: {type(error).__name__}: {error}",
                )
            )
            return case
        if getattr(result, "row_shape", "") == "dead_endpoint":
            dead_streak["count"] += 1
            if dead_streak["count"] >= args.abort_after_dead:
                dead_streak["stop"] = True
                raise AbortRun(
                    f"{dead_streak['count']} cases in a row got no reply from {args.base_url}.\n"
                    "Stopping rather than recording the rest of the queue as finished; the cases "
                    "that produced nothing are left unmarked and will be picked up next run."
                )
        else:
            dead_streak["count"] = 0
        return result

    manifest_path = args.out / "manifest.jsonl"
    finished: list[Case] = []
    # Written as each case lands, not at the end: a crash at case 2591 must not cost 2590 paid rows.
    try:
        with manifest_path.open("w") as handle:
            with ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as pool:
                for case in pool.map(guarded, cases):
                    if getattr(case, "row_shape", "") == "dead_endpoint":
                        continue
                    finished.append(case)
                    handle.write(json.dumps(summarise(case, args.model)) + "\n")
                    handle.flush()
                    (args.out / case.case_id / "case.json").write_text(
                        json.dumps(
                            {"case": asdict(case), "teacher_model": args.model},
                            indent=2,
                            default=str,
                        )
                        + "\n"
                    )
    except AbortRun as error:
        print(f"\n{error}", file=sys.stderr)
        return 2

    print(
        f"\n{'case':<24} {'tries':<6} {'best':<6} {'exec':<5} {'gate':<5} {'judge':<6} note"
    )
    for case in finished:
        row = summarise(case, args.model)
        best = row["best"]
        advisory = row["judge_advisory"]
        score = advisory.get("overall_score")
        bbox = best["bbox_mm"]
        note = (
            f"{bbox['x']:.0f}x{bbox['y']:.0f}x{bbox['z']:.0f} mm"
            if bbox
            else (best["execution_error"] or {}).get("message")
            or (row["first"]["contract_error"] or "")[:70]
            or "no verdict"
        )
        failed = [
            name for name, value in ((row.get("gate") or {}).get("checks") or {}).items()
            if value is False
        ]
        if failed:
            note += "  gate: " + ", ".join(failed)
        if row["regressed"]:
            note += "  [kept earlier attempt]"
        kinds = ",".join(row["attempts"])
        print(
            f"{case.case_id:<24} {kinds:<6} {str(row['best_index']):<6} "
            f"{'y' if best['executable'] else 'n':<5} "
            f"{'y' if row['passes_gate'] else 'n':<5} "
            f"{str(score if score is not None else '-'):<6} {note}"
        )

    accepted = sum(1 for case in finished if case.passes_gate)
    elapsed = time.monotonic() - started
    print(
        f"\n{accepted}/{len(finished)} cleared the deterministic gate after repair in "
        f"{elapsed / 60:.1f} min -> {args.out}"
    )
    print(f"manifest: {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
