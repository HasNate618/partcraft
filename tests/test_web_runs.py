import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from partcraft.web.app import Settings, create_app
from partcraft.web.artifacts import sanitize_receipt
from partcraft.web.model import ModelError

CUBE_PROGRAM = "import cadquery as cq\nresult = cq.Workplane('XY').box(20, 20, 20)"


def _build_call(program=CUBE_PROGRAM):
    return {
        "id": "call-build",
        "name": "build",
        "arguments": json.dumps({"program": program}),
    }


class FakeModel:
    """A CAD-agent client: builds the cube on turn one, summarises after the tool result."""

    def health(self):
        return True

    def chat_stream(self, messages, tools=None):
        if messages and messages[-1].get("role") == "tool":
            yield {"type": "final", "content": "Built the cube.", "tool_calls": []}
        else:
            yield {"type": "final", "content": "", "tool_calls": [_build_call()]}


class ConfigurableFakeModel(FakeModel):
    def __init__(self, **config):
        self.config = config

    def list_models(self):
        return ["alpha", self.config["model"]]


class StreamingFakeModel(FakeModel):
    def chat_stream(self, messages, tools=None):
        if messages and messages[-1].get("role") == "tool":
            yield {"type": "final", "content": "Built the cube.", "tool_calls": []}
            return
        yield {"type": "delta", "content": "```python\n"}
        yield {"type": "delta", "content": "import cadquery as cq\n"}
        yield {"type": "delta", "content": "result = cq.Workplane('XY').box(20, 20, 20)\n```"}
        yield {"type": "final", "content": "", "tool_calls": [_build_call()]}

    def name_session(self, messages):
        return "20 mm cube"


class BlockingNameModel(StreamingFakeModel):
    def __init__(self):
        self.naming_started = threading.Event()
        self.release_naming = threading.Event()

    def name_session(self, messages):
        self.naming_started.set()
        assert self.release_naming.wait(timeout=10)
        return "20 mm cube"


class BlockingModel(FakeModel):
    def __init__(self):
        self.started = threading.Event()
        self.release = threading.Event()

    def chat_stream(self, messages, tools=None):
        self.started.set()
        assert self.release.wait(timeout=10)
        yield from super().chat_stream(messages, tools=tools)


class FailingModel:
    def health(self):
        return True

    def chat_stream(self, messages, tools=None):
        raise ModelError("model_unavailable", "offline")
        yield  # pragma: no cover


def wait_for_completion(client, run_id):
    for _ in range(200):
        response = client.get(f"/api/runs/{run_id}")
        assert response.status_code == 200
        payload = response.json()
        # The receipt is written after the status flips, so returning on status alone handed back
        # a payload with receipt=None about once in a full suite run.
        if payload["status"] in {"completed", "failed"} and payload.get("receipt"):
            return payload
        time.sleep(0.05)
    raise AssertionError("run did not finish")


def event_payloads(client, run_id):
    response = client.get(f"/api/runs/{run_id}/events")
    assert response.status_code == 200
    return [
        json.loads(line.removeprefix("data: "))
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]


def event_stages(client, run_id):
    return [event["stage"] for event in event_payloads(client, run_id)]


def test_dashboard_is_served_without_cache(tmp_path):
    app = create_app(results_dir=tmp_path, model_client=FakeModel())
    with TestClient(app) as client:
        for path in ("/", "/dashboard.js"):
            response = client.get(path)
            assert response.status_code == 200
            assert "no-store" in response.headers["cache-control"]


def test_model_identity_defaults(tmp_path, monkeypatch):
    monkeypatch.delenv("PARTCRAFT_MODEL", raising=False)
    monkeypatch.delenv("PARTCRAFT_MODEL_LABEL", raising=False)

    settings = Settings.from_env()
    assert settings.model == "qwen3.5-4b-cad"
    assert settings.model_label == "Qwen3.5 4B CAD"

    app = create_app(results_dir=tmp_path, model_client=FakeModel())
    assert app.title == "PartCraft"
    with TestClient(app) as client:
        health = client.get("/api/health").json()
    assert health["model"] == "qwen3.5-4b-cad"
    assert health["model_label"] == "Qwen3.5 4B CAD"


