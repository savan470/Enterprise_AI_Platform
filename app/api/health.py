from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

router = APIRouter()


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    db: Literal["ready"]
    models: Literal["ready", "unavailable"]
    index: Literal["ready", "unavailable"]
    llm: Literal["configured", "unavailable"]


async def require_empty_body(request: Request):
    if request.headers.get("content-length", "0") != "0":
        raise HTTPException(413)
    async for chunk in request.stream():
        if chunk:
            raise HTTPException(413)


@router.get("/health")
async def health(request: Request) -> Health:
    if request.query_params:
        raise HTTPException(422)
    await require_empty_body(request)
    if not await run_in_threadpool(request.app.state.db.ready):
        raise HTTPException(503)
    settings = request.app.state.settings
    indexed = bool(request.app.state.index.generation)
    loaded = len(request.app.state.registry.loaded) == 3
    configured = bool(settings.gemini_api_key and settings.gemini_model)
    ready = indexed and loaded and configured and request.app.state.tickets.ready
    return Health(
        status="ok" if ready else "degraded", db="ready",
        index="ready" if indexed else "unavailable",
        models="ready" if loaded else "unavailable",
        llm="configured" if configured else "unavailable",
    )
