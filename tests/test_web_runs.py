import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from harness.web.app import create_app
from harness.web.model import ModelError


class FakeModel:
    def health(self):
        return True

    def generate(self, messages, feedback=None):
        return "```python\nimport cadquery as cq\nresult = cq.Workplane('XY').box(20, 20, 20)\n```"


class BlockingModel(FakeModel):
    def __init__(self):
        self.started = threading.Event()
        self.release = threading.Event()

    def generate(self, messages, feedback=None):
        self.started.set()
        assert self.release.wait(timeout=10)
        return super().generate(messages, feedback)


class FailingModel:
    def health(self):
        return True

    def generate(self, messages, feedback=None):
        raise ModelError("model_unavailable", "offline")


def wait_for_completion(client, run_id):
    for _ in range(200):
        response = client.get(f"/api/runs/{run_id}")
        assert response.status_code == 200
        payload = response.json()
        if payload["status"] in {"completed", "failed"}:
            return payload
        time.sleep(0.05)
    raise AssertionError("run did not finish")


def test_api_generates_and_serves_step(tmp_path):
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=FakeModel(),
    )
    with TestClient(app) as client:
        response = client.post(
            "/api/runs",
            json={"messages": [{"role": "user", "content": "20 mm cube"}]},
        )
        assert response.status_code == 202
        run_id = response.json()["run_id"]
        payload = wait_for_completion(client, run_id)
        assert payload["status"] == "completed"
        assert payload["receipt"]["execution"]["measurement"]["bbox_mm"]["x"] == 20
        assert payload["receipt"]["execution"]["step_path"] == (
            f"/api/runs/{run_id}/artifacts/part.step"
        )
        status_text = client.get(f"/api/runs/{run_id}").text
        assert str(tmp_path) not in status_text

        step = client.get(f"/api/runs/{run_id}/artifacts/part.step")
        assert step.status_code == 200
        assert step.content.startswith(b"ISO-10303-21")

        events = client.get(f"/api/runs/{run_id}/events")
        assert events.status_code == 200
        assert '"stage": "completed"' in events.text

        listed = client.get("/api/runs").json()["runs"]
        assert listed[0]["run_id"] == run_id


def test_model_failure_is_persisted(tmp_path):
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=FailingModel(),
    )
    with TestClient(app) as client:
        run_id = client.post(
            "/api/runs",
            json={"messages": [{"role": "user", "content": "20 mm cube"}]},
        ).json()["run_id"]
        payload = wait_for_completion(client, run_id)
        assert payload["status"] == "failed"
        assert payload["receipt"]["execution"]["error"]["code"] == "model_unavailable"


def test_corrupt_receipt_returns_failed_state(tmp_path):
    run_id = "c" * 32
    receipt_path = tmp_path / "runs" / run_id / "receipt.json"
    receipt_path.parent.mkdir(parents=True)
    receipt_path.write_text("{not json")
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=FakeModel(),
    )
    with TestClient(app) as client:
        payload = client.get(f"/api/runs/{run_id}").json()
        assert payload["status"] == "failed"
        assert payload["receipt"] is None
        assert payload["error"] == "corrupt receipt"


def test_invalid_run_and_artifact_names_are_rejected(tmp_path):
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=FakeModel(),
    )
    with TestClient(app) as client:
        assert client.get("/api/runs/not-a-run").status_code == 400
        assert (
            client.get(
                "/api/runs/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/artifacts/../receipt.json"
            ).status_code
            == 404
        )
        assert client.post("/api/runs/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/slice").status_code == 404


def test_slice_endpoint_uses_existing_run(tmp_path, monkeypatch):
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=FakeModel(),
    )
    monkeypatch.setattr(
        "harness.web.runs.slice_existing_run",
        lambda results_dir, run_id: {"print_verdict": {"print_ready": True}},
    )
    with TestClient(app) as client:
        run_id = client.post(
            "/api/runs",
            json={"messages": [{"role": "user", "content": "20 mm cube"}]},
        ).json()["run_id"]
        wait_for_completion(client, run_id)
        response = client.post(f"/api/runs/{run_id}/slice")
        assert response.status_code == 202
        payload = wait_for_completion(client, run_id)
        assert payload["status"] == "completed"


