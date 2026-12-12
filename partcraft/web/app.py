"""FastAPI application factory for the local PartCraft dashboard."""

from __future__ import annotations

import os
import threading
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from partcraft.web.artifacts import (
    ALLOWED_ARTIFACTS,
    artifact_path,
    sanitize_receipt,
    valid_run_id,
)
from partcraft.web.chat import direct_sse_events, sse_events
from partcraft.web.events import EventBroker
from partcraft.web.model import ModelError, OpenAIModelClient
from partcraft.web.runs import ModelClient, RunManager
from partcraft.web.schemas import (
    ChatRequest,
    CreateRunRequest,
    ModelEndpointRequest,
    ModelSettingsRequest,
)
from partcraft.web.settings import load_model_settings, save_model_settings

ROOT = Path(__file__).resolve().parents[2]
DASHBOARD = ROOT / "docs" / "design-directions" / "dashboard.html"
DASHBOARD_JS = ROOT / "docs" / "design-directions" / "dashboard.js"
# The dashboard is served from disk on every request and edited in place, so a cached copy is
# always a bug report about the wrong version. Revalidate every time.
NO_STORE = {"Cache-Control": "no-store, must-revalidate"}


@dataclass(frozen=True)
class Settings:
    results_dir: Path
    model_base_url: str
    model: str
    model_label: str
    model_api_key: str | None
    model_timeout_s: float
    max_attempts: int | None
    max_concurrent_runs: int
    # Optional separate general chat model for the interview layer (spec I6). Unset by
    # default: chat then goes straight to the CAD agent loop, and the fine-tuned CAD model
    # is never asked to interview.
    chat_model_base_url: str | None = None
    chat_model: str | None = None
    chat_model_api_key: str | None = None

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            results_dir=Path(os.environ.get("PARTCRAFT_RESULTS_DIR", "results")),
            model_base_url=os.environ.get(
                "PARTCRAFT_MODEL_BASE_URL", "http://127.0.0.1:11434/v1"
            ),
            model=os.environ.get("PARTCRAFT_MODEL", "qwen3.5-4b-cad"),
            model_label=os.environ.get("PARTCRAFT_MODEL_LABEL", "Qwen3.5 4B CAD"),
            model_api_key=os.environ.get("PARTCRAFT_MODEL_API_KEY") or None,
            model_timeout_s=float(os.environ.get("PARTCRAFT_MODEL_TIMEOUT_SECONDS", "180")),
            # 0 (the default) means no tool-call budget; a positive value caps builds.
            max_attempts=int(os.environ.get("PARTCRAFT_MAX_ATTEMPTS", "0")) or None,
            max_concurrent_runs=int(os.environ.get("PARTCRAFT_MAX_CONCURRENT_RUNS", "1")),
            chat_model_base_url=os.environ.get("PARTCRAFT_CHAT_MODEL_BASE_URL") or None,
            chat_model=os.environ.get("PARTCRAFT_CHAT_MODEL") or None,
            chat_model_api_key=os.environ.get("PARTCRAFT_CHAT_MODEL_API_KEY") or None,
        )


