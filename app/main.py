import json
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from time import monotonic
from pathlib import Path
from uuid import uuid4

import psycopg
from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from app.api.analytics import router as analytics_router
from app.api.agent import router as agent_router
from app.agent.store import recover
from app.api.document import router as document_router
from app.api.errors import failure
from app.api.health import router
from app.api.knowledge import router as knowledge_router
from app.api.predict import router as predict_router
from app.api.ticket import router as ticket_router
from app.config import Settings
from app.db import Database
from app.llm.service import GenerationService
from app.ml.registry import ROOT, Registry
from app.nlp.service import TicketService
from app.rag.index import Index
from app.rag.memory import Conversations
from app.security import RateLimits, authenticate

logger = logging.getLogger("yoho.audit")
FRONTEND = Path(__file__).resolve().parents[1] / "frontend"


def create_app(settings: Settings | None = None, *, database=None, clock=monotonic, model_root=ROOT):
    @asynccontextmanager
    async def lifespan(app):
        try:
            config = settings or Settings()
        except ValueError:
            raise RuntimeError("Invalid local service configuration") from None
        app.state.settings = config
        app.state.db = database or Database(config.database_url)
        app.state.limits = RateLimits(clock)
        app.state.registry = await run_in_threadpool(Registry, model_root)
        app.state.tickets = await run_in_threadpool(TicketService, model_root.parent / "nlp")
        app.state.generation = GenerationService(config, app.state.db)
        app.state.conversations = Conversations(app.state.db)
        app.state.index = Index(model_root.parent / "knowledge", app.state.db,
                                threshold=config.rag_min_logit)
        try:
            await run_in_threadpool(app.state.index.open)
        except Exception:
            logger.warning("Knowledge index unavailable or already owned")
        if not await run_in_threadpool(app.state.db.ready):
            logger.warning("Database unavailable or migrations pending at startup")
        elif app.state.index.client and isinstance(app.state.db, Database):
            try:
                await run_in_threadpool(recover,app.state.db)
            except psycopg.Error:
                logger.warning("Run recovery unavailable")
        # Uvicorn's default access log includes untrusted query strings.
        access = logging.getLogger("uvicorn.access")
        previous = access.disabled
        access.disabled = True
        try:
            yield
        finally:
            access.disabled = previous
            await run_in_threadpool(app.state.index.close)
            await app.state.generation.close()

    app = FastAPI(lifespan=lifespan, openapi_url=None, redirect_slashes=False)
    app.include_router(router)
    app.include_router(analytics_router)
    app.include_router(predict_router)
    app.include_router(ticket_router)
    app.include_router(document_router)
    app.include_router(knowledge_router)
    app.include_router(agent_router)

    @app.get("/", include_in_schema=False)
    async def dashboard():
        return FileResponse(FRONTEND / "index.html")

    app.mount("/static", StaticFiles(directory=FRONTEND), name="dashboard_assets")

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        return failure(request, exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        return failure(request, 422)

    @app.middleware("http")
    async def protect(request: Request, call_next):
        request_id = request.state.request_id = uuid4()
        path = request.scope["path"]
        if request.method in ("GET","HEAD") and (path == "/" or path.startswith("/static/")):
            response = await call_next(request)
            response.headers.update({
                "Cache-Control": "no-store",
                "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; "
                    "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
            })
            return response
        started = monotonic()
        actor = authenticate(request.headers.getlist("x-api-key"), app.state.settings)
        request.state.actor = actor
        address = request.client.host if request.client else "unknown"
        generation = (actor == "operator" and request.method == "POST"
                      and request.scope["path"] in {"/analyze/document","/chat","/agent/run"})
        retry = app.state.limits.check(actor or "ip:" + address, generation=generation)
        if retry:
            response = failure(request, 429, retry)
        elif not actor:
            response = failure(request, 401)
        else:
            try:
                response = await call_next(request)
            except Exception:
                response = failure(request, 500)

        # Use only registered operation names. Paths, query strings, bodies,
        # credentials and exception messages must never reach the audit trail.
        event = getattr(request.scope.get("route"), "name", "http")
        if request.scope["path"] in {"/health", "/analytics", "/analyze/document", "/predict/churn",
                                    "/documents/ingest", "/search", "/chat",
                                    "/predict/revenue", "/predict/segment", "/predict/ticket"}:
            event = request.scope["path"][1:]
        outcome = "allowed" if response.status_code < 400 else "denied"
        details = {
            "status": response.status_code,
            "failure_code": getattr(request.state, "failure_code", None),
            "latency_ms": round((monotonic() - started) * 1000, 2),
            "model_version": getattr(request.state, "model_version", None), "spent_usd": 0,
        }
        if hasattr(request.state, "input_estimate"):
            details["estimated_input_tokens"] = request.state.input_estimate
        try:
            if not getattr(request.state,"approval_audited",False):
                await run_in_threadpool(
                    app.state.db.audit, request_id, actor or "anonymous", event, outcome, details
                )
        except (psycopg.Error, ValueError):
            if response.status_code < 400:
                response = failure(request, 503)
                outcome = "denied"
                details.update(status=503, failure_code=request.state.failure_code)
            logger.warning(json.dumps({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "request_id": str(request_id), "actor": actor or "anonymous",
                "event": event, "outcome": outcome, "audit_persisted": False, **details,
            }))
        response.headers["X-Request-ID"] = str(request_id)
        if response.headers.get("content-type","").startswith("text/event-stream"):
            response.headers["Cache-Control"] = "no-cache, no-store"
        else:
            response.headers["Cache-Control"] = "no-store"
        return response

    return app


app = create_app()
