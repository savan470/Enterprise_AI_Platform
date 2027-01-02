import json
from secrets import token_urlsafe
from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient
import psycopg
from psycopg.conninfo import make_conninfo
from pydantic import SecretStr
import pytest

from app.config import Settings
from app.db.migrations import apply
from app.llm import service
from app.llm.ledger import Usage
from app.llm.service import Reply
from app.main import create_app


class Planner:
    def __init__(self):
        self.queue = []
        self.calls = []

    async def generate(self,system,content,schema):
        self.calls.append(json.loads(content))
        item = self.queue.pop(0)
        if isinstance(item, Exception):
            raise item
        if isinstance(item, tuple):
            name, payload = item
            if name == "summary_report" and not payload:
                payload = {"run_id":self.calls[-1]["run_id"]}
            item = json.dumps(dict(tool=name, args_json=json.dumps(payload)))
        return Reply(item,Usage(50,20))

    async def close(self):
        pass


@pytest.fixture
def ops(settings,isolated_db,operator,tmp_path,monkeypatch):
    admin,name = isolated_db
    apply(admin.get_secret_value())
    settings.database_url = SecretStr(make_conninfo(Settings().database_url.get_secret_value(),dbname=name))
    settings.gemini_model = "gemini-3.1-flash-lite"
    settings.gemini_api_key = SecretStr(token_urlsafe())
    settings.gemini_price_version = "fixture"
    settings.gemini_free_tier_confirmed = True
    settings.gemini_input_usd_per_million = settings.gemini_output_usd_per_million = 0
    reviewer = {"x-api-key":settings.reviewer_api_key.get_secret_value()}
    monkeypatch.setattr(service,"estimate",lambda text: 100)
    app = create_app(settings,model_root=tmp_path/"ml")
    def sql(query,values=()):
        with psycopg.connect(admin.get_secret_value()) as conn:
            result = conn.execute(query,values)
            return result.fetchall() if result.description else []
    sql("""INSERT INTO customers(id,source,synthetic) VALUES
        ('telco:demo','telco',true),('retail:12347','retail',true)""")
    sql("INSERT INTO crm(customer_id,status,updated_at) VALUES ('telco:demo','new',now())")
    sql("""INSERT INTO sales(id,customer_id,invoice,sku,sold_at,quantity,price,country)
        VALUES ('test','retail:12347','T','X','2011-11-30 19:00',2,1.20,'UK')""")
    with TestClient(app) as api:
        state = app.state
        state.generation.provider = planner = Planner()
        state.generation.sleep = AsyncMock()
        state.index.models.embed = lambda texts: [[1.] + [0.] * 383 for _ in texts]
        def run(*choices, goal="Send mock email to demo-care and update CRM for telco:demo",
                rid=None, session=None):
            planner.queue.extend(choices)
            body = dict(run_id=rid) if rid else dict(goal=goal)
            if session:
                body["session_id"] = session
            response = api.post("/agent/run",headers=operator,json=body)
            assert response.status_code == 200
            assert "no-cache" in response.headers["cache-control"]
            frames = []
            for frame in response.text.strip().split("\n\n"):
                if frame.startswith(":"):
                    continue
                num,event,data = frame.splitlines()
                assert int(num[4:]) == len(frames)+1
                frames.append((event[7:],json.loads(data[6:])))
            assert frames[0][0] == "meta"
            return frames
        def decide(aid,decision="approve",headers=None,**extra):
            return api.post("/agent/approve/"+aid,headers=headers or reviewer,
                            json=dict(decision=decision,**extra))
        def inspect(rid):
            return api.get("/agent/runs/"+rid,headers=operator).json()
        def effects():
            return sql("SELECT (SELECT count(*) FROM mock_outbox),version FROM crm")[0]
        yield SimpleNamespace(**locals())
