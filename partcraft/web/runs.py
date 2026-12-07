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

from partcraft.executor import ExecutionResult
from partcraft.pipeline import run_program, slice_existing_run, validate_slice_inputs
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


class ModelClient(Protocol):
    def health(self) -> bool: ...

    def generate(
        self,
        messages: list[dict[str, str]],
        feedback: dict | None = None,
        program: str | None = None,
    ) -> str: ...


class RunManager:
    def __init__(
        self,
        *,
        results_dir: Path,
        model_client: ModelClient,
        events: EventBroker,
        max_attempts: int = 3,
        max_workers: int = 1,
    ) -> None:
        self.results_dir = Path(results_dir)
        self.model_client = model_client
        self._events = events
        self.max_attempts = max_attempts
        self._executor = ThreadPoolExecutor(
            max_workers=max_workers, thread_name_prefix="partcraft-run"
        )
        self._status: dict[str, str] = {}
        self._run_metadata: dict[str, dict] = {}
        self._retired_clients: list[ModelClient] = []
        self._lock = threading.Lock()

    def _set_status(self, run_id: str, status: str) -> None:
        with self._lock:
            self._status[run_id] = status

    @staticmethod
    def _accepts_program(func: object) -> bool:
        try:
            parameters = inspect.signature(func).parameters
        except (TypeError, ValueError):
            return False
        return "program" in parameters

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
    ) -> str:
        run_id = self._register(messages, parent_run_id)
        self._executor.submit(
            self._run,
            run_id=run_id,
            messages=messages,
            parent_run_id=parent_run_id,
            slice_part=slice_part,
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
    ) -> dict:
        """Run a registered run to completion in the calling thread."""
        return self._run_sync(
            run_id=run_id,
            messages=messages,
            parent_run_id=parent_run_id,
            slice_part=slice_part,
            previous_program=previous_program,
        )

    def build_now(
        self,
        *,
        messages: list[dict[str, str]],
        parent_run_id: str | None,
        previous_program: str | None = None,
        slice_part: bool = False,
    ) -> dict:
        """Register and run one build to completion, for the chat tool loop."""
        run_id = self.start(messages, parent_run_id)
        return self.run_now(
            run_id=run_id,
            messages=messages,
            parent_run_id=parent_run_id,
            previous_program=previous_program,
            slice_part=slice_part,
        )

    def current_program(self, run_id: str | None) -> str | None:
        """Return the last program a run generated, for chat-driven edits."""
        if not run_id:
            return None
        try:
            receipt = self._load_valid_receipt(run_id)
        except (KeyError, ValueError, OSError):
            return None
        transcripts = receipt.get("attempt_transcripts")
        if not isinstance(transcripts, list) or not transcripts:
            return None
        last = transcripts[-1]
        program = last.get("program") if isinstance(last, dict) else None
        return program if isinstance(program, str) and program.strip() else None

    def _save_failure(
        self,
        run_id: str,
        prompt: str,
        exc: Exception,
        messages: list[dict[str, str]],
        parent_run_id: str | None,
    ) -> None:
        code = exc.code if isinstance(exc, ModelError) else "run_failed"
        execution = ExecutionResult(
            ok=False,
            elapsed_s=0.0,
            measurement=None,
            dfam=None,
            error={
                "code": code,
                "message": str(exc),
                "stage": "generate",
                "traceback": None,
            },
            stderr="",
            stl_path=None,
            render_path=None,
            step_path=None,
        )
        save_receipt(
            self.results_dir,
            prompt=prompt,
            execution=execution,
            metadata={
                "source": "web",
                "title": self._metadata_title(run_id, messages),
                "messages": messages,
                "parent_run_id": parent_run_id,
            },
            run_id=run_id,
        )

    def _run(
        self,
        *,
        run_id: str,
        messages: list[dict[str, str]],
        parent_run_id: str | None,
        slice_part: bool,
    ) -> None:
        self._run_sync(
            run_id=run_id,
            messages=messages,
            parent_run_id=parent_run_id,
            slice_part=slice_part,
        )

    def _run_sync(
        self,
        *,
        run_id: str,
        messages: list[dict[str, str]],
        parent_run_id: str | None,
        slice_part: bool,
        previous_program: str | None = None,
    ) -> dict:
        """Generate, execute, and persist one run.

        Returns the outcome so the chat tool loop can hand the model its own program and the
        exact kernel error. ``previous_program`` is the program a repair or edit starts from.
        """
        prompt = self._prompt(messages)
        attempt = 0
        last_program = {"program": previous_program}

        def generate(_prompt: str, feedback: dict | None) -> str:
            nonlocal attempt
            attempt += 1
            stage = "retrying" if feedback is not None else "generating"
            self._set_status(run_id, stage)
            self._events.publish(
                run_id,
                stage,
                "Retrying with typed harness feedback" if feedback else "Generating CadQuery",
                attempt=attempt,
            )
            response = self._generate_with_stream(
                run_id, messages, feedback, attempt, last_program["program"]
            )
            last_program["program"] = response
            self._set_status(run_id, "executing")
            self._events.publish(run_id, "executing", "Executing and measuring", attempt=attempt)
            return response

        outcome: dict = {
            "run_id": run_id,
            "ok": False,
            "execution": None,
            "program": previous_program,
            "receipt": None,
            "attempts": 0,
            "error": None,
        }
        try:
            result = run_program(
                None,
                prompt=prompt,
                results_dir=self.results_dir,
                metadata={
                    "source": "web",
                    "title": self._metadata_title(run_id, messages),
                    "messages": messages,
                    "parent_run_id": parent_run_id,
                },
                slice_part=False,
                generate=generate,
                max_attempts=self.max_attempts,
                typed=True,
                model_output=True,
                run_id=run_id,
            )
            execution = result["execution"]
            receipt = result.get("receipt") if isinstance(result.get("receipt"), dict) else {}
            transcripts = receipt.get("attempt_transcripts") or []
            final = transcripts[-1].get("program") if transcripts else None
            outcome.update(
                {
                    "ok": execution.ok,
                    "execution": execution,
                    "program": final or last_program["program"],
                    "receipt": receipt,
                    "attempts": attempt,
                    "error": execution.error,
                }
            )
            if execution.ok:
                if slice_part:
                    self._events.publish(
                        run_id,
                        "completed",
                        "Run completed",
                        attempt=attempt,
                        terminal=False,
                    )
                    self._set_status(run_id, "slicing")
                    self._events.publish(
                        run_id, "slicing", "Slicing with PrusaSlicer", attempt=attempt
                    )
                    self._slice(run_id)
                else:
                    self._set_status(run_id, "completed")
                    self._events.publish(
                        run_id,
                        "completed",
                        "Run completed",
                        attempt=attempt,
                        terminal=True,
                    )
            else:
                self._set_status(run_id, "failed")
                self._events.publish(
                    run_id,
                    "failed",
                    execution.error.get("message", "Run failed"),
                    attempt=attempt,
                    terminal=True,
                )
        except Exception as exc:
            if not (self.results_dir / "runs" / run_id / "receipt.json").exists():
                self._save_failure(run_id, prompt, exc, messages, parent_run_id)
            self._set_status(run_id, "failed")
            self._events.publish(run_id, "failed", str(exc), attempt=attempt or None, terminal=True)
            outcome["error"] = {
                "code": exc.code if isinstance(exc, ModelError) else "run_failed",
                "message": str(exc),
                "stage": "generate",
            }
        return outcome

    def _generate_with_stream(
        self,
        run_id: str,
        messages: list[dict[str, str]],
        feedback: dict | None,
        attempt: int,
        program: str | None = None,
    ) -> str:
        with self._lock:
            model_client = self.model_client
        stream = getattr(model_client, "generate_stream", None)
        if stream is None:
            if program is not None and self._accepts_program(model_client.generate):
                return model_client.generate(messages, feedback, program=program)
            return model_client.generate(messages, feedback)
        parts: list[str] = []
        buffer: list[str] = []
        buffer_size = 0
        if program is not None and self._accepts_program(stream):
            pieces = stream(messages, feedback, program=program)
        else:
            pieces = stream(messages, feedback)
        for piece in pieces:
            if not isinstance(piece, str) or not piece:
                continue
            parts.append(piece)
            buffer.append(piece)
            buffer_size += len(piece)
            if buffer_size >= 48:
                self._events.publish(
                    run_id,
                    "delta",
                    "".join(buffer),
                    attempt=attempt,
                    terminal=False,
                )
                buffer = []
                buffer_size = 0
        if buffer:
            self._events.publish(
                run_id,
                "delta",
                "".join(buffer),
                attempt=attempt,
                terminal=False,
            )
        return "".join(parts)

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
            return {"run_id": run_id, "status": status, "receipt": None}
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
