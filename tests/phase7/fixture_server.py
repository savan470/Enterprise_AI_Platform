"""Disposable Uvicorn worker for browser tests. Receive temporary credentials via stdin."""
import asyncio
from contextlib import asynccontextmanager
import fcntl
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from threading import Thread

import psycopg
from psycopg.conninfo import make_conninfo
from pydantic import SecretStr
import uvicorn

from tests.conftest import temporary_database
from app.config import Settings
from app.db.migrations import apply
from app.llm.ledger import Usage
from app.llm.service import Reply, gate
from app.main import create_app


class Fixture:
    def __init__(self,provider,live):
        self.provider,self.live,self.called=provider,live,False

    async def close(self):
        await self.provider.close()

    async def generate(self,system,content,schema):
        if "tool" in schema["properties"]:
            context=json.loads(content)
            goal=context["goal"]
            if context["approvals"]:
                tool,args="finish",{}
            elif "email" in goal:
                tool,args="send_email",dict(recipient_alias="demo-care",subject="Retention",
                                             body="Please arrange a follow-up.")
            elif context["observations"]:
                tool,args="update_crm",dict(customer_id="telco:demo",expected_version=0,status="review")
            else:
                tool,args="predict",dict(request=dict(task="churn",customer_id="telco:demo"))
            value=dict(tool=tool,args_json=json.dumps(args))
        else:
            skills=["Python","FastAPI","PostgreSQL"]
            value=dict(attributes=dict(skills=skills,experience_years=None),suitability_score=75,
                       strengths=skills,gaps=["Docker"],reasoning="Three required skills evidenced.",
                       evidence=[dict(skill=s,quote=s) for s in skills])
        return Reply(json.dumps(value),Usage(70,30))

    async def stream(self,system,content,limit):
        if self.live and not self.called and json.loads(content)["question"]=="What is the IT shift handover code?":
            self.called=True
            async for reply in self.provider.stream(system,content,limit):
                yield reply
            return
        await asyncio.sleep(.35)
        yield Reply("The service operations handover code is IT-HAN-100. [Source: ",None)
        yield Reply("it-handover-guide.txt, Page 1]",Usage(120,25))


def serve():
    params=json.loads(sys.stdin.readline())
    with temporary_database() as (admin,name), TemporaryDirectory() as folder:
        apply(admin.get_secret_value())
        config=Settings()
        config.operator_api_key=SecretStr(params["operator"])
        config.reviewer_api_key=SecretStr(params["reviewer"])
        config.database_url=SecretStr(make_conninfo(config.database_url.get_secret_value(),dbname=name))
        if params["live"]:
            gate(config)
            import app.llm.service as llm
            llm.MAX_ATTEMPTS=1
        else:
            config.gemini_api_key=SecretStr(os.urandom(20).hex())
            config.gemini_model="gemini-3.1-flash-lite"
            config.gemini_price_version="browser-fixture"
            config.gemini_free_tier_confirmed=True
            config.gemini_input_usd_per_million=config.gemini_output_usd_per_million=0
        with psycopg.connect(admin.get_secret_value()) as conn:
            conn.execute("INSERT INTO customers(id,source,synthetic) VALUES ('telco:demo','telco',true)")
            conn.execute("INSERT INTO crm(customer_id,status,updated_at) VALUES ('telco:demo','new',now())")
        root=Path(folder)
        for artifact in ("ml","nlp"):
            (root/artifact).symlink_to(Path("artifacts",artifact).resolve(),target_is_directory=True)
        with Path("artifacts/knowledge/owner.lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            shutil.copytree("artifacts/knowledge",root/"knowledge")
        app=create_app(config,model_root=root/"ml")
        original=app.router.lifespan_context
        @asynccontextmanager
        async def lifespan(instance):
            async with original(instance):
                assert len(instance.state.index.chunks)==85
                instance.state.generation.provider=Fixture(instance.state.generation.provider,params["live"])
                yield
        app.router.lifespan_context=lifespan
        server=uvicorn.Server(uvicorn.Config(app,host="127.0.0.1",port=8765,access_log=False,log_level="error"))
        def control():
            while not server.started:
                if server.should_exit:
                    return
                import time
                time.sleep(.05)
            print("ready",os.getpid(),flush=True)
            sys.stdin.readline()
            server.should_exit=True
        Thread(target=control,daemon=True).start()
        server.run()
        with psycopg.connect(admin.get_secret_value()) as conn:
            result=conn.execute("""SELECT version,(SELECT count(*) FROM mock_outbox),
              (SELECT count(*) FROM pending_action WHERE state='rejected') FROM crm""").fetchone()
            if params["live"]:
                metered=conn.execute("""SELECT count(*),sum(input_tokens),sum(output_tokens),
                    sum(cost_usd),bool_or(estimated),bool_and(state='reconciled') FROM usage""").fetchone()
                assert metered[0]==1 and metered[3]==0 and not metered[4] and metered[5]
            print(json.dumps(dict(crm_version=result[0],outbox=result[1],rejections=result[2],
                                  live_chat=app.state.generation.provider.called)),flush=True)


if __name__=="__main__":
    serve()
