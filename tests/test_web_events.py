import json

from harness.web.events import EventBroker, format_sse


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
