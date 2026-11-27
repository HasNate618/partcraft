"""Background orchestration around the existing Stark harness."""

from __future__ import annotations

import json
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Protocol

from harness.executor import ExecutionResult
from harness.pipeline import run_program, slice_existing_run
from harness.receipt import load_receipt, save_receipt
from harness.web.events import EventBroker
from harness.web.model import ModelError


class ModelClient(Protocol):
    def health(self) -> bool: ...

    def generate(self, messages: list[dict[str, str]], feedback: dict | None = None) -> str: ...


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
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="stark-run")
        self._status: dict[str, str] = {}
        self._lock = threading.Lock()

    def _set_status(self, run_id: str, status: str) -> None:
        with self._lock:
            self._status[run_id] = status

    def _prompt(self, messages: list[dict[str, str]]) -> str:
        return "\n".join(f"{message['role']}: {message['content']}" for message in messages)

    def _title(self, messages: list[dict[str, str]]) -> str:
        first = next(
            (item["content"] for item in messages if item["role"] == "user"),
            "Untitled part",
        )
        return first.strip()[:60]

    def create(
        self,
        *,
        messages: list[dict[str, str]],
        parent_run_id: str | None,
        slice_part: bool,
    ) -> str:
        run_id = uuid.uuid4().hex
        self._set_status(run_id, "queued")
        self._events.publish(run_id, "queued", "Run queued", attempt=None)
        self._executor.submit(
            self._run,
            run_id=run_id,
            messages=messages,
            parent_run_id=parent_run_id,
            slice_part=slice_part,
        )
        return run_id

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
                "title": self._title(messages),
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
        prompt = self._prompt(messages)
        attempt = 0

        def generate(_prompt: str, feedback: dict | None) -> str:
            nonlocal attempt
            attempt += 1
            stage = "retrying" if feedback is not None else "generating"
            self._events.publish(
                run_id,
                stage,
                "Retrying with typed harness feedback" if feedback else "Generating CadQuery",
                attempt=attempt,
            )
            response = self.model_client.generate(messages, feedback)
            self._events.publish(run_id, "executing", "Executing and measuring", attempt=attempt)
            return response

        try:
            result = run_program(
                None,
                prompt=prompt,
                results_dir=self.results_dir,
                metadata={
                    "source": "web",
                    "title": self._title(messages),
                    "messages": messages,
                    "parent_run_id": parent_run_id,
                },
                slice_part=slice_part,
                generate=generate,
                max_attempts=self.max_attempts,
                typed=True,
                model_output=True,
                run_id=run_id,
            )
            execution = result["execution"]
            if execution.ok:
                self._set_status(run_id, "completed")
                self._events.publish(run_id, "completed", "Run completed", attempt=attempt)
            else:
                self._set_status(run_id, "failed")
                self._events.publish(
                    run_id,
                    "failed",
                    execution.error.get("message", "Run failed"),
                    attempt=attempt,
                )
        except Exception as exc:
            if not (self.results_dir / "runs" / run_id / "receipt.json").exists():
                self._save_failure(run_id, prompt, exc, messages, parent_run_id)
            self._set_status(run_id, "failed")
            self._events.publish(run_id, "failed", str(exc), attempt=attempt or None)

    def get(self, run_id: str) -> dict | None:
        status = self._status.get(run_id)
        try:
            receipt = load_receipt(self.results_dir, run_id)
        except KeyError:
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
        except (json.JSONDecodeError, OSError):
            return {
                "run_id": run_id,
                "status": "failed",
                "receipt": None,
                "error": "corrupt receipt",
            }
        if status is None:
            status = "completed" if receipt.get("execution", {}).get("ok") else "failed"
        return {"run_id": run_id, "status": status, "receipt": receipt}

    def list(self, limit: int = 20) -> list[dict]:
        summaries = []
        for path in (self.results_dir / "runs").glob("*/receipt.json"):
            try:
                receipt = json.loads(path.read_text(encoding="utf-8"))
                execution = receipt.get("execution") or {}
                metadata = receipt.get("metadata") or {}
                messages = metadata.get("messages") or []
                title = metadata.get("title") or "Untitled part"
                summaries.append(
                    {
                        "run_id": receipt["run_id"],
                        "title": title,
                        "prompt": receipt.get("prompt", ""),
                        "parent_run_id": metadata.get("parent_run_id"),
                        "status": self._status.get(
                            receipt["run_id"],
                            "completed" if execution.get("ok") else "failed",
                        ),
                        "execution_ok": bool(execution.get("ok")),
                        "print_ready": (receipt.get("print_verdict") or {}).get("print_ready"),
                        "bbox_mm": (execution.get("measurement") or {}).get("bbox_mm"),
                        "created_at": receipt.get("created_at"),
                        "messages": messages,
                    }
                )
            except (json.JSONDecodeError, OSError, KeyError, TypeError):
                continue
        summaries.sort(key=lambda item: item["created_at"] or "", reverse=True)
        return summaries[:limit]

    def slice(self, run_id: str) -> None:
        current = self.get(run_id)
        if current is None:
            raise KeyError(run_id)
        if current["status"] in {"queued", "generating", "executing", "retrying", "slicing"}:
            raise ValueError("run is already active")
        receipt = current.get("receipt")
        if not receipt or not receipt.get("execution", {}).get("ok"):
            raise ValueError("run has no successful execution")
        self._set_status(run_id, "slicing")
        self._events.publish(run_id, "slicing", "Slicing with PrusaSlicer", attempt=None)
        self._executor.submit(self._slice, run_id=run_id)

    def _slice(self, run_id: str) -> None:
        try:
            slice_existing_run(self.results_dir, run_id)
            self._set_status(run_id, "completed")
            self._events.publish(run_id, "completed", "Slicing completed", attempt=None)
        except Exception as exc:
            self._set_status(run_id, "failed")
            self._events.publish(run_id, "failed", str(exc), attempt=None)

    def events(self, run_id: str, last_event_id: int = 0):
        return self._events.stream(run_id, last_event_id=last_event_id)

    def model_health(self) -> bool:
        return self.model_client.health()

    def close(self) -> None:
        self._executor.shutdown(wait=True)
        close = getattr(self.model_client, "close", None)
        if close:
            close()
