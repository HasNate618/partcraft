import time

from fastapi.testclient import TestClient

from harness.web.app import create_app
from harness.web.model import ModelError


class FakeModel:
    def health(self):
        return True

    def generate(self, messages, feedback=None):
        return "```python\nimport cadquery as cq\nresult = cq.Workplane('XY').box(20, 20, 20)\n```"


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
