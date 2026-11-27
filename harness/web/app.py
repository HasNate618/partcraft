"""FastAPI application factory for the local Stark dashboard."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from harness.web.artifacts import (
    ALLOWED_ARTIFACTS,
    artifact_path,
    sanitize_receipt,
    valid_run_id,
)
from harness.web.events import EventBroker
from harness.web.model import OpenAIModelClient
from harness.web.runs import ModelClient, RunManager
from harness.web.schemas import CreateRunRequest

ROOT = Path(__file__).resolve().parents[2]
DASHBOARD = ROOT / "docs" / "design-directions" / "dashboard.html"
DASHBOARD_JS = ROOT / "docs" / "design-directions" / "dashboard.js"


@dataclass(frozen=True)
class Settings:
    results_dir: Path
    model_base_url: str
    model: str
    model_timeout_s: float
    max_attempts: int
    max_concurrent_runs: int

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            results_dir=Path(os.environ.get("STARK_RESULTS_DIR", "results")),
            model_base_url=os.environ.get(
                "STARK_MODEL_BASE_URL", "http://127.0.0.1:11434/v1"
            ),
            model=os.environ.get("STARK_MODEL", "inkling2-mini-fast-vl"),
            model_timeout_s=float(os.environ.get("STARK_MODEL_TIMEOUT_SECONDS", "180")),
            max_attempts=int(os.environ.get("STARK_MAX_ATTEMPTS", "3")),
            max_concurrent_runs=int(os.environ.get("STARK_MAX_CONCURRENT_RUNS", "1")),
        )


def create_app(
    *,
    results_dir: Path | None = None,
    model_base_url: str | None = None,
    model: str | None = None,
    model_timeout_s: float | None = None,
    max_attempts: int | None = None,
    max_concurrent_runs: int | None = None,
    model_client: ModelClient | None = None,
) -> FastAPI:
    env = Settings.from_env()
    settings = Settings(
        results_dir=results_dir or env.results_dir,
        model_base_url=model_base_url or env.model_base_url,
        model=model or env.model,
        model_timeout_s=model_timeout_s or env.model_timeout_s,
        max_attempts=max_attempts or env.max_attempts,
        max_concurrent_runs=max_concurrent_runs or env.max_concurrent_runs,
    )
    client = model_client or OpenAIModelClient(
        base_url=settings.model_base_url,
        model=settings.model,
        timeout_s=settings.model_timeout_s,
    )
    event_broker = EventBroker(settings.results_dir)
    manager = RunManager(
        results_dir=settings.results_dir,
        model_client=client,
        events=event_broker,
        max_attempts=settings.max_attempts,
        max_workers=settings.max_concurrent_runs,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        manager.close()

    app = FastAPI(title="Stark CAD Dashboard", lifespan=lifespan)
    app.state.manager = manager
    app.mount("/prototypes", StaticFiles(directory=ROOT / "prototypes"), name="prototypes")

    @app.get("/")
    def dashboard():
        return FileResponse(DASHBOARD)

    @app.get("/dashboard.js")
    def dashboard_js():
        return FileResponse(DASHBOARD_JS, media_type="text/javascript")

    @app.get("/api/health")
    def health():
        return {
            "ok": True,
            "model_base_url": settings.model_base_url,
            "model": settings.model,
            "model_available": manager.model_health(),
            "results_dir": str(settings.results_dir),
        }

    @app.post("/api/runs", status_code=202)
    def create_run(payload: CreateRunRequest):
        messages = [message.model_dump() for message in payload.messages]
        run_id = manager.create(
            messages=messages,
            parent_run_id=payload.parent_run_id,
            slice_part=payload.slice,
        )
        return {"run_id": run_id, "status": "queued", "events_url": f"/api/runs/{run_id}/events"}

    @app.get("/api/runs")
    def list_runs(limit: int = 20):
        return {"runs": manager.list(max(1, min(limit, 100)))}

    @app.get("/api/runs/{run_id}")
    def get_run(run_id: str):
        if not valid_run_id(run_id):
            raise HTTPException(400, "invalid run id")
        payload = manager.get(run_id)
        if payload is None:
            raise HTTPException(404, "unknown run")
        last_event_id = event_broker.latest_event_id(run_id)
        payload = {**payload, "last_event_id": last_event_id}
        if payload.get("receipt") is not None:
            payload = {
                **payload,
                "receipt": sanitize_receipt(payload["receipt"], run_id, settings.results_dir),
            }
        return payload

    @app.get("/api/runs/{run_id}/events")
    def run_events(run_id: str, request: Request):
        if not valid_run_id(run_id):
            raise HTTPException(400, "invalid run id")
        if manager.get(run_id) is None:
            raise HTTPException(404, "unknown run")
        try:
            header_cursor = max(0, int(request.headers.get("last-event-id", "0")))
        except ValueError:
            header_cursor = 0
        after = request.query_params.get("after")
        if after is None:
            initial_cursor = 0
        else:
            try:
                initial_cursor = int(after)
            except ValueError as exc:
                raise HTTPException(400, "invalid event cursor") from exc
            if initial_cursor < 0:
                raise HTTPException(400, "invalid event cursor")
        return StreamingResponse(
            manager.events(run_id, max(header_cursor, initial_cursor)),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.post("/api/runs/{run_id}/slice", status_code=202)
    def slice_run(run_id: str):
        if not valid_run_id(run_id):
            raise HTTPException(400, "invalid run id")
        try:
            last_event_id = event_broker.latest_event_id(run_id)
            manager.slice(run_id)
        except KeyError as exc:
            raise HTTPException(404, "unknown run") from exc
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        return {"run_id": run_id, "status": "slicing", "last_event_id": last_event_id}

    @app.get("/api/runs/{run_id}/artifacts/{name}")
    def get_artifact(run_id: str, name: str):
        if not valid_run_id(run_id):
            raise HTTPException(400, "invalid run id")
        path = artifact_path(settings.results_dir, run_id, name)
        if path is None:
            raise HTTPException(404, "artifact not found")
        if name == "receipt.json":
            payload = manager.get(run_id)
            if payload is None or payload.get("receipt") is None:
                raise HTTPException(404, "artifact not found")
            return sanitize_receipt(payload["receipt"], run_id, settings.results_dir)
        return FileResponse(path, media_type=ALLOWED_ARTIFACTS[name], filename=name)

    return app