def create_app(
    *,
    results_dir: Path | None = None,
    model_base_url: str | None = None,
    model: str | None = None,
    model_label: str | None = None,
    model_api_key: str | None = None,
    model_timeout_s: float | None = None,
    max_attempts: int | None = None,
    max_concurrent_runs: int | None = None,
    model_client: ModelClient | None = None,
    chat_model_client: object | None = None,
    chat_model_base_url: str | None = None,
    chat_model: str | None = None,
    chat_model_api_key: str | None = None,
) -> FastAPI:
    env = Settings.from_env()
    stored = load_model_settings(results_dir or env.results_dir)
    selected_base_url = (
        model_base_url
        if model_base_url is not None
        else stored.get("base_url") or env.model_base_url
    )
    selected_model = model if model is not None else stored.get("model") or env.model
    selected_label = (
        model_label
        if model_label is not None
        else selected_model
        if model is None and stored.get("model")
        else env.model_label
    )
    settings = Settings(
        results_dir=results_dir or env.results_dir,
        model_base_url=selected_base_url,
        model=selected_model,
        model_label=selected_label,
        model_api_key=model_api_key if model_api_key is not None else env.model_api_key,
        model_timeout_s=(
            model_timeout_s if model_timeout_s is not None else env.model_timeout_s
        ),
        max_attempts=max_attempts if max_attempts is not None else env.max_attempts,
        max_concurrent_runs=(
            max_concurrent_runs
            if max_concurrent_runs is not None
            else env.max_concurrent_runs
        ),
        chat_model_base_url=chat_model_base_url
        if chat_model_base_url is not None
        else env.chat_model_base_url,
        chat_model=chat_model if chat_model is not None else env.chat_model,
        chat_model_api_key=chat_model_api_key
        if chat_model_api_key is not None
        else env.chat_model_api_key,
    )

    def make_model_client(*, base_url: str, model: str, api_key: str | None):
        return OpenAIModelClient(
            base_url=base_url,
            model=model,
            api_key=api_key,
            timeout_s=settings.model_timeout_s,
        )

    client = model_client or make_model_client(
        base_url=settings.model_base_url,
        model=settings.model,
        api_key=settings.model_api_key,
    )
    chat_client = chat_model_client
    if chat_client is None and (settings.chat_model_base_url or settings.chat_model):
        chat_client = make_model_client(
            base_url=settings.chat_model_base_url or settings.model_base_url,
            model=settings.chat_model or settings.model,
            api_key=settings.chat_model_api_key,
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

    app = FastAPI(title="PartCraft", lifespan=lifespan)
    app.state.manager = manager
    app.state.chat_client = chat_client
    runtime_model = {
        "base_url": settings.model_base_url,
        "model": settings.model,
        "label": settings.model_label,
        "api_key": settings.model_api_key,
    }
    runtime_lock = threading.Lock()

    def public_model_settings() -> dict:
        return {
            "model_base_url": runtime_model["base_url"],
            "model": runtime_model["model"],
            "model_label": runtime_model["label"],
            "api_key_configured": bool(runtime_model["api_key"]),
        }

    app.mount("/prototypes", StaticFiles(directory=ROOT / "prototypes"), name="prototypes")

    @app.get("/")
    def dashboard():
        return FileResponse(DASHBOARD, headers=NO_STORE)

    @app.get("/dashboard.js")
    def dashboard_js():
        return FileResponse(DASHBOARD_JS, media_type="text/javascript", headers=NO_STORE)

    @app.get("/api/health")
    def health():
        return {
            "ok": True,
            **public_model_settings(),
            "model_available": manager.model_health(),
            "model_context_tokens": manager.model_context_tokens(),
            "results_dir": str(settings.results_dir),
        }

    @app.get("/api/settings")
    def get_model_settings():
        return public_model_settings()

    @app.post("/api/settings")
    def update_model_settings(payload: ModelSettingsRequest):
        with runtime_lock:
            if manager.has_active_runs():
                raise HTTPException(409, "finish the active run before changing model settings")
            api_key = (
                runtime_model["api_key"]
                if payload.api_key is None
                else payload.api_key or None
            )
            try:
                save_model_settings(
                    settings.results_dir,
                    base_url=payload.base_url,
                    model=payload.model,
                )
            except OSError as exc:
                raise HTTPException(500, "could not save model settings") from exc
            replacement = make_model_client(
                base_url=payload.base_url,
                model=payload.model,
                api_key=api_key,
            )
            manager.set_model_client(replacement)
            runtime_model.update(
                {
                    "base_url": payload.base_url,
                    "model": payload.model,
                    "label": payload.model,
                    "api_key": api_key,
                }
            )
            return public_model_settings()

    @app.get("/api/models")
    def list_models():
        with runtime_lock:
            model_client = manager.model_client
        try:
            return {"models": model_client.list_models()}
        except ModelError as exc:
            raise HTTPException(502, str(exc)) from exc
        except AttributeError as exc:
            raise HTTPException(503, "model listing is unavailable") from exc

    @app.post("/api/models")
    def list_draft_models(payload: ModelEndpointRequest):
        with runtime_lock:
            current_model = runtime_model["model"]
            current_key = runtime_model["api_key"]
        api_key = current_key if payload.api_key is None else payload.api_key or None
        draft = make_model_client(
            base_url=payload.base_url,
            model=payload.model or current_model,
            api_key=api_key,
        )
        try:
            return {"models": draft.list_models()}
        except ModelError as exc:
            raise HTTPException(502, str(exc)) from exc
        finally:
            close = getattr(draft, "close", None)
            if close:
                close()

    @app.post("/api/chat")
    def chat(payload: ChatRequest):
        messages = [message.model_dump() for message in payload.messages]
        if chat_client is None:
            events = direct_sse_events(
                manager=manager,
                messages=messages,
                parent_run_id=payload.parent_run_id,
                reasoning_effort=payload.reasoning_effort,
            )
        else:
            events = sse_events(
                client=chat_client,
                manager=manager,
                messages=messages,
                parent_run_id=payload.parent_run_id,
                reasoning_effort=payload.reasoning_effort,
            )
        return StreamingResponse(
            events,
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.post("/api/runs", status_code=202)
    def create_run(payload: CreateRunRequest):
        messages = [message.model_dump() for message in payload.messages]
        run_id = manager.create(
            messages=messages,
            parent_run_id=payload.parent_run_id,
            slice_part=payload.slice,
            reasoning_effort=payload.reasoning_effort,
        )
        return {"run_id": run_id, "status": "queued", "events_url": f"/api/runs/{run_id}/events"}

    @app.post("/api/runs/{run_id}/stop")
    def stop_run(run_id: str):
        if manager.request_stop(run_id):
            return {"run_id": run_id, "status": "stopping"}
        raise HTTPException(404, "run not found or already finished")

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
        return FileResponse(path, media_type=ALLOWED_ARTIFACTS[name])

    return app