def test_runtime_model_settings_persist_without_api_key(tmp_path, monkeypatch):
    created = []

    def factory(**config):
        client = ConfigurableFakeModel(**config)
        created.append(client)
        return client

    monkeypatch.setattr("partcraft.web.app.OpenAIModelClient", factory)
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://old.test/v1",
        model="old-model",
        model_api_key="initial-secret",
    )
    with TestClient(app) as client:
        response = client.post(
            "/api/settings",
            json={
                "base_url": "http://new.test/v1",
                "model": "new-model",
                "api_key": "new-secret",
            },
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["model_base_url"] == "http://new.test/v1"
        assert payload["model"] == "new-model"
        assert payload["api_key_configured"] is True
        assert "new-secret" not in response.text
        assert created[-1].config["api_key"] == "new-secret"
        health = client.get("/api/health").json()
        assert health["model"] == "new-model"
        assert health["model_label"] == "new-model"
        assert "new-secret" not in json.dumps(health)

        preserved = client.post(
            "/api/settings",
            json={"base_url": "http://new.test/v1", "model": "new-model"},
        )
        assert preserved.status_code == 200
        assert created[-1].config["api_key"] == "new-secret"
        cleared = client.post(
            "/api/settings",
            json={
                "base_url": "http://new.test/v1",
                "model": "new-model",
                "api_key": "",
            },
        )
        assert cleared.status_code == 200
        assert cleared.json()["api_key_configured"] is False
        assert created[-1].config["api_key"] is None

    stored = (tmp_path / "dashboard-settings.json").read_text(encoding="utf-8")
    assert "new.test" in stored and "new-model" in stored
    assert "secret" not in stored

    restarted = create_app(results_dir=tmp_path)
    with TestClient(restarted) as client:
        payload = client.get("/api/settings").json()
        assert payload["model_base_url"] == "http://new.test/v1"
        assert payload["model"] == "new-model"
        assert payload["api_key_configured"] is False


def test_model_listing_uses_current_or_draft_settings(tmp_path, monkeypatch):
    created = []

    def factory(**config):
        client = ConfigurableFakeModel(**config)
        created.append(client)
        return client

    monkeypatch.setattr("partcraft.web.app.OpenAIModelClient", factory)
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="current",
        model_api_key="current-secret",
    )
    with TestClient(app) as client:
        assert client.get("/api/models").json() == {"models": ["alpha", "current"]}
        response = client.post(
            "/api/models",
            json={
                "base_url": "http://draft.test/v1",
                "model": "draft",
                "api_key": "draft-secret",
            },
        )
        assert response.status_code == 200
        assert response.json() == {"models": ["alpha", "draft"]}
        assert created[-1].config["base_url"] == "http://draft.test/v1"
        assert created[-1].config["api_key"] == "draft-secret"
        settings = client.get("/api/settings").json()
        assert settings["model"] == "current"
        assert "draft-secret" not in json.dumps(settings)


@pytest.mark.parametrize(
    "payload",
    [
        {"base_url": "file:///tmp/models", "model": "x"},
        {"base_url": "http://user:pass@model.test/v1", "model": "x"},
        {"base_url": "http://model.test/v1?key=secret", "model": "x"},
        {"base_url": "http://model.test/v1", "model": ""},
    ],
)
def test_model_settings_reject_invalid_values(tmp_path, payload):
    app = create_app(results_dir=tmp_path, model_client=FakeModel())
    with TestClient(app) as client:
        assert client.post("/api/settings", json=payload).status_code == 422


def test_model_settings_reject_changes_during_active_run(tmp_path):
    model = BlockingModel()
    app = create_app(results_dir=tmp_path, model_client=model)
    with TestClient(app) as client:
        run_id = client.post(
            "/api/runs",
            json={"messages": [{"role": "user", "content": "make a cube"}]},
        ).json()["run_id"]
        assert model.started.wait(timeout=5)
        try:
            response = client.post(
                "/api/settings",
                json={"base_url": "http://new.test/v1", "model": "new-model"},
            )
            assert response.status_code == 409
        finally:
            model.release.set()
        assert wait_for_completion(client, run_id)["status"] == "completed"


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
        assert event_payloads(client, run_id)[-1]["terminal"] is True

        listed = client.get("/api/runs").json()["runs"]
        assert listed[0]["run_id"] == run_id


