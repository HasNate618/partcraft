"""Persisted run events and thread-safe SSE subscriptions."""

from __future__ import annotations

import json
import queue
import threading
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path


@dataclass(frozen=True)
class RunEvent:
    id: int
    run_id: str
    stage: str
    attempt: int | None
    message: str
    created_at: str
    terminal: bool | None = None

    @property
    def is_terminal(self) -> bool:
        if self.terminal is not None:
            return self.terminal
        return self.stage in {"completed", "failed"}

    def to_dict(self) -> dict:
        return asdict(self)


class EventBroker:
    def __init__(self, results_dir: Path) -> None:
        self.results_dir = Path(results_dir)
        self._lock = threading.Lock()
        self._subscribers: dict[str, list[queue.Queue[RunEvent]]] = {}

    def _path(self, run_id: str) -> Path:
        return self.results_dir / "runs" / run_id / "events.jsonl"

    def read(self, run_id: str) -> list[RunEvent]:
        path = self._path(run_id)
        if not path.exists():
            return []
        events = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                events.append(RunEvent(**json.loads(line)))
        return events

    def latest_event_id(self, run_id: str) -> int:
        with self._lock:
            events = self.read(run_id)
            return events[-1].id if events else 0

    def publish(
        self,
        run_id: str,
        stage: str,
        message: str,
        *,
        attempt: int | None = None,
        terminal: bool | None = None,
    ) -> RunEvent:
        with self._lock:
            event = RunEvent(
                id=len(self.read(run_id)) + 1,
                run_id=run_id,
                stage=stage,
                attempt=attempt,
                message=message,
                created_at=datetime.now(UTC).isoformat(),
                terminal=terminal,
            )
            path = self._path(run_id)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(event.to_dict(), sort_keys=True) + "\n")
                handle.flush()
            for subscriber in list(self._subscribers.get(run_id, [])):
                subscriber.put_nowait(event)
            return event

    def subscribe(
        self, run_id: str, *, last_event_id: int = 0
    ) -> tuple[list[RunEvent], queue.Queue[RunEvent]]:
        replay, subscriber, _ = self._subscribe(run_id, last_event_id=last_event_id)
        return replay, subscriber

    def _subscribe(
        self, run_id: str, *, last_event_id: int = 0
    ) -> tuple[list[RunEvent], queue.Queue[RunEvent], bool]:
        subscriber: queue.Queue[RunEvent] = queue.Queue()
        with self._lock:
            events = self.read(run_id)
            replay = [event for event in events if event.id > last_event_id]
            # A consumed terminal closes the stream only when no later event
            # exists. Non-terminal generation completion must keep waiting for
            # requested slicing, including when new events arrive after replay.
            terminal_consumed = bool(events) and (
                events[-1].id <= last_event_id and events[-1].is_terminal
            )
            self._subscribers.setdefault(run_id, []).append(subscriber)
        return replay, subscriber, terminal_consumed

    def unsubscribe(self, run_id: str, subscriber: queue.Queue[RunEvent]) -> None:
        with self._lock:
            subscribers = self._subscribers.get(run_id, [])
            if subscriber in subscribers:
                subscribers.remove(subscriber)
            if not subscribers:
                self._subscribers.pop(run_id, None)

    def stream(self, run_id: str, *, last_event_id: int = 0) -> Iterator[str]:
        replay, subscriber, terminal_consumed = self._subscribe(
            run_id, last_event_id=last_event_id
        )
        try:
            if terminal_consumed:
                return
            for event in replay:
                yield format_sse(event)
                if event.is_terminal and event == replay[-1]:
                    return
            while True:
                try:
                    event = subscriber.get(timeout=15)
                except queue.Empty:
                    yield ": keepalive\n\n"
                    continue
                yield format_sse(event)
                if event.is_terminal:
                    return
        finally:
            self.unsubscribe(run_id, subscriber)


def format_sse(event: RunEvent) -> str:
    data = json.dumps(event.to_dict(), sort_keys=True)
    return f"id: {event.id}\nevent: stage\ndata: {data}\n\n"
