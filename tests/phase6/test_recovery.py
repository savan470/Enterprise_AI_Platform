import asyncio
from types import SimpleNamespace
from uuid import uuid4

import psycopg
from fastapi.testclient import TestClient
import pytest
import requests
from starlette.requests import ClientDisconnect

from app.agent import tools
from app.agent.store import Run
from app.api.agent import AgentResponse
from app.main import create_app

SEND = ("send_email",dict(recipient_alias="demo-care",subject="Follow-up",body="Call back."))


def test_disconnect_and_restart(ops):
    request=SimpleNamespace(app=ops.app,state=SimpleNamespace(actor="operator",request_id=uuid4()))
    run=Run(request,None)
    run.start("Draft a preview",None)
    async def disconnect(message):
        raise OSError
    async def check():
        with pytest.raises(ClientDisconnect):
            await AgentResponse(request,run)({"type":"http","method":"POST","path":"/agent/run",
                "asgi":{"spec_version":"2.4"}},None,disconnect)
    asyncio.run(check())
    assert run.snapshot()["state"]=="failed"
    second=Run(request,None)
    second.start("Test interruption",None)
    with TestClient(create_app(ops.settings,model_root=ops.tmp_path/"restart"/"ml")) as other:
        assert other.get("/agent/runs/"+str(second.rid),headers=ops.operator).json()["state"]=="failed"
    assert ops.effects()==(0,0)


def test_approval_refresh_expired(ops):
    a=ops.run(SEND)[-1][1]
    assert ops.sql("SELECT expires_at-created_at FROM pending_action")[0][0].total_seconds()==600
    ops.sql("UPDATE pending_action SET expires_at=now()-interval '1 minute'")
    assert ops.api.get("/agent/actions",headers=ops.reviewer).json()=={"actions":[]}
    assert ops.api.get("/agent/actions?state=expired",headers=ops.reviewer).json()["actions"][0]["state"]=="expired"
    assert ops.decide(a["action_id"]).status_code==409
    assert ops.effects()==(0,0)


def test_approval_correction_survives_pause(ops):
    a=ops.run("bad",SEND)[-1][1]
    assert ops.decide(a["action_id"]).status_code==200
    frames=ops.run("invalid again",rid=a["run_id"])
    assert frames[-1][1]["status"]=="failed"
    assert ops.inspect(a["run_id"])["iterations"]==3
    assert ops.effects()==(1,0)


def test_approval_direct_denial_and_masked_preview(ops):
    a=ops.run(("send_email",dict(SEND[1],body="Name: Alex, hello@example.invalid")))[-1][1]
    assert "[REDACTED]" in a["payload"]["body"]
    assert "Alex" not in str(ops.sql("SELECT payload FROM pending_action"))
    assert ops.decide(a["action_id"],comment=ops.operator["x-api-key"]).status_code==422
    assert ops.effects()==(0,0)
    with pytest.raises(Exception) as denied:
        from app.agent.approval import resolve
        req=SimpleNamespace(app=ops.app,state=SimpleNamespace(actor="reviewer",request_id=uuid4()),
                            headers=SimpleNamespace(getlist=lambda k:[ops.operator["x-api-key"]]))
        with ops.state.db.connect() as conn:
            resolve(conn,req,a["action_id"],"approve")
    assert denied.value.status_code==403 and ops.effects()==(0,0)


def test_timeout_empty_and_provider_failure(ops,monkeypatch):
    def slow(*args,**kw):
        raise requests.Timeout
    monkeypatch.setattr(tools,"todo_flag",slow)
    frames=ops.run(("external_fetch",{"todo_id":1}),goal="Check task 1")
    assert frames[-1][1]["status"]=="failed" and "TIMEOUT" in str(frames)
    monkeypatch.setattr(ops.state.index,"search",lambda *a,**kw:dict(hits=[],ranking="rrf",degraded=True))
    frames=ops.run(("hybrid_search",dict(query="unknown policy",k=2)))
    assert frames[-1][1]["status"]=="failed" and "NOT_FOUND" in str(frames)
    frames=ops.run(TimeoutError())
    assert frames[-1][0]=="error" and frames[-2][1]["estimated"] is True
    assert ops.effects()==(0,0)


def test_run_limits_and_db_unavailable(ops,monkeypatch):
    url="/agent/run"
    assert ops.api.post(url,headers=ops.operator,content="test").status_code==415
    assert ops.api.post(url,headers=ops.operator,json={"goal":"x"*21000}).status_code==413
    assert ops.api.post(url,headers=ops.operator,json={"goal":ops.reviewer["x-api-key"]}).status_code==422
    def unavailable():
        raise psycopg.OperationalError
    monkeypatch.setattr(ops.state.db,"connect",unavailable)
    assert ops.api.post(url,headers=ops.operator,json={"goal":"test"}).status_code==503
    assert ops.api.get("/agent/actions",headers=ops.reviewer).status_code==503
    assert ops.api.get("/agent/runs/"+str(uuid4()),headers=ops.operator).status_code==503
    assert ops.decide(str(uuid4())).status_code==503