def test_streaming_model_publishes_deltas_and_names_session(tmp_path):
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=StreamingFakeModel(),
    )
    with TestClient(app) as client:
        run_id = client.post(
            "/api/runs",
            json={"messages": [{"role": "user", "content": "make a cube"}]},
        ).json()["run_id"]
        payload = wait_for_completion(client, run_id)
        assert payload["status"] == "completed"
        events = event_payloads(client, run_id)
        deltas = [event for event in events if event["stage"] == "delta"]
        assert "".join(event["message"] for event in deltas) == (
            "```python\nimport cadquery as cq\n"
            "result = cq.Workplane('XY').box(20, 20, 20)\n```"
        )
        assert all(event["terminal"] is False for event in deltas)
        assert events[-1]["stage"] == "completed"
        assert events[-1]["terminal"] is True
        for _ in range(100):
            listed = client.get("/api/runs").json()["runs"][0]
            if listed["title"] == "20 mm cube":
                break
            time.sleep(0.02)
        assert listed["title"] == "20 mm cube"
        assert payload["receipt"]["metadata"]["title"] == "20 mm cube"


def test_session_naming_does_not_block_generation(tmp_path):
    model = BlockingNameModel()
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=model,
    )
    with TestClient(app) as client:
        try:
            run_id = client.post(
                "/api/runs",
                json={"messages": [{"role": "user", "content": "make a cube"}]},
            ).json()["run_id"]
            assert model.naming_started.wait(timeout=5)
            payload = wait_for_completion(client, run_id)
            assert payload["status"] == "completed"
        finally:
            model.release_naming.set()
        for _ in range(100):
            listed = client.get("/api/runs").json()["runs"][0]
            if listed["title"] == "20 mm cube":
                break
            time.sleep(0.02)
        assert listed["title"] == "20 mm cube"


def test_initial_slice_persists_geometry_before_managed_slicing(tmp_path, monkeypatch):
    def fake_judge(stl_path, dfam, output_gcode):
        output_gcode.write_text("; managed initial slice\nG1 X10 Y10 E1\n", encoding="utf-8")
        return {
            "print_ready": True,
            "hard_warnings": [],
            "gcode_bytes": output_gcode.stat().st_size,
        }

    monkeypatch.setattr("partcraft.pipeline.judge_print", fake_judge)
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=FakeModel(),
    )
    with TestClient(app) as client:
        run_id = client.post(
            "/api/runs",
            json={"messages": [{"role": "user", "content": "20 mm cube"}], "slice": True},
        ).json()["run_id"]
        payload = wait_for_completion(client, run_id)

        assert payload["status"] == "completed"
        assert payload["receipt"]["execution"]["measurement"]["bbox_mm"]["x"] == 20
        assert payload["receipt"]["execution"]["dfam"]["dfam_pass"] is True
        assert payload["receipt"]["print_verdict"]["print_ready"] is True
        assert (tmp_path / "runs" / run_id / "part.gcode").is_file()
        events = event_payloads(client, run_id)
        assert [event["stage"] for event in events] == [
            "queued",
            "generating",
            "delta",
            "tool",
            "executing",
            "tool_result",
            "completed",
            "slicing",
            "completed",
        ]
        assert events[6]["terminal"] is False
        assert events[8]["terminal"] is True


def test_initial_slice_stream_stays_open_and_status_stays_slicing(tmp_path, monkeypatch):
    slicing_started = threading.Event()
    release_slicing = threading.Event()

    def block_slice(results_dir, run_id):
        slicing_started.set()
        assert release_slicing.wait(timeout=10)

    monkeypatch.setattr("partcraft.web.runs.slice_existing_run", block_slice)
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=FakeModel(),
    )
    with TestClient(app) as client:
        try:
            run_id = client.post(
                "/api/runs",
                json={"messages": [{"role": "user", "content": "20 mm cube"}], "slice": True},
            ).json()["run_id"]
            assert slicing_started.wait(timeout=5)

            detail = client.get(f"/api/runs/{run_id}").json()
            listed = next(
                run for run in client.get("/api/runs").json()["runs"] if run["run_id"] == run_id
            )
            assert detail["status"] == "slicing"
            assert listed["status"] == "slicing"

            observed = []
            with client.stream("GET", f"/api/runs/{run_id}/events") as response:
                assert response.status_code == 200
                lines = response.iter_lines()
                for line in lines:
                    if line.startswith("data: "):
                        observed.append(json.loads(line.removeprefix("data: ")))
                        if observed[-1]["stage"] == "slicing":
                            break

                assert [event["stage"] for event in observed] == [
                    "queued",
                    "generating",
                    "delta",
                    "tool",
                    "executing",
                    "tool_result",
                    "completed",
                    "slicing",
                ]
                assert observed[6]["terminal"] is False
                assert client.get(f"/api/runs/{run_id}").json()["status"] == "slicing"

                release_slicing.set()
                for line in lines:
                    if line.startswith("data: "):
                        observed.append(json.loads(line.removeprefix("data: ")))

            assert [event["stage"] for event in observed] == [
                "queued",
                "generating",
                "delta",
                "tool",
                "executing",
                "tool_result",
                "completed",
                "slicing",
                "completed",
            ]
            assert observed[-1]["terminal"] is True
            assert wait_for_completion(client, run_id)["status"] == "completed"
        finally:
            release_slicing.set()


