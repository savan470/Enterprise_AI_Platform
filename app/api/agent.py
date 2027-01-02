from contextlib import suppress
from typing import Literal
from uuid import UUID

from anyio import CancelScope
from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
import psycopg
from pydantic import Field, RootModel, field_validator

from app.agent.approval import actions, decide, expire
from app.agent.controller import events
from app.agent.store import Run, owned
from app.agent.tools import sanitize, check_secrets
from app.api.health import require_empty_body
from app.api.predict import read_operator_json, read_role_json
from app.api.stream import heartbeat
from app.llm.document import Strict

router = APIRouter(prefix="/agent")


class Start(Strict):
    goal: str = Field(min_length=1, max_length=1500)
    session_id: UUID | None = None
    guard = field_validator("goal")(sanitize)


class Resume(Strict):
    run_id: UUID


class Command(RootModel[Start | Resume]):
    pass


class Decision(Strict):
    decision: Literal["approve","reject"]
    comment: str | None = Field(default=None,max_length=240)

    @field_validator("comment")
    @classmethod
    def safe(cls,value):
        return sanitize(value) if value else None


class AgentResponse(StreamingResponse):
    def __init__(self,request,run):
        self.run = run
        super().__init__(heartbeat(events(request,run)),media_type="text/event-stream",
                         headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})

    async def __call__(self,scope,receive,send):
        try:
            await super().__call__(scope,receive,send)
        finally:
            with CancelScope(shield=True), suppress(psycopg.Error):
                await self.body_iterator.aclose()
                await run_in_threadpool(self.run.finish,"failed","Stream interrupted")


async def storage(request, operation, *args):
    try:
        return await run_in_threadpool(operation,*args)
    except HTTPException as exc:
        request.state.conflict = exc.status_code == 409
        raise
    except Exception:
        raise HTTPException(503) from None


@router.post("/run")
async def start(request: Request):
    body = (await read_operator_json(request, Command, 20000)).root
    if isinstance(body,Start):
        check_secrets(request.app.state.settings,body.goal)
    run = Run(request,getattr(body,"run_id",None))
    request.state.model_version = request.app.state.settings.gemini_model
    await storage(request,run.start,getattr(body,"goal",None),getattr(body,"session_id",None))
    return AgentResponse(request,run)


@router.post("/approve/{action_id}")
async def approve(request: Request,action_id: UUID):
    body = await read_role_json(request,Decision,4096,"reviewer")
    if body.comment:
        check_secrets(request.app.state.settings,body.comment)
    result = await storage(request,decide,request,action_id,body)
    request.state.approval_audited = True
    return result


@router.get("/actions")
async def queue(request: Request,state: Literal["pending","approved","rejected","expired"]="pending"):
    if request.state.actor != "reviewer":
        raise HTTPException(403)
    await require_empty_body(request)
    if set(request.query_params)-{"state"} or len(request.query_params.getlist("state")) > 1:
        raise HTTPException(422)
    return await storage(request,actions,request,state)


def snapshot(request,rid):
    run = Run(request,rid)
    with run.db.connect() as conn:
        owned(conn,rid,run.actor)
        expire(conn,request,rid)
    return run.snapshot()


@router.get("/runs/{run_id}")
async def inspect_run(request: Request,run_id: UUID):
    if request.state.actor != "operator":
        raise HTTPException(403)
    await require_empty_body(request)
    if request.query_params:
        raise HTTPException(422)
    return await storage(request,snapshot,request,run_id)
