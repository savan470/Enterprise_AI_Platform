"""Chat SSE framing and cancellation-safe turn completion."""
import asyncio
from contextlib import aclosing, suppress
import json

from fastapi import HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from anyio import CancelScope

from app.api.errors import ERRORS
from app.rag.chat import CheckedAnswer, SYSTEM, contexts, retrieve


async def heartbeat(events, interval=15):
    queue = asyncio.Queue()

    async def pump():
        try:
            async with aclosing(events):
                async for frame in events:
                    queue.put_nowait(frame)
        finally:
            queue.put_nowait(None)

    task = asyncio.create_task(pump())
    i = 0
    try:
        while True:
            try:
                item = await asyncio.wait_for(queue.get(), interval)
            except TimeoutError:
                yield ": heartbeat\n\n"
                continue
            if item is None:
                break
            name, data = item
            i += 1
            yield f"id: {i}\nevent: {name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
    finally:
        with CancelScope(shield=True):
            if not task.done():
                task.cancel()
            with suppress(asyncio.CancelledError):
                await task


class Turn:
    def __init__(self, request, sid, question, hyde, memory):
        self.request, self.sid, self.question = request, sid, question
        self.hyde = hyde
        self.seq, self.recent, self.summary = memory
        self.answer = CheckedAnswer([])
        self.saved = False

    async def save(self, complete):
        if not self.saved:
            await run_in_threadpool(self.request.app.state.conversations.finish,
                                    self.sid, self.seq, "".join(self.answer.parts),
                                    self.answer.citations, complete)
            self.saved = True

    async def events(self):
        req = self.request
        service = req.app.state.generation
        yield "meta", {"session_id": str(self.sid)}
        try:
            query, result = await retrieve(req, self.question, recent=self.recent,
                                           summary=self.summary, hyde=self.hyde)
            supplied = contexts(result["hits"])
            self.answer = CheckedAnswer(supplied)
            trace = getattr(req.app.state, "capture_evidence", None)
            if trace:
                trace(req.state.request_id, supplied, result, query)
            if supplied:
                payload = json.dumps(dict(question=query, evidence=supplied), ensure_ascii=False)
                async with aclosing(service.stream_text(req, SYSTEM, payload)) as stream:
                    async for part in stream:
                        for delta in self.answer.feed(part):
                            yield "delta", {"text": delta}
            fallback, ok = self.answer.finish()
            if fallback:
                yield "delta", {"text": fallback}
            usage = await run_in_threadpool(service.ledger.totals, req.state.request_id)
            yield "usage", usage
            await self.save(ok)
            yield "done", dict(session_id=str(self.sid), status="complete" if ok else "incomplete",
                               citations=self.answer.citations)
        except Exception as exc:
            status = exc.status_code if isinstance(exc,HTTPException) else 503
            code, message = ERRORS.get(status, ERRORS[503])
            yield "error", {"error": dict(code=code, message=message, request_id=str(req.state.request_id),
                                           retryable=status in (429,502,503))}


class ChatResponse(StreamingResponse):
    def __init__(self, turn):
        self.turn = turn
        super().__init__(heartbeat(turn.events()), media_type="text/event-stream",
                         headers={"Cache-Control":"no-cache", "X-Accel-Buffering":"no"})

    async def __call__(self, scope, receive, send):
        try:
            await super().__call__(scope, receive, send)
        finally:
            with CancelScope(shield=True):
                try:
                    await self.body_iterator.aclose()
                    await self.turn.save(False)
                finally:
                    self.turn.request.app.state.conversations.release(self.turn.sid)