@pytest.mark.parametrize(
    "error",
    [
        ValueError("slicing blocked: missing STL or DfAM evidence"),
        RuntimeError("slicer unavailable"),
    ],
    ids=["blocked", "slicer-exception"],
)
def test_initial_slice_failure_preserves_successful_geometry_receipt(tmp_path, monkeypatch, error):
    geometry_receipt = None

    def fail_slice(results_dir, run_id):
        nonlocal geometry_receipt
        receipt_path = results_dir / "runs" / run_id / "receipt.json"
        geometry_receipt = receipt_path.read_bytes()
        receipt = json.loads(geometry_receipt)
        assert receipt["execution"]["ok"] is True
        assert receipt["execution"]["measurement"] is not None
        assert receipt["execution"]["dfam"] is not None
        assert receipt["print_verdict"] is None
        raise error

    monkeypatch.setattr("partcraft.web.runs.slice_existing_run", fail_slice)
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=FakeModel(),
    )
    with TestClient(app) as client:
        run_id = client.post(
            "/api/runs",
            json={"messages": [{"role": "user", "content": "20 mm cube"}], "slice": True},
        ).json()["run_id"]
        payload = wait_for_completion(client, run_id)
        receipt_path = tmp_path / "runs" / run_id / "receipt.json"

        assert payload["status"] == "completed"
        assert payload["receipt"]["execution"]["ok"] is True
        assert payload["receipt"]["execution"]["measurement"]["bbox_mm"]["x"] == 20
        assert payload["receipt"]["execution"]["dfam"]["dfam_pass"] is True
        assert payload["receipt"]["print_verdict"] is None
        assert receipt_path.read_bytes() == geometry_receipt
        events = event_payloads(client, run_id)
        assert [event["stage"] for event in events[-3:]] == ["completed", "slicing", "failed"]
        assert events[-3]["terminal"] is False
        assert events[-1]["terminal"] is True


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


@pytest.mark.parametrize("missing", ["stl", "dfam"])
def test_slice_endpoint_rejects_missing_evidence_without_event(tmp_path, missing):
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
        if missing == "stl":
            receipt["execution"]["stl_path"] = str(receipt_path.parent / "missing.stl")
        else:
            receipt["execution"]["dfam"] = None
        receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
        last_event_id = client.get(f"/api/runs/{run_id}").json()["last_event_id"]

        response = client.post(f"/api/runs/{run_id}/slice")

        assert response.status_code == 409
        assert client.get(f"/api/runs/{run_id}").json()["last_event_id"] == last_event_id
        assert "slicing" not in event_stages(client, run_id)
        assert app.state.manager._get_status(run_id) != "slicing"


def test_slice_endpoint_uses_existing_run(tmp_path, monkeypatch):
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=FakeModel(),
    )
    monkeypatch.setattr(
        "partcraft.web.runs.slice_existing_run",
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


@pytest.mark.parametrize(
    ("name", "media_type", "contents"),
    [
        ("part.step", "application/step", b"ISO-10303-21; fixture"),
        ("part.stl", "model/stl", b"solid fixture\nendsolid fixture\n"),
        ("part.svg", "image/svg+xml", b"<svg xmlns='http://www.w3.org/2000/svg'></svg>"),
        ("part.gcode", "text/plain", b"; fixture G-code\nG1 X10 Y10 E1\n"),
    ],
)
def test_geometry_artifacts_are_served_inline(tmp_path, name, media_type, contents):
    run_id = "9" * 32
    run_dir = tmp_path / "runs" / run_id
    run_dir.mkdir(parents=True)
    (run_dir / name).write_bytes(contents)
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=FakeModel(),
    )
    with TestClient(app) as client:
        response = client.get(f"/api/runs/{run_id}/artifacts/{name}")

        assert response.status_code == 200
        assert response.content == contents
        assert response.headers["content-type"].startswith(media_type)
        assert "content-disposition" not in response.headers


