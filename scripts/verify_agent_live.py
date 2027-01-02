"""One optional free-tier planning call. Never send a write or regenerate a golden answer."""
import asyncio
import json
from pathlib import Path
from uuid import UUID

from scripts.export_answers import local_server

OUTPUT = Path("reports/agent_live.json")


async def verify():
    if OUTPUT.exists():
        raise RuntimeError("Existing live evidence. Do not repeat the probe.")
    async with local_server() as (app, client):
        provider = app.state.generation.provider
        generate = provider.generate
        attempts = 0

        async def once(*args):
            nonlocal attempts
            if attempts:
                raise RuntimeError("Live verification limit")
            attempts += 1
            return await generate(*args)

        provider.generate = once
        # The probe stops at the first refusal or quota response.
        import app.llm.service as llm
        llm.MAX_ATTEMPTS = 1
        response = await client.post("/agent/run",json={"goal":"Check churn for telco:demo"})
        response.raise_for_status()
        events = []
        for line in response.text.splitlines():
            if line.startswith("event: "):
                events.append(line[7:])
            if line.startswith("data: "):
                frame = json.loads(line[6:])
                if events[-1]=="meta":
                    rid = frame["run_id"]
                if events[-1]=="error":
                    print("Provider check stopped",frame["error"]["code"])
        run = (await client.get("/agent/runs/"+rid)).json()
        print("events",events,"run state",run["state"],"usage",run["usage"])
        assert attempts == 1 and events == ["meta","step","usage","done"]
        assert run["state"]=="complete" and run["iterations"]==1
        report = json.loads(run["report"])
        assert report["completed"]==["predict"] and not report["approvals"]
        assert report["operations"][0]["task"]=="churn"
        with app.state.db.connect() as conn:
            ledger = conn.execute("""SELECT input_tokens,output_tokens,cost_usd,state,estimated
                FROM usage WHERE run_id=%s""",(UUID(rid),)).fetchall()
            assert ledger==[(run["usage"]["input_tokens"],run["usage"]["output_tokens"],
                             0,"reconciled",False)]
            audit = conn.execute("""SELECT event FROM audit WHERE resource_id=%s
                                  ORDER BY created_at""",(rid,)).fetchall()
        assert "agent_complete" in {row[0] for row in audit}
        evidence = dict(model=app.state.settings.gemini_model,run_id=rid,events=events,
                        audit=[row[0] for row in audit],report=report)
        OUTPUT.write_text(json.dumps(evidence,indent=2)+"\n")
        print(report["summary"])


if __name__=="__main__":
    asyncio.run(verify())
