import json
import queue
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from partcraft.web.events import EventBroker, format_sse


def test_publish_persists_and_replays(tmp_path):
    broker = EventBroker(tmp_path)
    first = broker.publish("a" * 32, "queued", "Waiting", attempt=None)
    second = broker.publish("a" * 32, "generating", "Generating", attempt=1)

    assert first.id == 1
    assert second.id == 2
    replay, queue = broker.subscribe("a" * 32, last_event_id=1)
    assert [event.id for event in replay] == [2]
    broker.unsubscribe("a" * 32, queue)

    path = tmp_path / "runs" / ("a" * 32) / "events.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert [row["stage"] for row in rows] == ["queued", "generating"]


def test_format_sse_contains_stable_id_and_json(tmp_path):
    broker = EventBroker(tmp_path)
    event = broker.publish("b" * 32, "queued", "Waiting", attempt=None)
    payload = format_sse(event)
    assert f"id: {event.id}\n" in payload
    assert "event: stage\n" in payload
    assert '"stage": "queued"' in payload


def test_concurrent_publishers_allocate_gap_free_ids(tmp_path):
    broker = EventBroker(tmp_path)
    run_id = "c" * 32
    publisher_count = 8
    events_per_publisher = 4
    start = threading.Barrier(publisher_count)

    def publish_batch(publisher):
        start.wait(timeout=5)
        return [
            broker.publish(run_id, "generating", f"{publisher}:{index}", attempt=index)
            for index in range(events_per_publisher)
        ]

    with ThreadPoolExecutor(max_workers=publisher_count) as executor:
        batches = list(executor.map(publish_batch, range(publisher_count)))

    published = [event for batch in batches for event in batch]
    expected_count = publisher_count * events_per_publisher
    assert sorted(event.id for event in published) == list(range(1, expected_count + 1))
    assert len({event.message for event in published}) == expected_count
    assert broker.read(run_id) == sorted(published, key=lambda event: event.id)


def test_replay_and_subscription_are_atomic_with_publish(tmp_path, monkeypatch):
    broker = EventBroker(tmp_path)
    run_id = "d" * 32
    first = broker.publish(run_id, "queued", "Waiting")
    replay_started = threading.Event()
    continue_replay = threading.Event()
    publisher_started = threading.Event()
    original_read = broker.read
    read_intercepted = False

    def blocking_read(requested_run_id):
        nonlocal read_intercepted
        events = original_read(requested_run_id)
        if not read_intercepted:
            read_intercepted = True
            replay_started.set()
            assert continue_replay.wait(timeout=5)
        return events

    monkeypatch.setattr(broker, "read", blocking_read)

    def publish_live_event():
        publisher_started.set()
        return broker.publish(run_id, "generating", "Generating")

    with ThreadPoolExecutor(max_workers=2) as executor:
        subscription = executor.submit(broker.subscribe, run_id)
        try:
            assert replay_started.wait(timeout=5)
            publication = executor.submit(publish_live_event)
            assert publisher_started.wait(timeout=5)
        finally:
            continue_replay.set()
        replay, subscriber = subscription.result(timeout=5)
        live_event = publication.result(timeout=5)

    try:
        assert replay == [first]
        assert subscriber.get_nowait() == live_event
        with pytest.raises(queue.Empty):
            subscriber.get_nowait()
    finally:
        broker.unsubscribe(run_id, subscriber)


def test_stream_replays_events_after_consumed_generation_terminal(tmp_path):
    broker = EventBroker(tmp_path)
    run_id = "7" * 32
    assert broker.latest_event_id(run_id) == 0
    broker.publish(run_id, "queued", "Waiting")
    generation_terminal = broker.publish(run_id, "completed", "Generation completed")
    assert broker.latest_event_id(run_id) == generation_terminal.id
    slicing = broker.publish(run_id, "slicing", "Slicing")
    slice_terminal = broker.publish(run_id, "completed", "Slicing completed")
    assert broker.latest_event_id(run_id) == slice_terminal.id

    frames = list(broker.stream(run_id, last_event_id=generation_terminal.id))

    assert frames == [format_sse(slicing), format_sse(slice_terminal)]
    assert run_id not in broker._subscribers


@pytest.mark.parametrize("cursor", [0, 1], ids=["full-history", "stale-cursor"])
@pytest.mark.parametrize("generation_stage", ["completed", "failed"])
def test_stream_replays_generation_and_later_slice_events(tmp_path, cursor, generation_stage):
    broker = EventBroker(tmp_path)
    run_id = "8" * 32
    events = [
        broker.publish(run_id, "queued", "Waiting"),
        broker.publish(run_id, "generating", "Generating"),
        broker.publish(run_id, "executing", "Executing"),
        broker.publish(run_id, generation_stage, "Generation finished"),
        broker.publish(run_id, "slicing", "Slicing"),
        broker.publish(run_id, "completed", "Slicing completed"),
    ]

    frames = list(broker.stream(run_id, last_event_id=cursor))

    assert frames == [format_sse(event) for event in events[cursor:]]
    assert run_id not in broker._subscribers


def test_stream_continues_after_replay_ending_at_nonterminal_generation(tmp_path):
    broker = EventBroker(tmp_path)
    run_id = "6" * 32
    generation_terminal = broker.publish(
        run_id, "completed", "Generation completed", terminal=False
    )
    stream = broker.stream(run_id)

    assert next(stream) == format_sse(generation_terminal)
    slicing = broker.publish(run_id, "slicing", "Slicing")
    slice_terminal = broker.publish(run_id, "completed", "Slicing completed", terminal=True)

    assert list(stream) == [format_sse(slicing), format_sse(slice_terminal)]
    assert run_id not in broker._subscribers