def test_run_summaries_include_only_existing_allowlisted_artifacts(tmp_path):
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
        listed = client.get("/api/runs").json()["runs"]
        assert listed[0]["artifacts"] == {
            "part.step": f"/api/runs/{run_id}/artifacts/part.step",
            "part.stl": f"/api/runs/{run_id}/artifacts/part.stl",
            "part.png": f"/api/runs/{run_id}/artifacts/part.png",
            "part.svg": f"/api/runs/{run_id}/artifacts/part.svg",
            "receipt.json": f"/api/runs/{run_id}/artifacts/receipt.json",
        }

        run_dir = tmp_path / "runs" / run_id
        (run_dir / "part.gcode").write_text("; fixture G-code\n", encoding="utf-8")
        (run_dir / "notes.txt").write_text("not allowlisted", encoding="utf-8")
        listed = client.get("/api/runs").json()["runs"]
        assert listed[0]["artifacts"]["part.gcode"] == (
            f"/api/runs/{run_id}/artifacts/part.gcode"
        )
        assert "notes.txt" not in listed[0]["artifacts"]


def test_events_accept_initial_cursor_after_generation_terminal(tmp_path, monkeypatch):
    slicing_started = threading.Event()
    release_slicing = threading.Event()

    def block_slice(results_dir, run_id):
        slicing_started.set()
        assert release_slicing.wait(timeout=10)

    monkeypatch.setattr("partcraft.web.runs.slice_existing_run", block_slice)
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


