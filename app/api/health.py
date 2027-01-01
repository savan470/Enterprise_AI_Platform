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


@router.get("/health")
async def health(request: Request) -> Health:
    if request.query_params:
        raise HTTPException(422)
    # This endpoint accepts zero bytes, including chunked requests.
    if request.headers.get("content-length", "0") != "0":
        raise HTTPException(413)
    async for chunk in request.stream():
        if chunk:
            raise HTTPException(413)
    if not await run_in_threadpool(request.app.state.db.ready):
        raise HTTPException(503)
    settings = request.app.state.settings
    return Health(
        status="degraded", db="ready", models="unavailable", index="unavailable",
        llm="configured" if settings.gemini_api_key and settings.gemini_model else "unavailable",
    )