def test_events_accept_initial_cursor_after_generation_terminal(tmp_path, monkeypatch):
    slicing_started = threading.Event()
    release_slicing = threading.Event()

    def block_slice(results_dir, run_id):
        slicing_started.set()
        assert release_slicing.wait(timeout=10)

    monkeypatch.setattr("harness.web.runs.slice_existing_run", block_slice)
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=FakeModel(),
    )
    with TestClient(app) as client:
        run_id = client.post(
            "/api/runs",
            json={"messages": [{"role": "user", "content": "20 mm cube"}]},
        ).json()["run_id"]
        wait_for_completion(client, run_id)
        generation_events = client.get(f"/api/runs/{run_id}/events").text
        generation_terminal_id = max(
            int(line.removeprefix("id: "))
            for line in generation_events.splitlines()
            if line.startswith("id: ")
        )
        assert client.get(f"/api/runs/{run_id}").json()["last_event_id"] == (
            generation_terminal_id
        )
        slice_response = client.post(f"/api/runs/{run_id}/slice")
        assert slice_response.status_code == 202
        assert slice_response.json()["last_event_id"] == generation_terminal_id
        assert slicing_started.wait(timeout=5)

        try:
            with ThreadPoolExecutor(max_workers=1) as requests:
                pending_events = requests.submit(
                    client.get,
                    f"/api/runs/{run_id}/events?after={generation_terminal_id}",
                    headers={"Last-Event-ID": "0"},
                )
                release_slicing.set()
                events = pending_events.result(timeout=10)
        finally:
            release_slicing.set()

        assert events.status_code == 200
        stages = [
            json.loads(line.removeprefix("data: "))["stage"]
            for line in events.text.splitlines()
            if line.startswith("data: ")
        ]
        assert stages == ["slicing", "completed"]
        ids = [
            int(line.removeprefix("id: "))
            for line in events.text.splitlines()
            if line.startswith("id: ")
        ]
        assert ids[0] > generation_terminal_id

        # The header and query cursors combine by taking the later position.
        consumed = client.get(
            f"/api/runs/{run_id}/events?after=1",
            headers={"Last-Event-ID": str(ids[-1])},
        )
        assert consumed.text == ""
        assert client.get(f"/api/runs/{run_id}/events?after=-1").status_code == 400
        assert client.get(f"/api/runs/{run_id}/events?after=nope").status_code == 400