@pytest.mark.parametrize("relative", [False, True], ids=["absolute", "relative"])
def test_receipt_artifact_is_sanitized(tmp_path, monkeypatch, relative):
    monkeypatch.chdir(tmp_path)
    results_dir = Path("results") if relative else tmp_path
    configured_root = str(results_dir)
    resolved_root = str(results_dir.resolve())
    app = create_app(
        results_dir=results_dir,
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
        receipt_path = results_dir / "runs" / run_id / "receipt.json"
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        receipt["print_verdict"] = {
            "slicer": {
                "stdout": f"Saving G-code to {configured_root}/runs/{run_id}/part.gcode",
                "stderr": f"Read STL from {resolved_root}/runs/{run_id}/part.stl",
            }
        }
        receipt_path.write_text(json.dumps(receipt), encoding="utf-8")

        response = client.get(f"/api/runs/{run_id}/artifacts/receipt.json")

        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/json")
        assert "content-disposition" not in response.headers
        assert f"{configured_root}/runs/" not in response.text
        assert f"{resolved_root}/runs/" not in response.text
        payload = response.json()
        assert payload["execution"]["step_path"] == (
            f"/api/runs/{run_id}/artifacts/part.step"
        )
        assert payload["execution"]["stl_path"] == (
            f"/api/runs/{run_id}/artifacts/part.stl"
        )
        assert payload["execution"]["render_path"] == (
            f"/api/runs/{run_id}/artifacts/part.png"
        )
        assert payload["attempts"][0]["step_path"] == (
            f"/api/runs/{run_id}/artifacts/part.step"
        )
        assert payload["print_verdict"]["slicer"]["stdout"] == (
            f"Saving G-code to [partcraft-results]/runs/{run_id}/part.gcode"
        )
        assert payload["print_verdict"]["slicer"]["stderr"] == (
            f"Read STL from [partcraft-results]/runs/{run_id}/part.stl"
        )
        assert f"{configured_root}/runs/" in receipt_path.read_text(encoding="utf-8")


def test_receipt_sanitization_guards_dot_results_path(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    receipt = {
        "print_verdict": {
            "slicer": {
                "stdout": "scale 1.2 at ./runs/part.gcode",
                "stderr": f"Read STL from {tmp_path}/runs/part.stl",
            }
        }
    }

    safe = sanitize_receipt(receipt, "a" * 32, Path("."))

    assert safe["print_verdict"]["slicer"]["stdout"] == "scale 1.2 at ./runs/part.gcode"
    assert safe["print_verdict"]["slicer"]["stderr"] == (
        "Read STL from [partcraft-results]/runs/part.stl"
    )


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

    monkeypatch.setattr("partcraft.web.runs.slice_existing_run", block_slice)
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

    monkeypatch.setattr("partcraft.web.runs.slice_existing_run", fail_slice)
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
            assert listed[0]["artifacts"] == {}
        finally:
            model.release.set()
        assert wait_for_completion(client, run_id)["status"] == "completed"


def test_dashboard_chat_ui_has_thinking_panel_markdown_and_wider_chat():
    root = Path(__file__).resolve().parent.parent
    js = (root / "docs" / "design-directions" / "dashboard.js").read_text(encoding="utf-8")
    html = (root / "docs" / "design-directions" / "dashboard.html").read_text(encoding="utf-8")
    # Reasoning is diverted to its own panel instead of flooding the trace.
    assert "appendReasoning" in js
    assert "payload.stage === 'reasoning'" in js
    assert "thinking-body" in html
    # Replies render markdown; no composer hint text or context meter bar is shown.
    assert "function renderMarkdown" in js
    assert "contextMeter" not in html
    assert "updateContextMeter" not in js
    assert "Changes create a new revision" not in html
    # Chat column is the wider layout.
    assert "minmax(0, 1fr) 480px" in html


def test_new_part_clears_the_viewer_geometry():
    root = Path(__file__).resolve().parent.parent
    js = (root / "docs" / "design-directions" / "dashboard.js").read_text(encoding="utf-8")
    viewer = (root / "prototypes" / "cad-viewer" / "viewer.js").read_text(encoding="utf-8")
    # The viewer can unload its model without being disposed.
    assert "clear() {" in viewer
    # New part uses the full-session reset, geometry included.
    assert "function startNewPart()" in js
    assert "state.viewer?.clear?.()" in js
    assert "document.querySelector('.new-part').addEventListener('click', startNewPart)" in js


def test_model_settings_dialog_is_a_compact_bottom_left_panel():
    root = Path(__file__).resolve().parent.parent
    html = (root / "docs" / "design-directions" / "dashboard.html").read_text(encoding="utf-8")
    dialog_css = html[html.index(".model-dialog {") : html.index(".model-dialog::backdrop")]
    assert "position: fixed" in dialog_css
    assert "left: 16px" in dialog_css
    assert "bottom: 16px" in dialog_css
    assert "min(340px" in dialog_css


def test_chat_shows_only_streamed_thinking_without_stage_chatter():
    root = Path(__file__).resolve().parent.parent
    js = (root / "docs" / "design-directions" / "dashboard.js").read_text(encoding="utf-8")
    html = (root / "docs" / "design-directions" / "dashboard.html").read_text(encoding="utf-8")
    # Manual collapse is respected: later reasoning tokens must not force the panel open.
    assert "_userCollapsed" in js
    # Taller thinking panel, and no redundant bubble label or queued/generating trace lines.
    assert "max-height: 320px" in html
    assert "stream-stage" not in js
    assert "stream-stage" not in html


def test_model_settings_dialog_pops_without_dimming_the_page():
    root = Path(__file__).resolve().parent.parent
    html = (root / "docs" / "design-directions" / "dashboard.html").read_text(encoding="utf-8")
    assert ".model-dialog::backdrop { background: transparent; }" in html
    assert "@keyframes modelDialogPop" in html
    assert "transform-origin: bottom left" in html


def test_active_run_detail_includes_messages_for_reload_resume(tmp_path):
    model = BlockingModel()
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=model,
    )
    messages = [{"role": "user", "content": "20 mm cube"}]
    with TestClient(app) as client:
        try:
            run_id = client.post("/api/runs", json={"messages": messages}).json()["run_id"]
            assert model.started.wait(timeout=5)
            detail = client.get(f"/api/runs/{run_id}").json()
            assert detail["status"] == "generating"
            assert detail["messages"] == messages
        finally:
            model.release.set()


def test_dashboard_reattaches_to_in_flight_run_on_load():
    root = Path(__file__).resolve().parent.parent
    js = (root / "docs" / "design-directions" / "dashboard.js").read_text(encoding="utf-8")
    assert "if (activeRun) return selectRun(activeRun.run_id)" in js
    assert "subscribeToRun(runId, 0)" in js


class ThinThenBadModel:
    """Builds an executable-but-unprintable thin plate, then a broken program, then stops."""

    def __init__(self):
        self.turns = 0

    def health(self):
        return True

    def chat_stream(self, messages, tools=None):
        self.turns += 1
        if self.turns == 1:
            program = "import cadquery as cq\nresult = cq.Workplane('XY').box(20, 20, 0.4)"
        elif self.turns == 2:
            program = "import cadquery as cq\nresult = cq.Workplane('XY').notARealMethod()"
        else:
            yield {"type": "final", "content": "That is the best I could do.", "tool_calls": []}
            return
        yield {
            "type": "final",
            "content": "",
            "tool_calls": [
                {
                    "id": f"call-{self.turns}",
                    "name": "build",
                    "arguments": json.dumps({"program": program}),
                }
            ],
        }


def test_run_salvages_best_executable_build_when_last_attempt_fails(tmp_path):
    app = create_app(
        results_dir=tmp_path,
        model_base_url="http://model.test/v1",
        model="fake",
        model_client=ThinThenBadModel(),
    )
    with TestClient(app) as client:
        run_id = client.post(
            "/api/runs",
            json={"messages": [{"role": "user", "content": "make a thin plate"}]},
        ).json()["run_id"]
        payload = wait_for_completion(client, run_id)
        # The thin plate executed (valid solid) even though print checks fail and the
        # later attempt broke: the run completes with the plate instead of erroring.
        assert payload["status"] == "completed"
        assert payload["receipt"]["execution"]["ok"] is True
        assert payload["receipt"]["execution"]["measurement"]["bbox_mm"]["z"] == 0.4
        assert len(payload["receipt"]["attempts"]) == 2
        assert "box(20, 20, 0.4)" in payload["receipt"]["metadata"]["final_program"]
        assert payload["receipt"]["metadata"]["summary"] == "That is the best I could do."
        raw_events = client.get(f"/api/runs/{run_id}/events").text
        assert raw_events.count('"stage": "tool"') == 2
        assert raw_events.count('"stage": "tool_result"') == 2


def test_dashboard_shows_each_tool_call_as_a_step():
    root = Path(__file__).resolve().parent.parent
    js = (root / "docs" / "design-directions" / "dashboard.js").read_text(encoding="utf-8")
    html = (root / "docs" / "design-directions" / "dashboard.html").read_text(encoding="utf-8")
    assert "function upsertToolStep" in js
    assert "payload.stage === 'tool' || payload.stage === 'tool_result'" in js
    assert "data-tone='running'" in html
    assert "data-tone='pass'" in html


def test_chat_turn_flow_segments_thinking_and_hides_empty_bubble():
    root = Path(__file__).resolve().parent.parent
    js = (root / "docs" / "design-directions" / "dashboard.js").read_text(encoding="utf-8")
    html = (root / "docs" / "design-directions" / "dashboard.html").read_text(encoding="utf-8")
    # Each model turn gets its own thinking segment, folded when its tool call starts.
    assert "function currentThinkingPanel" in js
    assert "function finishThinkingSegment" in js
    assert "finishThinkingSegment(state.turn)" in js
    assert "turn-flow" in html
    # No glowing/pulsing dot on the thinking summary or running step.
    assert "thinkingPulse" not in html
    assert "summary::after" not in html
    # The reply bubble stays hidden while it would still be empty.
    assert ".bubble:has(> .stream-tokens:empty)" in html


def test_stored_transcript_replays_events_and_lands_real_summary():
    root = Path(__file__).resolve().parent.parent
    js = (root / "docs" / "design-directions" / "dashboard.js").read_text(encoding="utf-8")
    # Stored runs replay their persisted events instead of a canned one-line bubble.
    assert "state._replayingStored = true" in js
    assert "state.pendingFinalText = summary ||" in js
    assert "receipt.metadata?.summary" in js
    assert "subscribeToRun(receipt.run_id, 0)" in js


def test_composer_has_reasoning_selector_and_autogrow():
    root = Path(__file__).resolve().parent.parent
    html = (root / "docs" / "design-directions" / "dashboard.html").read_text(encoding="utf-8")
    js = (root / "docs" / "design-directions" / "dashboard.js").read_text(encoding="utf-8")
    assert 'id="reasoningSelect"' in html
    for level in ("off", "low", "medium", "high"):
        assert f'value="{level}"' in html
    assert "function growComposer" in js
    assert "reasoning_effort: $('reasoningSelect')?.value" in js
    assert "partcraft-reasoning-effort" in js


class TruncatedThenBuildsModel:
    """First reply is cut off mid-reasoning at the token cap; after the nudge it builds."""

    def __init__(self):
        self.prompts = []

    def health(self):
        return True

    def chat_stream(self, messages, tools=None):
        self.prompts.append((tools is not None, [dict(message) for message in messages]))
        if len(self.prompts) == 1:
            yield {"type": "reasoning", "content": "a complete design, still deliberating..."}
            yield {
                "type": "final",
                "content": "",
                "reasoning_content": "a complete design, still deliberating...",
                "tool_calls": [],
                "finish_reason": "length",
            }
            return
        if messages and messages[-1].get("role") == "tool":
            yield {"type": "final", "content": "Built the cube.", "tool_calls": []}
            return
        yield {
            "type": "final",
            "content": "",
            "tool_calls": [_build_call()],
            "finish_reason": "stop",
        }


class AlwaysTruncatedModel:
    def __init__(self):
        self.prompts = []

    def health(self):
        return True

    def chat_stream(self, messages, tools=None):
        self.prompts.append((tools is not None, [dict(message) for message in messages]))
        yield {"type": "reasoning", "content": "still thinking..."}
        yield {
            "type": "final",
            "content": "",
            "reasoning_content": "still thinking...",
            "tool_calls": [],
            "finish_reason": "length",
        }


def test_truncated_turn_is_nudged_then_builds(tmp_path):
    model = TruncatedThenBuildsModel()
    with TestClient(create_app(results_dir=tmp_path, model_client=model)) as client:
        created = client.post(
            "/api/runs", json={"messages": [{"role": "user", "content": "make a 20 mm cube"}]}
        )
        assert created.status_code == 202, created.text
        run_id = created.json()["run_id"]
        payload = wait_for_completion(client, run_id)
        events = event_payloads(client, run_id)
    assert payload["status"] == "completed"
    assert payload["receipt"]["execution"]["ok"] is True
    second_prompt = model.prompts[1][1]
    assert any(
        "<tool_response>" in str(m.get("content") or "")
        and "call build now" in str(m.get("content") or "")
        for m in second_prompt
    )
    assert any(
        e.get("stage") == "retrying" and "nudging to build" in (e.get("message") or "")
        for e in events
    )


def test_always_truncated_turn_stops_after_two_nudges(tmp_path):
    model = AlwaysTruncatedModel()
    with TestClient(create_app(results_dir=tmp_path, model_client=model)) as client:
        created = client.post(
            "/api/runs", json={"messages": [{"role": "user", "content": "make a 20 mm cube"}]}
        )
        assert created.status_code == 202, created.text
        run_id = created.json()["run_id"]
        payload = wait_for_completion(client, run_id)
    assert payload["status"] == "failed"
    assert payload["receipt"]["execution"]["error"]["code"] == "no_build"
    # Initial generation + exactly two nudges, then the run ends honestly.
    # (The fourth recorded call is the tool-free closing summary attempt.)
    assert len([prompt for prompt in model.prompts if prompt[0]]) == 3
    assert len(model.prompts) == 4


def test_select_run_replay_survives_load_run_transition():
    root = Path(__file__).resolve().parent.parent
    js = (root / "docs" / "design-directions" / "dashboard.js").read_text(encoding="utf-8")
    # loadRun must not close the EventSource that renderStoredTranscript just opened
    # to replay a finished run's events, or the steps never rebuild.
    assert "function beginRunTransition(keepSource = false)" in js
    assert "if (!keepSource) closeEventSource();" in js
    assert "const keepReplay = state._replayingStored && state.activeRunId === runId;" in js
    assert "const generation = beginRunTransition(keepReplay);" in js


class EndlessReasoningModel:
    def __init__(self):
        self.started = threading.Event()

    def health(self):
        return True

    def chat_stream(self, messages, tools=None):
        self.started.set()
        while True:
            yield {"type": "reasoning", "content": "thinking... "}
            time.sleep(0.01)


def test_stop_button_endpoint_ends_run_mid_generation(tmp_path):
    model = EndlessReasoningModel()
    with TestClient(create_app(results_dir=tmp_path, model_client=model)) as client:
        created = client.post(
            "/api/runs", json={"messages": [{"role": "user", "content": "make a cube"}]}
        )
        assert created.status_code == 202, created.text
        run_id = created.json()["run_id"]
        assert model.started.wait(timeout=10)
        stopped = client.post(f"/api/runs/{run_id}/stop")
        assert stopped.status_code == 200, stopped.text
        assert stopped.json()["status"] == "stopping"
        payload = wait_for_completion(client, run_id)
        again = client.post(f"/api/runs/{run_id}/stop")
        assert again.status_code == 404
    assert payload["status"] == "failed"
    assert payload["receipt"]["execution"]["error"]["code"] == "stopped"
    assert payload["receipt"]["retry"]["tool_calls"] == 0


def test_composer_has_stop_button():
    root = Path(__file__).resolve().parent.parent
    html = (root / "docs" / "design-directions" / "dashboard.html").read_text(encoding="utf-8")
    js = (root / "docs" / "design-directions" / "dashboard.js").read_text(encoding="utf-8")
    assert 'id="stopBtn"' in html
    assert "function syncStopButton" in js
    assert "/api/runs/${runId}/stop" in js
