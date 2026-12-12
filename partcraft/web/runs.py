"""Background orchestration around the existing PartCraft pipeline."""

from __future__ import annotations

import inspect
import json
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from partcraft.agent_arms import verdict_for
from partcraft.agent_loop import (
    TOOL_SPECS,
    ProgramState,
    ToolRefused,
    assistant_turn,
    finished,
    nudge_turn,
    resolve,
    tool_calls,
    tool_turn,
)
from partcraft.executor import ExecutionResult, execute
from partcraft.pipeline import slice_existing_run, validate_slice_inputs
from partcraft.prompts import CAD_SYSTEM_PROMPT, CAD_SYSTEM_PROMPT_SHA256
from partcraft.receipt import load_receipt, save_receipt
from partcraft.web.artifacts import (
    ALLOWED_ARTIFACTS,
    artifact_path,
    artifact_url,
    valid_run_id,
)
from partcraft.web.events import EventBroker
from partcraft.web.model import ModelError

ACTIVE_STATUSES = frozenset({"queued", "generating", "executing", "retrying", "slicing"})

CHAT_REPLY_SYSTEM = (
    "You are PartCraft, a friendly assistant in a local CAD tool. "
    "Reply briefly and conversationally. Do not write CadQuery code, and do not claim a "
    "part exists. If the user wants a part built, invite them to describe it."
)


class ModelClient(Protocol):
    """The CAD endpoint seam: a tool-capable chat client, as ``agent_arms`` consumes.

    ``agent_stream`` is the real client's trained-format entry point; ``chat_stream``/``chat``
    are accepted for scripted clients. A fenced-block-only client is no longer a CAD client:
    that contract is the v1 harness the v2 model was not trained on.
    """

    def health(self) -> bool: ...


# Caller-selected reasoning levels (composer selector) -> generation token cap. The level
# itself is passed to the server as ``reasoning_effort``; the cap is what makes low/medium
# measurably quicker on servers whose template ignores the effort value (this model's does).
REASONING_MAX_TOKENS = {"off": 16384, "low": 4096, "medium": 8192, "high": 16384}


class _StopRequested(Exception):
    """Raised inside stream collection when the user stops the run mid-generation."""