def test_stream_waits_after_consumed_nonterminal_generation(tmp_path, monkeypatch):
    broker = EventBroker(tmp_path)
    run_id = "4" * 32
    generation_terminal = broker.publish(
        run_id, "completed", "Generation completed", terminal=False
    )
    original_get = queue.Queue.get

    def get_with_live_slice_events(subscriber, block=True, timeout=None):
        if subscriber.empty():
            broker.publish(run_id, "slicing", "Slicing")
            broker.publish(run_id, "completed", "Slicing completed", terminal=True)
        return original_get(subscriber, block=False)

    monkeypatch.setattr(queue.Queue, "get", get_with_live_slice_events)

    frames = list(broker.stream(run_id, last_event_id=generation_terminal.id))

    assert [json.loads(frame.split("data: ", 1)[1])["stage"] for frame in frames] == [
        "slicing",
        "completed",
    ]
    assert run_id not in broker._subscribers


@pytest.mark.parametrize("stage", ["completed", "failed"])
def test_legacy_persisted_terminal_infers_finality_from_stage(tmp_path, monkeypatch, stage):
    broker = EventBroker(tmp_path)
    run_id = "5" * 32
    terminal = broker.publish(run_id, stage, "Finished")
    path = tmp_path / "runs" / run_id / "events.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    for row in rows:
        row.pop("terminal")
    path.write_text(
        "".join(json.dumps(row) + "\n" for row in rows),
        encoding="utf-8",
    )

    def unexpected_get(*args, **kwargs):
        pytest.fail("legacy terminal event kept the stream open")

    monkeypatch.setattr(queue.Queue, "get", unexpected_get)

    assert list(broker.stream(run_id)) == [format_sse(terminal)]
    assert run_id not in broker._subscribers


@pytest.mark.parametrize("stage", ["completed", "failed"])
def test_stream_replays_persisted_terminal_and_closes(tmp_path, monkeypatch, stage):
    broker = EventBroker(tmp_path)
    run_id = "e" * 32
    broker.publish(run_id, "queued", "Waiting")
    terminal = broker.publish(run_id, stage, "Finished")

    def unexpected_get(*args, **kwargs):
        pytest.fail("stream waited after replaying a terminal event")

    monkeypatch.setattr(queue.Queue, "get", unexpected_get)

    assert list(broker.stream(run_id)) == [format_sse(broker.read(run_id)[0]), format_sse(terminal)]
    assert run_id not in broker._subscribers


@pytest.mark.parametrize("stage", ["completed", "failed"])
def test_stream_closes_immediately_after_consumed_terminal(tmp_path, monkeypatch, stage):
    broker = EventBroker(tmp_path)
    run_id = "f" * 32
    broker.publish(run_id, "queued", "Waiting")
    terminal = broker.publish(run_id, stage, "Finished")

    def unexpected_get(*args, **kwargs):
        pytest.fail("stream waited after reconnecting to a consumed terminal event")

    monkeypatch.setattr(queue.Queue, "get", unexpected_get)

    assert list(broker.stream(run_id, last_event_id=terminal.id)) == []
    assert run_id not in broker._subscribers


@pytest.mark.parametrize("stage", ["completed", "failed"])
def test_stream_delivers_live_terminal_and_closes(tmp_path, monkeypatch, stage):
    broker = EventBroker(tmp_path)
    run_id = "1" * 32
    queued = broker.publish(run_id, "queued", "Waiting")
    stream = broker.stream(run_id)

    assert next(stream) == format_sse(queued)
    original_get = queue.Queue.get

    def get_without_waiting(subscriber, block=True, timeout=None):
        if subscriber.empty():
            pytest.fail("stream waited after delivering a terminal event")
        return original_get(subscriber, block=False)

    monkeypatch.setattr(queue.Queue, "get", get_without_waiting)
    terminal = broker.publish(run_id, stage, "Finished")

    assert next(stream) == format_sse(terminal)
    with pytest.raises(StopIteration):
        next(stream)
    assert run_id not in broker._subscribers


def test_stream_emits_keepalive_then_continues(tmp_path, monkeypatch):
    broker = EventBroker(tmp_path)
    run_id = "2" * 32
    original_get = queue.Queue.get
    timeouts = []

    def controlled_get(subscriber, block=True, timeout=None):
        timeouts.append(timeout)
        if len(timeouts) == 1:
            raise queue.Empty
        terminal = broker.publish(run_id, "completed", "Finished")
        assert original_get(subscriber, block=False) == terminal
        return terminal

    monkeypatch.setattr(queue.Queue, "get", controlled_get)

    frames = list(broker.stream(run_id))

    assert timeouts == [15, 15]
    assert frames[0] == ": keepalive\n\n"
    assert '"stage": "completed"' in frames[1]
    assert len(frames) == 2
    assert run_id not in broker._subscribers


def test_unsubscribe_removes_only_target_and_empty_run(tmp_path):
    broker = EventBroker(tmp_path)
    run_id = "3" * 32
    _, first = broker.subscribe(run_id)
    _, second = broker.subscribe(run_id)

    broker.unsubscribe(run_id, first)
    broker.unsubscribe(run_id, first)
    assert broker._subscribers[run_id] == [second]

    broker.unsubscribe(run_id, second)
    broker.unsubscribe(run_id, second)
    assert run_id not in broker._subscribers


def test_closing_stream_unsubscribes(tmp_path):
    broker = EventBroker(tmp_path)
    run_id = "4" * 32
    queued = broker.publish(run_id, "queued", "Waiting")
    stream = broker.stream(run_id)

    assert next(stream) == format_sse(queued)
    assert broker._subscribers[run_id]

    stream.close()

    assert run_id not in broker._subscribers