def test_receipt_artifact_is_sanitized(tmp_path):
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=FakeModel(),
    )
    with TestClient(app) as client:
        run_id = client.post(
            "/api/runs",
            json={"messages": [{"role": "user", "content": "20 mm cube"}]},
        ).json()["run_id"]
        wait_for_completion(client, run_id)
        receipt_path = tmp_path / "runs" / run_id / "receipt.json"
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        receipt["print_verdict"] = {
            "slicer": {
                "stdout": f"Saving G-code to {tmp_path}/runs/{run_id}/part.gcode",
                "stderr": f"Read STL from {tmp_path}/runs/{run_id}/part.stl",
            }
        }
        receipt_path.write_text(json.dumps(receipt), encoding="utf-8")

        response = client.get(f"/api/runs/{run_id}/artifacts/receipt.json")

        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/json")
        assert "content-disposition" not in response.headers
        assert str(tmp_path) not in response.text
        payload = response.json()
        assert payload["execution"]["step_path"] == (
            f"/api/runs/{run_id}/artifacts/part.step"
        )
        assert payload["execution"]["stl_path"] == (
            f"/api/runs/{run_id}/artifacts/part.stl"
        )
        assert payload["execution"]["render_path"] == (
            f"/api/runs/{run_id}/artifacts/part.svg"
        )
        assert payload["attempts"][0]["step_path"] == (
            f"/api/runs/{run_id}/artifacts/part.step"
        )
        assert payload["print_verdict"]["slicer"]["stdout"] == (
            f"Saving G-code to [stark-results]/runs/{run_id}/part.gcode"
        )
        assert payload["print_verdict"]["slicer"]["stderr"] == (
            f"Read STL from [stark-results]/runs/{run_id}/part.stl"
        )
        assert str(tmp_path) in receipt_path.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "contents",
    [
        b"[]",
        b"null",
        b'{"execution": null}',
        b"{}",
        b'{"run_id": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "execution": {"ok": true}}',
        b'{"run_id": "cccccccccccccccccccccccccccccccc", "execution": {"ok": "true"}}',
        b'{"run_id": "cccccccccccccccccccccccccccccccc", '
        b'"execution": {"ok": true}, "attempts": null}',
        b'{"run_id": "cccccccccccccccccccccccccccccccc", '
        b'"execution": {"ok": true}, "attempts": {}}',
        b'{"run_id": "cccccccccccccccccccccccccccccccc", '
        b'"execution": {"ok": true}, "attempts": [null]}',
        b'{"run_id": "cccccccccccccccccccccccccccccccc", '
        b'"execution": {"ok": true}, "attempts": [{}, "bad"]}',
        b'{"run_id": "cccccccccccccccccccccccccccccccc", '
        b'"execution": {"ok": true}, "print_verdict": []}',
        b'{"run_id": "cccccccccccccccccccccccccccccccc", '
        b'"execution": {"ok": true}, "print_verdict": "bad"}',
        b'{"run_id": "cccccccccccccccccccccccccccccccc", '
        b'"execution": {"ok": true}, "print_verdict": {"slicer": []}}',
        b'{"run_id": "cccccccccccccccccccccccccccccccc", '
        b'"execution": {"ok": true}, "print_verdict": {"slicer": "bad"}}',
        b"\xff",
    ],
    ids=[
        "list-root",
        "null-root",
        "null-execution",
        "empty",
        "wrong-run-id",
        "non-boolean-ok",
        "null-attempts",
        "object-attempts",
        "null-attempt",
        "non-object-attempt",
        "list-verdict",
        "string-verdict",
        "list-slicer",
        "string-slicer",
        "invalid-utf8",
    ],
)
def test_structurally_corrupt_receipts_are_failed_and_skipped(tmp_path, contents):
    run_id = "c" * 32
    receipt_path = tmp_path / "runs" / run_id / "receipt.json"
    receipt_path.parent.mkdir(parents=True)
    receipt_path.write_bytes(contents)
    valid_run_id = "d" * 32
    valid_path = tmp_path / "runs" / valid_run_id / "receipt.json"
    valid_path.parent.mkdir(parents=True)
    valid_path.write_text(
        json.dumps(
            {
                "run_id": valid_run_id,
                "created_at": "2026-01-01T00:00:00+00:00",
                "prompt": "valid run",
                "metadata": {},
                "execution": {"ok": True},
            }
        ),
        encoding="utf-8",
    )
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=FakeModel(),
    )
    with TestClient(app) as client:
        response = client.get(f"/api/runs/{run_id}")
        assert response.status_code == 200
        assert response.json() == {
            "run_id": run_id,
            "status": "failed",
            "receipt": None,
            "error": "corrupt receipt",
            "last_event_id": 0,
        }
        listed = client.get("/api/runs").json()["runs"]
        assert [item["run_id"] for item in listed] == [valid_run_id]
        assert listed[0]["status"] == "completed"
        artifact = client.get(f"/api/runs/{run_id}/artifacts/receipt.json")
        assert artifact.status_code == 404


