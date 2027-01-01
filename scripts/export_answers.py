"""Own the app for this offline evaluation run. No public diagnostic endpoint."""
import argparse
import asyncio
from contextlib import asynccontextmanager
import json
import os
from pathlib import Path
import socket
from time import perf_counter

import httpx
import uvicorn

from app.main import create_app
from app.llm.service import gate
from app.rag.chat import SYSTEM
from app.rag.index import identity
from scripts.benchmark_retrieval import cases, GOLDEN_SHA

OUTPUT = Path("reports/answers.jsonl")


@asynccontextmanager
async def local_server():
    app = create_app()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(
            app, workers=1, host="127.0.0.1", port=port, access_log=False, log_level="error"))
        running = asyncio.create_task(server.serve(sockets=[sock]))
        try:
            async with asyncio.timeout(90):
                while not server.started:
                    if running.done():
                        raise RuntimeError("Startup failed")
                    await asyncio.sleep(.1)
            if app.state.index.broken or not app.state.index.generation:
                raise RuntimeError("Stop the other worker and verify the index")
            settings = app.state.settings
            gate(settings)
            headers = {"x-api-key":settings.operator_api_key.get_secret_value()}
            async with httpx.AsyncClient(base_url=f"http://127.0.0.1:{port}", headers=headers,
                                         timeout=70, trust_env=False) as client:
                yield app, client
        finally:
            server.should_exit = True
            await running


async def generate(client, user_input, session_id=None):
    body = {"message":user_input}
    if session_id:
        body["session_id"] = session_id
    start = perf_counter()
    output = dict(response="", citations=[], usage=None, events=[], error="interrupted")
    async with client.stream("POST","/chat",json=body) as response:
        output["request_id"] = response.headers.get("x-request-id")
        if response.status_code != 200:
            output["error"] = f"http_{response.status_code}"
            return output
        # httpx preserves partial lines and split UTF-8 across transport chunks.
        async for line in response.aiter_lines():
            if line.startswith("event: "):
                event = line[7:]
                output["events"].append(event)
            elif line.startswith("data: "):
                data = json.loads(line[6:])
                if event == "meta":
                    output["session_id"] = data["session_id"]
                elif event == "delta":
                    output["response"] += data["text"]
                    output.setdefault("first_delta_ms", (perf_counter()-start)*1000)
                elif event == "usage":
                    output["usage"] = data
                elif event == "done":
                    output["citations"] = data["citations"]
                    output["error"] = None if data["status"] == "complete" else "incomplete"
                elif event == "error":
                    output["error"] = data["error"]["code"]
    output["latency_ms"] = (perf_counter()-start)*1000
    return output


def save(path, rows):
    temp = path.with_suffix(".jsonl.tmp")
    temp.write_text("".join(json.dumps(r)+"\n" for r in rows.values()))
    temp.replace(path)


def previous(path, version):
    if not path.exists():
        return {}
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    if any(r["freeze"] != version for r in rows):
        raise ValueError("Evaluation settings changed. Archive the previous export first.")
    return {r["id"]:r for r in rows}


async def run(limit):
    print("Export PID", os.getpid())
    async with local_server() as (app, client):
        state = app.state
        model, generation = state.settings.gemini_model, state.index.generation
        version = identity([GOLDEN_SHA, SYSTEM, model, generation, state.index.threshold,
                            state.settings.gemini_temperature, state.settings.gemini_top_p])
        rows = previous(OUTPUT, version)
        captured = {}

        def capture(rid, supplied, result, query):
            captured[str(rid)] = supplied

        state.capture_evidence = capture
        count = 0
        for item in cases():
            key = item["id"]
            if key in rows and not rows[key]["error"]:
                continue
            if count >= limit:
                break
            if count:
                await asyncio.sleep(13)
            count += 1
            outcome = await generate(client, item["user_input"])
            evidence = captured.pop(outcome["request_id"], [])
            rows[key] = dict(**item, **outcome, freeze=version, model=model,
                             index_version=generation, retrieved_contexts=[e["text"] for e in evidence],
                             retrieved_sources=[e["citation"] for e in evidence])
            save(OUTPUT,rows)
            print(key, outcome["error"] or "complete", len(evidence),
                  len(outcome["citations"]), flush=True)
            if outcome["error"]:
                break
        print("complete",sum(not row["error"] for row in rows.values()),"of 20")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit",type=int,choices=range(1,21),default=20)
    asyncio.run(run(parser.parse_args().limit))