class RunManager:
    def __init__(
        self,
        *,
        results_dir: Path,
        model_client: ModelClient,
        events: EventBroker,
        max_attempts: int | None = None,
        max_workers: int = 1,
    ) -> None:
        self.results_dir = Path(results_dir)
        self.model_client = model_client
        self._events = events
        # None = no tool-call budget (the model decides when it is done; the stop button
        # is the bound). PARTCRAFT_MAX_ATTEMPTS > 0 reinstates a finite budget.
        self.max_attempts = max_attempts
        self._executor = ThreadPoolExecutor(
            max_workers=max_workers, thread_name_prefix="partcraft-run"
        )
        self._status: dict[str, str] = {}
        self._run_metadata: dict[str, dict] = {}
        self._stop_events: dict[str, threading.Event] = {}
        self._retired_clients: list[ModelClient] = []
        self._lock = threading.Lock()
        self._context_tokens: int | None = None

    def _set_status(self, run_id: str, status: str) -> None:
        with self._lock:
            self._status[run_id] = status

    def _get_status(self, run_id: str) -> str | None:
        with self._lock:
            return self._status.get(run_id)

    def has_active_runs(self) -> bool:
        with self._lock:
            return any(status in ACTIVE_STATUSES for status in self._status.values())

    def set_model_client(self, client: ModelClient) -> None:
        with self._lock:
            if client is not self.model_client:
                self._retired_clients.append(self.model_client)
            self.model_client = client
            self._context_tokens = None

    def _load_valid_receipt(self, run_id: str) -> dict:
        if not valid_run_id(run_id):
            raise ValueError("invalid run id")
        receipt = load_receipt(self.results_dir, run_id)
        if not isinstance(receipt, dict) or receipt.get("run_id") != run_id:
            raise ValueError("receipt must be an object with a matching run id")
        execution = receipt.get("execution")
        if not isinstance(execution, dict) or not isinstance(execution.get("ok"), bool):
            raise ValueError("receipt execution must contain a boolean ok field")
        attempts = receipt.get("attempts", [])
        if not isinstance(attempts, list) or any(
            not isinstance(attempt, dict) for attempt in attempts
        ):
            raise ValueError("receipt attempts must be a list of objects")
        verdict = receipt.get("print_verdict")
        if verdict is not None and not isinstance(verdict, dict):
            raise ValueError("receipt print verdict must be an object or null")
        if verdict is not None:
            slicer = verdict.get("slicer")
            if slicer is not None and not isinstance(slicer, dict):
                raise ValueError("receipt print verdict slicer must be an object or null")
        return receipt

    @staticmethod
    def _receipt_status(execution: dict) -> str:
        return "completed" if execution["ok"] else "failed"

    def _prompt(self, messages: list[dict[str, str]]) -> str:
        return "\n".join(f"{message['role']}: {message['content']}" for message in messages)

    def _title(self, messages: list[dict[str, str]]) -> str:
        first = next(
            (item["content"] for item in messages if item["role"] == "user"),
            "Untitled part",
        )
        return first.strip()[:60]

    def _metadata_title(self, run_id: str, messages: list[dict[str, str]]) -> str:
        with self._lock:
            return self._run_metadata.get(run_id, {}).get("title") or self._title(messages)

    def _name_session(self, run_id: str, messages: list[dict[str, str]]) -> None:
        name = getattr(self.model_client, "name_session", None)
        if name is None:
            return
        try:
            title = name(messages)
        except Exception:
            return
        if not isinstance(title, str):
            return
        title = " ".join(title.strip().split())
        if not title or len(title) > 60:
            return
        with self._lock:
            metadata = self._run_metadata.get(run_id)
            if metadata is not None:
                metadata["title"] = title
        receipt_path = self.results_dir / "runs" / run_id / "receipt.json"
        deadline = time.monotonic() + 5
        while True:
            try:
                receipt = load_receipt(self.results_dir, run_id)
                break
            except KeyError:
                if time.monotonic() >= deadline:
                    return
                time.sleep(0.05)
            except (OSError, ValueError):
                return
        metadata = receipt.get("metadata")
        if not isinstance(metadata, dict):
            metadata = {}
            receipt["metadata"] = metadata
        metadata["title"] = title
        temporary = receipt_path.with_name(f".receipt.{uuid.uuid4().hex}.tmp")
        try:
            temporary.write_text(
                json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False) + "\n",
                encoding="utf-8",
            )
            temporary.replace(receipt_path)
        finally:
            temporary.unlink(missing_ok=True)

    def _register(self, messages: list[dict[str, str]], parent_run_id: str | None) -> str:
        run_id = uuid.uuid4().hex
        metadata = {
            "title": self._title(messages),
            "prompt": self._prompt(messages),
            "parent_run_id": parent_run_id,
            "created_at": datetime.now(UTC).isoformat(),
            "messages": messages,
        }
        with self._lock:
            self._status[run_id] = "queued"
            self._run_metadata[run_id] = metadata
            self._stop_events[run_id] = threading.Event()
        self._events.publish(run_id, "queued", "Run queued", attempt=None)
        if getattr(self.model_client, "name_session", None) is not None:
            threading.Thread(
                target=self._name_session,
                args=(run_id, messages),
                name=f"partcraft-name-{run_id[:8]}",
                daemon=True,
            ).start()
        return run_id

    def create(
        self,
        *,
        messages: list[dict[str, str]],
        parent_run_id: str | None,
        slice_part: bool,
        reasoning_effort: str | None = None,
    ) -> str:
        run_id = self._register(messages, parent_run_id)
        self._executor.submit(
            self._run,
            run_id=run_id,
            messages=messages,
            parent_run_id=parent_run_id,
            slice_part=slice_part,
            reasoning_effort=reasoning_effort,
        )
        return run_id

    def start(self, messages: list[dict[str, str]], parent_run_id: str | None) -> str:
        """Register a run and return its id, without starting it."""
        return self._register(messages, parent_run_id)

    def run_now(
        self,
        *,
        run_id: str,
        messages: list[dict[str, str]],
        parent_run_id: str | None,
        previous_program: str | None = None,
        slice_part: bool = False,
        reasoning_effort: str | None = None,
    ) -> dict:
        """Run a registered run to completion in the calling thread."""
        return self._run_sync(
            run_id=run_id,
            messages=messages,
            parent_run_id=parent_run_id,
            slice_part=slice_part,
            previous_program=previous_program,
            reasoning_effort=reasoning_effort,
        )

    def build_now(
        self,
        *,
        messages: list[dict[str, str]],
        parent_run_id: str | None,
        previous_program: str | None = None,
        slice_part: bool = False,
        reasoning_effort: str | None = None,
    ) -> dict:
        """Register and run one build to completion, for the chat tool loop."""
        run_id = self.start(messages, parent_run_id)
        return self.run_now(
            run_id=run_id,
            messages=messages,
            parent_run_id=parent_run_id,
            previous_program=previous_program,
            slice_part=slice_part,
            reasoning_effort=reasoning_effort,
        )

    def request_stop(self, run_id: str) -> bool:
        """Ask an active run to stop at its next cooperative check. False if not active."""
        with self._lock:
            event = self._stop_events.get(run_id)
            active = self._status.get(run_id) in ACTIVE_STATUSES
        if event is None or not active:
            return False
        event.set()
        return True

    def current_program(self, run_id: str | None) -> str | None:
        """Return the last program a run generated, for chat-driven edits."""
        if not run_id:
            return None
        try:
            receipt = self._load_valid_receipt(run_id)
        except (KeyError, ValueError, OSError):
            return None
        # The scored program may not be the last attempt (a passing build followed by
        # worse ones): follow-ups must seed from the program the receipt actually kept.
        metadata = receipt.get("metadata")
        final = metadata.get("final_program") if isinstance(metadata, dict) else None
        if isinstance(final, str) and final.strip():
            return final
        transcripts = receipt.get("attempt_transcripts")
        if not isinstance(transcripts, list) or not transcripts:
            return None
        last = transcripts[-1]
        program = last.get("program") if isinstance(last, dict) else None
        return program if isinstance(program, str) and program.strip() else None

    def _run(
        self,
        *,
        run_id: str,
        messages: list[dict[str, str]],
        parent_run_id: str | None,
        slice_part: bool,
        reasoning_effort: str | None = None,
    ) -> None:
        self._run_sync(
            run_id=run_id,
            messages=messages,
            parent_run_id=parent_run_id,
            slice_part=slice_part,
            reasoning_effort=reasoning_effort,
        )

    # -- CAD agent loop -----------------------------------------------------
    #
    # The model-facing conversation is the one it was trained on (spec A5/I4): one carried
    # conversation under CAD_SYSTEM_PROMPT where the model calls build(program)/edit(old,new),
    # the harness holds the program (ProgramState), executes it in the kernel subprocess, and
    # answers with the same verdict text the corpus carried (agent_arms.verdict_for ->
    # agent_loop.census_text/failure_text). The model decides when it is finished by answering
    # without a tool call; acceptance stays with the kernel/DfAM result, and the scored program
    # is the best passing build, not the last one written.

    def _run_sync(
        self,
        *,
        run_id: str,
        messages: list[dict[str, str]],
        parent_run_id: str | None,
        slice_part: bool,
        previous_program: str | None = None,
        reasoning_effort: str | None = None,
    ) -> dict:
        """Drive one CAD-agent conversation to completion and persist its receipt.

        Returns the outcome so the (optional, separately hosted) chat layer can hand the model
        its result. ``previous_program`` seeds the harness-held program for a follow-up edit:
        the model sees that program in its first user turn and can ``edit`` an exact passage,
        exactly as a mid-conversation edit looks in training.
        """
        level = reasoning_effort if reasoning_effort in REASONING_MAX_TOKENS else None
        stop_event = self._stop_events.get(run_id) or threading.Event()
        prompt = self._prompt(messages)
        artifact_dir = self.results_dir / "runs" / run_id
        artifact_dir.mkdir(parents=True, exist_ok=True)
        execute_kwargs = {
            "export_stl": True,
            "stl_path": artifact_dir / "part.stl",
            "step_path": artifact_dir / "part.step",
            "render_path": artifact_dir / "part.png",
        }

        brief = "\n".join(
            str(message.get("content") or "")
            for message in messages
            if message.get("role") != "system" and str(message.get("content") or "").strip()
        ) or prompt
        if previous_program:
            brief = (
                f"{brief}\n\nThe current program is:\n"
                f"```python\n{previous_program.strip()}\n```"
            )
        conversation: list[dict] = [
            {"role": "system", "content": CAD_SYSTEM_PROMPT},
            {"role": "user", "content": brief},
        ]
        state = ProgramState(program=previous_program)
        max_calls = self.max_attempts if self.max_attempts else float("inf")
        # Refused calls never spend a build slot, so they need their own bound or a model
        # that only fumbles arguments loops forever now that the call budget is optional.
        refusal_cap = self.max_attempts if self.max_attempts else 10

        attempts: list[ExecutionResult] = []
        transcripts: list[dict] = []
        passing_program: str | None = None
        passing_result: ExecutionResult | None = None
        passing_call: int | None = None
        best_executable_program: str | None = None
        best_executable_result: ExecutionResult | None = None
        last_result: ExecutionResult | None = None
        calls = 0
        refusals = 0
        nudges = 0
        summary = ""
        generation_error: dict | None = None
        last_usage: dict | None = None
        completion_total = 0

        while calls < max_calls:
            turn = calls + refusals + 1
            first_turn = not attempts and calls == 0 and refusals == 0
            stage = "generating" if first_turn else "retrying"
            self._set_status(run_id, stage)
            if first_turn:
                self._events.publish(
                    run_id, stage, "Generating CadQuery", attempt=turn, terminal=False
                )
            turn_usage: dict | None = None
            if stop_event.is_set():
                generation_error = {
                    "code": "stopped",
                    "message": "Stopped by user",
                    "stage": "generate",
                }
                self._events.publish(
                    run_id, "failed", "Stopped by user", attempt=turn, terminal=False
                )
                break
            try:
                message = self._cad_reply(run_id, conversation, turn, level, stop_event)
            except _StopRequested:
                generation_error = {
                    "code": "stopped",
                    "message": "Stopped by user",
                    "stage": "generate",
                }
                self._events.publish(
                    run_id, "failed", "Stopped by user", attempt=turn, terminal=False
                )
                break
            except ModelError as exc:
                generation_error = {"code": exc.code, "message": str(exc), "stage": "generate"}
                break
            except Exception as exc:  # a transport-shaped client failure is a failed run, not a 500
                generation_error = {
                    "code": "model_unavailable",
                    "message": str(exc),
                    "stage": "generate",
                }
                break
            turn_usage = self._normalize_usage(message.get("usage"), self._context_limit())
            if turn_usage is not None:
                last_usage = turn_usage
                completion_total += turn_usage.get("completion_tokens") or 0
                self._events.publish(
                    run_id,
                    "usage",
                    json.dumps(turn_usage, sort_keys=True),
                    attempt=turn,
                    terminal=False,
                )
            conversation.append(assistant_turn(message))
            # Truncation, teacher-style (scripts/pretrial_teacher.py): the provider says the
            # reply hit the cap, or it did not and the reply is empty -- both are the same
            # failure and both deserve the nudge rather than the end of the run. A cut-off
            # call can carry half a program; drop it and keep the turn as prose so the nudge
            # has somewhere to go. Bounded: after 2 nudges, fall through to the endings below.
            truncated = message.get("finish_reason") == "length" or (
                not tool_calls(message) and not str(message.get("content") or "").strip()
            )
            if truncated and tool_calls(message) and not self._calls_parse(message):
                message = dict(message)
                message["tool_calls"] = []
                conversation[-1] = assistant_turn(message)
            if truncated and nudges < 2:
                nudges += 1
                conversation.append(
                    nudge_turn(
                        "You ran out of output space before calling a tool. Do not restart: "
                        "call build now with the program you have already designed."
                    )
                )
                self._events.publish(
                    run_id,
                    "retrying",
                    "Output budget spent thinking — nudging to build",
                    attempt=turn,
                    terminal=False,
                )
                continue
            if finished(message):
                summary = str(message.get("content") or "").strip()
                break
            if not tool_calls(message):
                # Reasoning-only or empty reply with nudges spent: not a decision to stop,
                # but there is nothing left to try. End the run; with no build it receipts
                # as no_build below.
                break
            if stop_event.is_set():
                generation_error = {
                    "code": "stopped",
                    "message": "Stopped by user",
                    "stage": "generate",
                }
                self._events.publish(
                    run_id, "failed", "Stopped by user", attempt=turn, terminal=False
                )
                break
            if not first_turn:
                # Publish the repair stage only now that this turn actually calls a tool; a
                # closing summary turn is not a repair and must not read as one in the log.
                self._events.publish(
                    run_id,
                    "retrying",
                    "Repairing with the kernel verdict",
                    attempt=turn,
                    terminal=False,
                )

            for call in tool_calls(message):
                if calls >= max_calls:
                    conversation.append(
                        tool_turn(
                            str(call.get("id") or ""),
                            "not run: this run's tool-call budget is spent; "
                            "answer with what you have",
                        )
                    )
                    continue
                name = (call.get("function") or {}).get("name") or ""
                arguments = (call.get("function") or {}).get("arguments")
                call_id = str(call.get("id") or f"call-{calls}")
                try:
                    program, note = resolve(state, name, arguments)
                except ToolRefused as refusal:
                    refusals += 1
                    conversation.append(tool_turn(call_id, f"refused: {refusal}"))
                    if refusals > refusal_cap:
                        break
                    continue
                calls += 1
                self._events.publish(
                    run_id,
                    "tool",
                    json.dumps(
                        {"call": calls, "name": name, "note": note, "state": "running"},
                        sort_keys=True,
                    ),
                    attempt=calls,
                    terminal=False,
                )
                self._set_status(run_id, "executing")
                self._events.publish(
                    run_id, "executing", "Executing and measuring", attempt=calls, terminal=False
                )
                result = execute(program, **execute_kwargs)
                attempts.append(result)
                last_result = result
                observation = verdict_for(program, note, result=result)
                self._events.publish(
                    run_id,
                    "tool_result",
                    json.dumps(
                        {
                            "call": calls,
                            "name": name,
                            "note": note,
                            "ok": result.ok,
                            "passed": self._passed(result),
                            "code": (result.error or {}).get("code"),
                        },
                        sort_keys=True,
                    ),
                    attempt=calls,
                    terminal=False,
                )
                transcript: dict = {"program": program, "feedback": observation}
                if turn_usage is not None:
                    transcript["usage"] = turn_usage
                transcripts.append(transcript)
                conversation.append(tool_turn(call_id, observation))
                if result.ok:
                    best_executable_program, best_executable_result = program, result
                if self._passed(result):
                    passing_program, passing_result = program, result
                    passing_call = calls
            if refusals > refusal_cap:
                break

        usage_summary: dict | None = None
        if last_usage is not None or completion_total:
            usage_summary = dict(last_usage or {})
            usage_summary["completion_tokens"] = completion_total
            if "total_tokens" not in usage_summary:
                prompt_tokens = usage_summary.get("prompt_tokens")
                if prompt_tokens is not None:
                    usage_summary["total_tokens"] = prompt_tokens + completion_total
        outcome: dict = {
            "run_id": run_id,
            "ok": False,
            "execution": None,
            "program": previous_program,
            "receipt": None,
            "attempts": calls,
            "error": generation_error,
            "summary": summary,
            "usage": usage_summary,
        }
        # Preference order when the loop ends without a passing build: a passing build,
        # else the best *executable* build (a valid solid the user can inspect and ask to
        # revise, even if print checks failed and a later attempt made things worse), else
        # the last (failed) attempt.
        chosen_program = (
            passing_program or best_executable_program or state.program or previous_program
        )
        chosen = passing_result or best_executable_result or last_result
        if not summary:
            # The loop can end by exhausting its tool-call budget with no closing model turn.
            # Say so in plain language with the last kernel complaint, instead of surfacing
            # a raw traceback as the final answer.
            # Silent ending (truncation nudges spent, or a bare finish with nothing said):
            # let the model close naturally, tool-free, with the facts. The terse lines in
            # _fallback_summary remain only for when even that produces nothing.
            facts = self._closing_facts(
                passing_call=passing_call,
                passing_result=passing_result,
                best_executable_result=best_executable_result,
                chosen=chosen,
                generation_error=generation_error,
                calls=calls,
                max_calls=max_calls,
            )
            summary = self._closing_summary(
                run_id, conversation, facts, turn, level, stop_event
            )
            if not summary:
                summary = self._fallback_summary(
                    passing_call=passing_call,
                    passing_result=passing_result,
                    best_executable_result=best_executable_result,
                    chosen=chosen,
                    generation_error=generation_error,
                )
            outcome["summary"] = summary
        if chosen is None:
            error = generation_error or {
                "code": "no_build",
                "message": "the model finished without building a part",
                "stage": "generate",
            }
            failure = ExecutionResult(
                ok=False,
                elapsed_s=0.0,
                measurement=None,
                dfam=None,
                error=error,
                stderr="",
                stl_path=None,
                render_path=None,
                step_path=None,
            )
            saved = save_receipt(
                self.results_dir,
                prompt=prompt,
                execution=failure,
                metadata=self._receipt_metadata(
                    run_id, messages, parent_run_id, usage_summary, chosen_program,
                    summary=outcome["summary"], reasoning_effort=level,
                ),
                run_id=run_id,
                attempts=attempts,
                attempt_transcripts=transcripts,
                retry=self._retry_info(calls),
            )
            self._set_status(run_id, "failed")
            self._events.publish(
                run_id, "failed", error.get("message", "Run failed"), attempt=calls or None
            )
            outcome.update({"execution": failure, "receipt": saved["receipt"], "error": error})
            return outcome

        if chosen_program and chosen is not last_result:
            # Artifacts on disk are from the last execution; re-run the chosen program so the
            # receipt, STL and STEP all describe the program being scored.
            chosen = execute(chosen_program, **execute_kwargs)

        saved = save_receipt(
            self.results_dir,
            prompt=prompt,
            execution=chosen,
            metadata=self._receipt_metadata(
                    run_id, messages, parent_run_id, usage_summary, chosen_program,
                    summary=outcome["summary"], reasoning_effort=level,
                ),
            run_id=run_id,
            attempts=attempts,
            attempt_transcripts=transcripts,
            retry=self._retry_info(calls),
        )
        outcome.update(
            {
                "ok": chosen.ok,
                "execution": chosen,
                "program": chosen_program,
                "receipt": saved["receipt"],
                "error": chosen.error,
            }
        )
        if chosen.ok:
            if slice_part and not stop_event.is_set():
                self._events.publish(
                    run_id, "completed", "Run completed", attempt=calls, terminal=False
                )
                self._set_status(run_id, "slicing")
                self._events.publish(
                    run_id, "slicing", "Slicing with PrusaSlicer", attempt=calls, terminal=False
                )
                self._slice(run_id)
            else:
                self._set_status(run_id, "completed")
                self._events.publish(
                    run_id, "completed", "Run completed", attempt=calls, terminal=True
                )
        else:
            self._set_status(run_id, "failed")
            message_text = (chosen.error or {}).get("message", "Run failed")
            self._events.publish(run_id, "failed", message_text, attempt=calls or None)
            outcome["summary"] = summary
        return outcome

    def _receipt_metadata(
        self,
        run_id: str,
        messages: list[dict[str, str]],
        parent_run_id: str | None,
        usage: dict | None = None,
        final_program: str | None = None,
        summary: str | None = None,
        reasoning_effort: str | None = None,
    ) -> dict:
        metadata = {
            "source": "web",
            "title": self._metadata_title(run_id, messages),
            "messages": messages,
            "parent_run_id": parent_run_id,
            "harness": "agent_loop",
            "system_prompt_sha256": CAD_SYSTEM_PROMPT_SHA256,
        }
        if usage is not None:
            metadata["usage"] = usage
        if final_program:
            metadata["final_program"] = final_program
        if summary:
            # The model's closing words (or the plain-language budget ending). Without
            # this the stored transcript has only the user prompt to rebuild from.
            metadata["summary"] = summary
        if reasoning_effort:
            metadata["reasoning_effort"] = reasoning_effort
        return metadata

    def _retry_info(self, calls: int) -> dict:
        return {"mode": "agent_loop", "max_attempts": self.max_attempts, "tool_calls": calls}

    @staticmethod
    def _level_kwargs(callable_: object, level: str | None) -> dict:
        """Level kwargs a client callable actually accepts (scripted fakes may not)."""
        if level is None:
            return {}
        try:
            params = inspect.signature(callable_).parameters  # type: ignore[arg-type]
        except (TypeError, ValueError):
            return {}
        accepts_all = any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())
        kwargs: dict = {}
        if accepts_all or "reasoning_effort" in params:
            kwargs["reasoning_effort"] = level
        if accepts_all or "max_tokens" in params:
            kwargs["max_tokens"] = REASONING_MAX_TOKENS[level]
        return kwargs

    def _cad_reply(
        self,
        run_id: str,
        conversation: list[dict],
        attempt: int,
        reasoning_effort: str | None = None,
        stop_event: threading.Event | None = None,
    ) -> dict:
        """One model turn in the trained shape, as an OpenAI assistant message dict.

        Prefers the real client's ``agent_stream`` (trained tools + thinking + I5 sampling),
        then a generic ``chat_stream``/``chat`` scripted client. Content and reasoning deltas
        are forwarded to the run's event stream as they arrive.
        """
        with self._lock:
            client = self.model_client

        agent_stream = getattr(client, "agent_stream", None)
        chat_stream = getattr(client, "chat_stream", None)
        if agent_stream is not None or chat_stream is not None:
            stream = agent_stream if agent_stream is not None else None
            if stream is not None:
                events = stream(conversation, **self._level_kwargs(stream, reasoning_effort))
            else:
                events = chat_stream(
                    conversation,
                    tools=TOOL_SPECS,
                    **self._level_kwargs(chat_stream, reasoning_effort),
                )
            return self._collect_stream(run_id, events, attempt, stop_event)

        chat = getattr(client, "chat", None)
        if chat is not None:
            reply = chat(conversation, tools=TOOL_SPECS)
            return self._message_from_reply(reply)

        raise ModelError(
            "model_no_tools",
            "this model endpoint cannot drive the CAD tool loop (no build/edit tool calling)",
        )

    def _collect_stream(
        self, run_id: str, events, attempt: int, stop_event: threading.Event | None = None
    ) -> dict:
        parts: list[str] = []
        reasoning_parts: list[str] = []
        buffer: list[str] = []
        buffer_reasoning: list[str] = []
        streamed_anything = False
        final: dict = {"content": "", "tool_calls": []}
        for event in events:
            if stop_event is not None and stop_event.is_set():
                close = getattr(events, "close", None)
                if callable(close):
                    close()
                raise _StopRequested()
            if not isinstance(event, dict):
                continue
            kind = event.get("type")
            if kind == "final":
                final = event
                continue
            text = event.get("content")
            if not isinstance(text, str) or not text:
                continue
            streamed_anything = True
            if kind == "reasoning":
                reasoning_parts.append(text)
                buffer_reasoning.append(text)
                if sum(len(p) for p in buffer_reasoning) >= 48:
                    self._events.publish(
                        run_id,
                        "reasoning",
                        "".join(buffer_reasoning),
                        attempt=attempt,
                        terminal=False,
                    )
                    buffer_reasoning = []
            else:
                parts.append(text)
                buffer.append(text)
                if sum(len(p) for p in buffer) >= 48:
                    self._events.publish(
                        run_id, "delta", "".join(buffer), attempt=attempt, terminal=False
                    )
                    buffer = []
        if buffer:
            self._events.publish(run_id, "delta", "".join(buffer), attempt=attempt, terminal=False)
        if buffer_reasoning:
            self._events.publish(
                run_id, "reasoning", "".join(buffer_reasoning), attempt=attempt, terminal=False
            )

        content = final.get("content") or "".join(parts)
        reasoning = final.get("reasoning_content") or "".join(reasoning_parts)
        calls = [
            {
                "id": str(call.get("id") or ""),
                "type": "function",
                "function": {
                    "name": call.get("name") or (call.get("function") or {}).get("name") or "",
                    "arguments": call.get("arguments")
                    if isinstance(call.get("arguments"), str)
                    else json.dumps((call.get("function") or {}).get("arguments") or {}),
                },
            }
            for call in (final.get("tool_calls") or [])
            if isinstance(call, dict)
        ]
        message: dict = {"content": content, "tool_calls": calls}
        if reasoning:
            message["reasoning_content"] = reasoning
        if isinstance(final.get("finish_reason"), str):
            message["finish_reason"] = final["finish_reason"]
        if isinstance(final.get("usage"), dict):
            message["usage"] = final["usage"]
        # Surface the program to the UI stream when the model itself streamed no visible text
        # this turn (a pure tool call), preserving the old code-streaming behaviour there.
        if calls and not streamed_anything:
            program = self._program_from_calls(calls)
            if program:
                self._events.publish(
                    run_id, "delta", f"```python\n{program}\n```", attempt=attempt, terminal=False
                )
        return message

    @staticmethod
    def _bbox_text(result: ExecutionResult | None) -> str:
        box = ((result.measurement or {}).get("bbox_mm") if result else None) or {}
        try:
            return f"{box['x']:g} x {box['y']:g} x {box['z']:g} mm"
        except (KeyError, TypeError, ValueError):
            return "unknown size"

    @classmethod
    def _closing_facts(
        cls,
        *,
        passing_call: int | None,
        passing_result: ExecutionResult | None,
        best_executable_result: ExecutionResult | None,
        chosen: ExecutionResult | None,
        generation_error: dict | None,
        calls: int,
        max_calls: float,
    ) -> str:
        """What actually happened, handed to the model for its closing summary."""
        parts: list[str] = []
        if calls >= max_calls:
            parts.append(
                f"The tool-call budget of {int(max_calls)} is spent after {calls} attempt(s)."
            )
        if passing_result is not None:
            parts.append(
                f"Build #{passing_call} passed all checks ({cls._bbox_text(passing_result)}) "
                "and is the version shown to the user."
            )
            later = calls - (passing_call or 0)
            if later > 0:
                parts.append(f"{later} later attempt(s) did not pass and were discarded.")
        elif best_executable_result is not None:
            parts.append(
                "No build passed all checks. The version shown produced a valid solid "
                "but failed some checks."
            )
        elif chosen is not None and not chosen.ok:
            error = chosen.error or {}
            parts.append(
                f"No build succeeded. Last error: {error.get('code', 'run_failed')}: "
                f"{error.get('message', '')}"
            )
        elif generation_error:
            parts.append(
                f"The run ended without a completed build: {generation_error.get('message')}"
            )
        else:
            parts.append("The run ended without a completed build.")
        return " ".join(parts)

    @classmethod
    def _fallback_summary(
        cls,
        *,
        passing_call: int | None,
        passing_result: ExecutionResult | None,
        best_executable_result: ExecutionResult | None,
        chosen: ExecutionResult | None,
        generation_error: dict | None,
    ) -> str:
        """Terse factual ending, only when the natural closing turn produced nothing."""
        if passing_result is not None:
            return (
                f"Built part.step ({cls._bbox_text(passing_result)}). "
                f"Build #{passing_call} passed all checks."
            )
        if best_executable_result is not None:
            return (
                "Built part.step, but it did not pass all the checks. "
                "Ask me to revise it and I'll continue from this version."
            )
        if chosen is None:
            detail = (
                generation_error.get("message")
                if generation_error
                else "the model finished without building a part"
            )
            return (
                f"I couldn't build that part. {detail} — try a simpler version of "
                "the request, or ask me to keep trying and I'll continue from the "
                "last attempt."
            )
        detail = (chosen.error or {}).get("message") or "the CAD kernel rejected the program"
        return (
            f"I couldn't build that part. Last error: {detail} — try simplifying "
            "the request, or ask me to keep trying and I'll continue from the last attempt."
        )

    def _closing_summary(
        self,
        run_id: str,
        conversation: list[dict],
        facts: str,
        attempt: int,
        level: str | None,
        stop_event: threading.Event,
    ) -> str:
        """One last tool-free turn so the model closes in its own words. Empty on any failure."""
        if stop_event.is_set():
            return ""
        with self._lock:
            client = self.model_client
        convo = [
            *conversation,
            nudge_turn(
                f"{facts} Reply with a short plain summary for the user covering what "
                "was built or what went wrong. Do not call any tools."
            ),
        ]
        chat_stream = getattr(client, "chat_stream", None)
        agent_stream = getattr(client, "agent_stream", None)
        stream = chat_stream or agent_stream
        if stream is None:
            return ""
        kwargs = self._level_kwargs(stream, level)
        if "max_tokens" in kwargs:
            kwargs["max_tokens"] = 2048
        try:
            events = stream(convo, **kwargs)
            message = self._collect_stream(run_id, events, attempt, stop_event)
        except Exception:  # noqa: BLE001 - the terse fallback below covers every failure
            return ""
        return str(message.get("content") or "").strip()

    @staticmethod
    def _calls_parse(message: dict) -> bool:
        """True when every tool call in the reply carries complete JSON arguments."""
        for call in tool_calls(message):
            arguments = (call.get("function") or {}).get("arguments")
            if isinstance(arguments, str) and arguments.strip():
                try:
                    json.loads(arguments)
                except json.JSONDecodeError:
                    return False
        return True

    @staticmethod
    def _passed(result: ExecutionResult) -> bool:
        """Whether a build cleared the checks, by the same judge the receipt is scored with."""
        return bool(result.ok and (result.dfam or {}).get("dfam_pass", True))

    @staticmethod
    def _message_from_reply(reply) -> dict:
        """Normalize an agent_arms-style reply (object or dict) to an assistant message."""
        if isinstance(reply, dict):
            content = reply.get("content") or ""
            reasoning = reply.get("reasoning_content") or reply.get("reasoning") or ""
            raw_calls = reply.get("tool_calls") or []
            usage = reply.get("usage")
        else:
            content = getattr(reply, "content", "") or ""
            reasoning = getattr(reply, "reasoning_content", "") or ""
            raw_calls = getattr(reply, "tool_calls", None) or []
            usage = getattr(reply, "usage", None)
        calls = []
        for call in raw_calls:
            if isinstance(call, dict):
                fn = call.get("function") or {}
                name = call.get("name") or fn.get("name") or ""
                args = call.get("arguments", fn.get("arguments"))
                call_id = str(call.get("id") or "")
            else:
                fn = getattr(call, "function", None) or {}
                if isinstance(fn, dict):
                    fn_name = fn.get("name") or ""
                else:
                    fn_name = getattr(fn, "name", "")
                name = getattr(call, "name", "") or fn_name
                args = getattr(call, "arguments", None)
                call_id = str(getattr(call, "id", "") or "")
            calls.append(
                {
                    "id": call_id,
                    "type": "function",
                    "function": {
                        "name": name,
                        "arguments": args if isinstance(args, str) else json.dumps(args or {}),
                    },
                }
            )
        message = {"content": content, "tool_calls": calls}
        if reasoning:
            message["reasoning_content"] = reasoning
        if isinstance(usage, dict):
            message["usage"] = usage
        return message

    @staticmethod
    def _program_from_calls(calls: list[dict]) -> str:
        for call in calls:
            fn = call.get("function") or {}
            if fn.get("name") != "build":
                continue
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except (TypeError, ValueError):
                continue
            program = args.get("program")
            if isinstance(program, str) and program.strip():
                return program.strip()
        return ""

    def get(self, run_id: str) -> dict | None:
        try:
            receipt = self._load_valid_receipt(run_id)
        except KeyError:
            status = self._get_status(run_id)
            if status is None:
                event_path = self.results_dir / "runs" / run_id / "events.jsonl"
                if event_path.exists():
                    return {
                        "run_id": run_id,
                        "status": "failed",
                        "receipt": None,
                        "error": "run interrupted before receipt was written",
                    }
                return None
            metadata = self._run_metadata.get(run_id) or {}
            return {
                "run_id": run_id,
                "status": status,
                "receipt": None,
                "messages": metadata.get("messages") or [],
            }
        except (ValueError, OSError):
            return {
                "run_id": run_id,
                "status": "failed",
                "receipt": None,
                "error": "corrupt receipt",
            }
        status = self._get_status(run_id)
        if status not in ACTIVE_STATUSES:
            status = self._receipt_status(receipt["execution"])
        return {"run_id": run_id, "status": status, "receipt": receipt}

    def _artifacts(self, run_id: str) -> dict[str, str]:
        return {
            name: artifact_url(run_id, name)
            for name in sorted(ALLOWED_ARTIFACTS)
            if artifact_path(self.results_dir, run_id, name) is not None
        }

    def list(self, limit: int = 20) -> list[dict]:
        summaries = []
        listed_run_ids = set()
        for path in (self.results_dir / "runs").glob("*/receipt.json"):
            run_id = path.parent.name
            try:
                receipt = self._load_valid_receipt(run_id)
            except (KeyError, ValueError, OSError):
                continue
            execution = receipt["execution"]
            metadata = receipt.get("metadata")
            if not isinstance(metadata, dict):
                metadata = {}
            messages = metadata.get("messages")
            if not isinstance(messages, list):
                messages = []
            verdict = receipt.get("print_verdict")
            if not isinstance(verdict, dict):
                verdict = {}
            measurement = execution.get("measurement")
            if not isinstance(measurement, dict):
                measurement = {}
            created_at = receipt.get("created_at")
            if not isinstance(created_at, str):
                created_at = None
            status = self._get_status(run_id)
            if status not in ACTIVE_STATUSES:
                status = self._receipt_status(execution)
            summaries.append(
                {
                    "run_id": run_id,
                    "title": metadata.get("title") or "Untitled part",
                    "prompt": receipt.get("prompt", ""),
                    "parent_run_id": metadata.get("parent_run_id"),
                    "status": status,
                    "execution_ok": execution["ok"],
                    "print_ready": verdict.get("print_ready"),
                    "bbox_mm": measurement.get("bbox_mm"),
                    "created_at": created_at,
                    "messages": messages,
                    "artifacts": self._artifacts(run_id),
                }
            )
            listed_run_ids.add(run_id)

        with self._lock:
            active_runs = [
                (run_id, metadata, status)
                for run_id, metadata in self._run_metadata.items()
                if (status := self._status.get(run_id)) in ACTIVE_STATUSES
            ]
        for run_id, metadata, status in active_runs:
            if run_id in listed_run_ids:
                continue
            summaries.append(
                {
                    "run_id": run_id,
                    "title": metadata["title"],
                    "prompt": metadata["prompt"],
                    "parent_run_id": metadata["parent_run_id"],
                    "status": status,
                    "execution_ok": None,
                    "print_ready": None,
                    "bbox_mm": None,
                    "created_at": metadata["created_at"],
                    "messages": metadata["messages"],
                    "artifacts": self._artifacts(run_id),
                }
            )
        summaries.sort(key=lambda item: item["created_at"] or "", reverse=True)
        return summaries[:limit]

    def slice(self, run_id: str) -> None:
        current = self.get(run_id)
        if current is None:
            raise KeyError(run_id)
        if current["status"] in ACTIVE_STATUSES:
            raise ValueError("run is already active")
        receipt = current.get("receipt")
        if not receipt:
            raise ValueError("run has no successful execution")
        validate_slice_inputs(receipt.get("execution", {}))
        with self._lock:
            if self._status.get(run_id) in ACTIVE_STATUSES:
                raise ValueError("run is already active")
            self._status[run_id] = "slicing"
        self._events.publish(run_id, "slicing", "Slicing with PrusaSlicer", attempt=None)
        self._executor.submit(self._slice, run_id=run_id)

    def _slice(self, run_id: str) -> None:
        try:
            slice_existing_run(self.results_dir, run_id)
            self._set_status(run_id, "completed")
            self._events.publish(
                run_id, "completed", "Slicing completed", attempt=None, terminal=True
            )
        except Exception as exc:
            self._set_status(run_id, "failed")
            self._events.publish(run_id, "failed", str(exc), attempt=None, terminal=True)

    def events(self, run_id: str, last_event_id: int = 0):
        return self._events.stream(run_id, last_event_id=last_event_id)

    def model_health(self) -> bool:
        with self._lock:
            model_client = self.model_client
        return model_client.health()

    def chat_reply(
        self, messages: list[dict[str, str]], reasoning_effort: str | None = None
    ) -> str:
        """Answer a conversational (non-build) turn with the model itself, tools off.

        Greetings and small talk must come from the model like everything else; the CAD
        agent loop is the wrong shape for them (it would try to build something), so they
        take a plain chat completion. Thinking settings are the server default here too.
        No run is created and nothing is executed.
        """
        with self._lock:
            client = self.model_client
        conversation: list[dict[str, str]] = [
            {"role": "system", "content": CHAT_REPLY_SYSTEM}
        ]
        for message in messages:
            content = str(message.get("content") or "")
            if message.get("role") in ("user", "assistant") and content.strip():
                conversation.append(
                    {"role": str(message.get("role") or "user"), "content": content}
                )
        chat_stream = getattr(client, "chat_stream", None)
        if chat_stream is not None:
            parts: list[str] = []
            final: dict = {}
            level = (
                reasoning_effort if reasoning_effort in REASONING_MAX_TOKENS else None
            )
            for event in chat_stream(conversation, **self._level_kwargs(chat_stream, level)):
                if not isinstance(event, dict):
                    continue
                if event.get("type") == "final":
                    final = event
                elif event.get("type") == "delta" and isinstance(event.get("content"), str):
                    parts.append(event["content"])
            text = str(final.get("content") or "".join(parts)).strip()
            if text:
                return text
            raise ModelError("model_empty_response", "model returned no assistant content")
        chat = getattr(client, "chat", None)
        if chat is not None:
            text = str(self._message_from_reply(chat(conversation)).get("content") or "").strip()
            if text:
                return text
            raise ModelError("model_empty_response", "model returned no assistant content")
        raise ModelError(
            "model_no_tools", "this model endpoint cannot answer chat messages"
        )

    def model_context_tokens(self) -> int | None:
        """The served context-window size, for the dashboard's token meter (None if unknown)."""
        try:
            return self._context_limit()
        except Exception:  # noqa: BLE001 - a meter must never break health reporting
            return None

    def _context_limit(self) -> int | None:
        if self._context_tokens is not None:
            return self._context_tokens
        with self._lock:
            model_client = self.model_client
        lookup = getattr(model_client, "model_context_tokens", None)
        if not callable(lookup):
            return None
        try:
            value = lookup()
        except Exception:  # noqa: BLE001 - unknown context window is reported, not fatal
            return None
        if isinstance(value, int) and not isinstance(value, bool) and value > 0:
            self._context_tokens = value
            return value
        return None

    @staticmethod
    def _normalize_usage(raw: object, context_tokens: int | None = None) -> dict | None:
        """Normalize an OpenAI usage block to the token counts the dashboard shows."""
        if not isinstance(raw, dict):
            return None

        def _count(value: object) -> int | None:
            if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
                return value
            return None

        prompt = _count(raw.get("prompt_tokens"))
        completion = _count(raw.get("completion_tokens"))
        total = _count(raw.get("total_tokens"))
        if total is None and prompt is not None and completion is not None:
            total = prompt + completion
        if prompt is None and completion is None and total is None:
            return None
        usage: dict[str, int] = {}
        if prompt is not None:
            usage["prompt_tokens"] = prompt
        if completion is not None:
            usage["completion_tokens"] = completion
        if total is not None:
            usage["total_tokens"] = total
        limit = _count(context_tokens)
        if limit:
            usage["context_tokens"] = limit
        return usage

    def close(self) -> None:
        self._executor.shutdown(wait=True)
        with self._lock:
            clients = [self.model_client, *self._retired_clients]
            self._retired_clients.clear()
        seen: set[int] = set()
        for model_client in clients:
            if id(model_client) in seen:
                continue
            seen.add(id(model_client))
            close = getattr(model_client, "close", None)
            if close:
                close()