def test_concurrent_slice_requests_admit_only_one(tmp_path, monkeypatch):
    slicing_started = threading.Event()
    release_slicing = threading.Event()

    def block_slice(results_dir, run_id):
        slicing_started.set()
        assert release_slicing.wait(timeout=10)

    monkeypatch.setattr("harness.web.runs.slice_existing_run", block_slice)
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=FakeModel(),
        max_concurrent_runs=2,
    )
    with TestClient(app) as client:
        run_id = client.post(
            "/api/runs",
            json={"messages": [{"role": "user", "content": "20 mm cube"}]},
        ).json()["run_id"]
        wait_for_completion(client, run_id)
        manager = app.state.manager
        original_get = manager.get
        both_checked = threading.Barrier(2)

        def synchronized_get(check_run_id):
            payload = original_get(check_run_id)
            both_checked.wait(timeout=5)
            return payload

        monkeypatch.setattr(manager, "get", synchronized_get)
        try:
            with ThreadPoolExecutor(max_workers=2) as requests:
                futures = [
                    requests.submit(client.post, f"/api/runs/{run_id}/slice")
                    for _ in range(2)
                ]
                responses = [future.result(timeout=10) for future in futures]
            assert sorted(response.status_code for response in responses) == [202, 409]
            assert slicing_started.wait(timeout=5)
        finally:
            release_slicing.set()


def test_slice_failure_does_not_override_receipt_status(tmp_path, monkeypatch):
    def fail_slice(results_dir, run_id):
        raise RuntimeError("slicer unavailable")

    monkeypatch.setattr("harness.web.runs.slice_existing_run", fail_slice)
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=FakeModel(),
    )
    with TestClient(app) as client:
        run_id = client.post(
            "/api/runs",
            json={"messages": [{"role": "user", "content": "20 mm cube"}]},
        ).json()["run_id"]
        wait_for_completion(client, run_id)
        receipt_path = tmp_path / "runs" / run_id / "receipt.json"
        original_receipt = receipt_path.read_bytes()
        assert client.post(f"/api/runs/{run_id}/slice").status_code == 202
        for _ in range(200):
            if app.state.manager._get_status(run_id) == "failed":
                break
            time.sleep(0.01)
        else:
            raise AssertionError("slice failure did not finish")

        detail = client.get(f"/api/runs/{run_id}").json()
        listed = client.get("/api/runs").json()["runs"]
        assert detail["status"] == "completed"
        assert detail["receipt"]["execution"]["ok"] is True
        assert listed[0]["run_id"] == run_id
        assert listed[0]["status"] == "completed"
        assert receipt_path.read_bytes() == original_receipt


def test_terminal_status_is_consistent_after_restart(tmp_path):
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=FakeModel(),
    )
    with TestClient(app) as client:
        run_id = client.post(
            "/api/runs",
            json={"messages": [{"role": "user", "content": "20 mm cube"}]},
        ).json()["run_id"]
        wait_for_completion(client, run_id)
        app.state.manager._set_status(run_id, "failed")
        assert client.get(f"/api/runs/{run_id}").json()["status"] == "completed"
        assert client.get("/api/runs").json()["runs"][0]["status"] == "completed"

    restarted = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=FakeModel(),
    )
    with TestClient(restarted) as client:
        assert client.get(f"/api/runs/{run_id}").json()["status"] == "completed"
        assert client.get("/api/runs").json()["runs"][0]["status"] == "completed"


def test_active_run_status_and_metadata_are_visible_before_completion(tmp_path):
    model = BlockingModel()
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=model,
    )
    messages = [{"role": "user", "content": "20 mm cube"}]
    parent_run_id = "a" * 32
    with TestClient(app) as client:
        try:
            run_id = client.post(
                "/api/runs",
                json={"messages": messages, "parent_run_id": parent_run_id},
            ).json()["run_id"]
            assert model.started.wait(timeout=5)

            detail = client.get(f"/api/runs/{run_id}").json()
            assert detail["status"] == "generating"
            assert detail["receipt"] is None
            listed = client.get("/api/runs").json()["runs"]
            assert len(listed) == 1
            assert listed[0]["run_id"] == run_id
            assert listed[0]["status"] == "generating"
            assert listed[0]["title"] == "20 mm cube"
            assert listed[0]["prompt"] == "user: 20 mm cube"
            assert listed[0]["parent_run_id"] == parent_run_id
            assert listed[0]["messages"] == messages
            assert listed[0]["created_at"]
        finally:
            model.release.set()
        assert wait_for_completion(client, run_id)["status"] == "completed"
