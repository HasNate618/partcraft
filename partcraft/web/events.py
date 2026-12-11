"""Persisted run events and thread-safe SSE subscriptions."""

from __future__ import annotations

import json
import os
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
    """Run-event log plus live subscriptions.

    Lock discipline matters here: reasoning streams publish thousands of events, and
    subscribers/reload churn constantly reads the log. The lock is therefore held only to
    assign an id, append one line, and snapshot subscriber queues — never for file reads
    or JSON parsing, which happen outside it (an earlier version parsed the whole file
    under the lock in publish/_subscribe and wedged the whole dashboard under load).
    """

    def __init__(self, results_dir: Path) -> None:
        self.results_dir = Path(results_dir)
        self._lock = threading.Lock()
        self._subscribers: dict[str, list[queue.Queue[RunEvent]]] = {}
        # Next event id per run, seeded once from disk (outside the lock, then merged).
        self._next_id: dict[str, int] = {}

    def _path(self, run_id: str) -> Path:
        return self.results_dir / "runs" / run_id / "events.jsonl"

    def read(self, run_id: str) -> list[RunEvent]:
        path = self._path(run_id)
        if not path.exists():
            return []
        events = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                events.append(RunEvent(**json.loads(line)))
            except (ValueError, TypeError):
                # A crash mid-append can leave a partial tail line; events are an ephemeral
                # UI stream, so skip the corrupt line instead of failing every reader.
                continue
        # Concurrent publishers assign ids under the lock but write outside it (see
        # publish), so file order may differ from id order by a hair; sort by id.
        events.sort(key=lambda event: event.id)
        return events

    def _seed_from_disk(self, run_id: str) -> None:
        """Merge the on-disk max id into the counter. Reads happen outside the lock."""
        if run_id in self._next_id:
            return
        events = self.read(run_id)
        floor = (events[-1].id + 1) if events else 1
        with self._lock:
            self._next_id[run_id] = max(self._next_id.get(run_id, 1), floor)

    def latest_event_id(self, run_id: str) -> int:
        with self._lock:
            nxt = self._next_id.get(run_id)
        if nxt is not None:
            return nxt - 1
        self._seed_from_disk(run_id)
        with self._lock:
            return self._next_id.get(run_id, 1) - 1

    def publish(
        self,
        run_id: str,
        stage: str,
        message: str,
        *,
        attempt: int | None = None,
        terminal: bool | None = None,
    ) -> RunEvent:
        if run_id not in self._next_id:
            self._seed_from_disk(run_id)
        path = self._path(run_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            event = RunEvent(
                id=self._next_id[run_id],
                run_id=run_id,
                stage=stage,
                attempt=attempt,
                message=message,
                created_at=datetime.now(UTC).isoformat(),
                terminal=terminal,
            )
            self._next_id[run_id] = event.id + 1
            subscribers = list(self._subscribers.get(run_id, []))
        # Serialize and append outside the lock: the critical section above is only the
        # id assignment + subscriber snapshot. A single O_APPEND write keeps lines whole
        # under concurrency, and readers sort by id in case two publishers race.
        payload = (json.dumps(event.to_dict(), sort_keys=True) + "\n").encode("utf-8")
        prefix = b""
        try:
            with path.open("rb") as handle:
                handle.seek(0, 2)
                if handle.tell() > 0:
                    handle.seek(-1, 2)
                    if handle.read(1) != b"\n":
                        prefix = b"\n"
        except FileNotFoundError:
            pass
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND)
        try:
            os.write(fd, prefix + payload)
        finally:
            os.close(fd)
        for subscriber in subscribers:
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
        # Register first (under the lock, no IO) so anything published while the replay
        # snapshot is being read lands in the queue; stream() dedupes by id afterwards.
        with self._lock:
            self._subscribers.setdefault(run_id, []).append(subscriber)
        events = self.read(run_id)
        with self._lock:
            floor = (events[-1].id + 1) if events else 1
            self._next_id[run_id] = max(self._next_id.get(run_id, 1), floor)
        replay = [event for event in events if event.id > last_event_id]
        # A consumed terminal closes the stream only when no later event
        # exists. Non-terminal generation completion must keep waiting for
        # requested slicing, including when new events arrive after replay.
        terminal_consumed = bool(events) and (
            events[-1].id <= last_event_id and events[-1].is_terminal
        )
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
            floor = replay[-1].id if replay else last_event_id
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
                if event.id <= floor:
                    continue  # already delivered via the replay snapshot
                floor = event.id
                yield format_sse(event)
                if event.is_terminal:
                    return
        finally:
            self.unsubscribe(run_id, subscriber)


def format_sse(event: RunEvent) -> str:
    data = json.dumps(event.to_dict(), sort_keys=True)
    return f"id: {event.id}\nevent: stage\ndata: {data}\n\n"
