import asyncio
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, field_validator
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException
from python_multipart.exceptions import MultipartParseError

from app.api.document import PDF_LIMIT, multipart
from app.api.health import require_empty_body
from app.api.predict import read_operator_json
from app.api.stream import ChatResponse, Turn
from app.llm.document import Strict
from app.rag.chat import safe_input, retrieve

router = APIRouter()


class Receipt(BaseModel):
    document_id: UUID
    chunks: int
    generation: str
    duplicate: bool


def operator(request):
    if request.state.actor != "operator":
        raise HTTPException(403)


@router.post("/documents/ingest", status_code=201)
async def ingest(request: Request, response: Response) -> Receipt:
    operator(request)
    if request.query_params:
        raise HTTPException(422)
    if request.headers.get("content-type", "").split(";")[0].strip().lower() != "multipart/form-data":
        raise HTTPException(415)
    try:
        form = await multipart(request)
        try:
            if set(form) != {"file","section","date"} or not isinstance(form["file"], UploadFile):
                raise HTTPException(422)
            file = form["file"]
            payload = await file.read(PDF_LIMIT+1)
            info = (file.filename or "", payload, form["section"], form["date"], file.content_type)
        finally:
            await form.close()
    except (TypeError, ValueError, MultiPartException, MultipartParseError):
        raise HTTPException(422) from None
    try:
        receipt = await run_in_threadpool(request.app.state.index.ingest, *info)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503) from None
    if receipt["duplicate"]:
        response.status_code = 200
    return Receipt(**receipt)


class Search(Strict):
    query: str = Field(min_length=1, max_length=1000)
    k: int = Field(default=4, ge=1, le=10)
    mode: Literal["hybrid","vector"] = "hybrid"
    hyde: bool = False
    normalize = field_validator("query")(safe_input)


class Chat(Strict):
    session_id: UUID | None = None
    message: str = Field(min_length=1, max_length=2000)
    hyde: bool = False
    normalize = field_validator("message")(safe_input)


class Hit(BaseModel):
    chunk_id: UUID
    filename: str
    page: int
    section: str
    date: str
    text: str
    score: float
    rrf: float | None


class Results(BaseModel):
    hits: list[Hit]
    ranking: Literal["vector","rrf","cross_encoder"]
    degraded: bool


@router.post("/search")
async def search(request: Request) -> Results:
    data = await read_operator_json(request, Search, 16000)
    if data.hyde and data.mode == "hybrid":
        retry = request.app.state.limits.check_generation(request.state.actor)
        if retry:
            raise HTTPException(429)
    _, result = await retrieve(request, data.query, k=data.k, mode=data.mode, hyde=data.hyde)
    return Results(**result)


@router.post("/chat")
async def chat(request: Request):
    data = await read_operator_json(request, Chat, 32000)
    sid = data.session_id or uuid4()
    store = request.app.state.conversations
    request.state.model_version = request.app.state.settings.gemini_model
    try:
        store.acquire(sid)
    except HTTPException:
        request.state.conflict = True
        raise
    try:
        memory = await run_in_threadpool(store.begin, sid, request.state.actor,
                                         data.session_id is None, data.message)
        return ChatResponse(Turn(request, sid, data.message, data.hyde, memory))
    except (Exception, asyncio.CancelledError) as exc:
        store.release(sid)
        if isinstance(exc, (HTTPException, asyncio.CancelledError)):
            raise
        raise HTTPException(503) from None


@router.get("/sessions/{session_id}/messages")
async def messages(request: Request, session_id: UUID, limit: int = 20):
    operator(request)
    await require_empty_body(request)
    if not 1 <= limit <= 100 or set(request.query_params) - {"limit"} or len(
            request.query_params.getlist("limit")) > 1:
        raise HTTPException(422)
    try:
        history = await run_in_threadpool(request.app.state.conversations.history,
                                          session_id, request.state.actor, limit)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503) from None
    return {"messages":history}
