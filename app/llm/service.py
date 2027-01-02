"""Async, free-tier-only text generation with durable per-attempt accounting."""
import asyncio
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import re

from fastapi import HTTPException
from fastapi.concurrency import run_in_threadpool
from google import genai
from google.genai import errors, types
import httpx
import tiktoken

from app.llm.document import Analysis, SYSTEM, prompt, validated
from app.llm.ledger import Ledger, MAX_ATTEMPTS, Usage

# Only models with an explicitly reviewed free rate and supported settings.
REVIEWED = {"gemini-3.1-flash-lite"}


def gate(s):
    if not (s.gemini_api_key and s.gemini_api_key.get_secret_value().strip() and s.gemini_model):
        raise HTTPException(503)
    if (not s.gemini_free_tier_confirmed or s.gemini_model not in REVIEWED
            or not re.fullmatch(r"[\w.:-]{1,64}", s.gemini_price_version or "")
            or s.gemini_input_usd_per_million != 0 or s.gemini_output_usd_per_million != 0):
        raise HTTPException(409)


@lru_cache(maxsize=1)
def encoding():
    folder = os.environ.setdefault("TIKTOKEN_CACHE_DIR", "artifacts/tiktoken")
    path = Path(folder) / "9b5ad71b2ce5302211f9c61530b329a4922fc6a4"
    # Provision once offline from the request path. Never fetch on an HTTP request.
    if sha256(path.read_bytes()).hexdigest() != "223921b76ee99bde995b7ff738513eef100fb51d18c93597a113bcffe865b2a7":
        raise ValueError("Tokenizer cache mismatch")
    return tiktoken.get_encoding("cl100k_base")


def estimate(text):
    return len(encoding().encode_ordinary(text))


@dataclass(frozen=True)
class Reply:
    text: str
    usage: Usage | None


class ProviderFailure(Exception):
    def __init__(self, status, retry_after=0):
        self.status = status
        self.retry_after = retry_after

    @classmethod
    def from_api(cls, exc):
        headers = getattr(getattr(exc, "response", None), "headers", {})
        try:
            delay = max(0, int(headers.get("Retry-After", 0)))
        except (TypeError, ValueError):
            delay = 0
        return cls(exc.code, delay)


class Gemini:
    def __init__(self, settings):
        self.settings = settings
        self.client = None

    async def close(self):
        if self.client is not None:
            await self.client.aclose()

    def connect(self):
        s = self.settings
        gate(s)
        if self.client is None:
            self.client = genai.Client(
                api_key=s.gemini_api_key.get_secret_value(), vertexai=False,
                http_options=types.HttpOptions(
                    base_url="https://generativelanguage.googleapis.com",
                    timeout=int(s.gemini_timeout_seconds * 1000),
                    retry_options=types.HttpRetryOptions(attempts=1))).aio
        return self.client

    def config(self, system, **options):
        s = self.settings
        return types.GenerateContentConfig(
            system_instruction=system, temperature=s.gemini_temperature, top_p=s.gemini_top_p,
            **options, thinking_config=types.ThinkingConfig(thinking_level="MINIMAL"),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True))

    async def generate(self, system, content, schema):
        s = self.settings
        config = self.config(system, max_output_tokens=s.gemini_max_output_tokens,
                             response_mime_type="application/json", response_json_schema=schema)
        try:
            result = await self.connect().models.generate_content(
                model=s.gemini_model, contents=content, config=config)
        except errors.APIError as exc:
            raise ProviderFailure.from_api(exc) from None
        except httpx.TimeoutException:
            raise TimeoutError from None
        return self.reply(result)

    async def stream(self, system, content, limit):
        try:
            stream = await self.connect().models.generate_content_stream(
                model=self.settings.gemini_model, contents=content,
                config=self.config(system, max_output_tokens=limit))
            async for part in stream:
                yield self.reply(part)
        except errors.APIError as exc:
            raise ProviderFailure.from_api(exc) from None
        except httpx.TimeoutException:
            raise TimeoutError from None

    @staticmethod
    def reply(result):
        info = result.usage_metadata
        usage = None
        if info and info.prompt_token_count is not None:
            outputs = (info.candidates_token_count or 0) + (info.thoughts_token_count or 0)
            if info.total_token_count is not None or info.candidates_token_count is not None:
                usage = Usage(info.prompt_token_count, max(
                    outputs, (info.total_token_count or 0) - info.prompt_token_count))
        return Reply(result.text or "", usage)


class GenerationService:
    def __init__(self, settings, database, provider=None, sleep=asyncio.sleep):
        self.settings = settings
        self.provider = provider or Gemini(settings)
        self.ledger = Ledger(database, settings)
        self.sleep = sleep
        self.slot = asyncio.Semaphore(1)

    async def close(self):
        await self.provider.close()

    async def stream_text(self, request, system, content, limit=384, *, run_id=None, schema=None):
        """Yield real provider fragments. Meter all calls under the same request ID."""
        gate(self.settings)
        state = request.state
        state.model_version = self.settings.gemini_model
        limit = min(limit, self.settings.gemini_max_output_tokens)
        text = system + content
        if schema is not None:
            text += json.dumps(schema)
            limit = self.settings.gemini_max_output_tokens
        count = await run_in_threadpool(estimate, text)
        reserve = Usage(max(count, len(text.encode())) + 128, limit, True)
        try:
            async with asyncio.timeout(30), self.slot:
                for i in range(MAX_ATTEMPTS):
                    key = await run_in_threadpool(self.ledger.reserve, state.request_id, reserve, run_id)
                    state.input_estimate = getattr(state, "input_estimate", 0) + count
                    sent, final, status, usage = False, "uncertain", 0, reserve
                    try:
                        async with asyncio.timeout(self.settings.gemini_timeout_seconds):
                            source = self.provider.stream(system, content, limit) if schema is None else (
                                self._structured(system, content, schema))
                            async for reply in source:
                                if reply.usage:
                                    usage = reply.usage
                                if reply.text:
                                    sent = True
                                    yield reply.text
                        final = "reconciled"
                    except ProviderFailure as exc:
                        status, retry_after = exc.status, exc.retry_after
                        if not sent and status in (400,401,403,404,429):
                            final, usage = "failed", Usage(0, 0, True)
                    finally:
                        if final == "uncertain":
                            usage = reserve
                        await asyncio.shield(run_in_threadpool(self.ledger.finish, key, final, usage))
                    if final == "reconciled":
                        if usage.tokens > reserve.tokens:
                            raise HTTPException(409)
                        return
                    if sent or i+1 == MAX_ATTEMPTS or not (status == 429 or 500 <= status < 600):
                        raise HTTPException(429 if status == 429 else 502)
                    if retry_after >= 30:
                        raise HTTPException(429 if status == 429 else 502)
                    await self.sleep(max(retry_after, 2**i + random.uniform(0, .25)))
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(502) from None

    async def _structured(self, system, content, schema):
        yield await self.provider.generate(system, content, schema)

    async def analyze(self, doc, request):
        gate(self.settings)
        request.state.model_version = self.settings.gemini_model
        request.state.input_estimate = 0
        try:
            async with asyncio.timeout(30), self.slot:
                return await self._attempts(doc, request)
        except TimeoutError:
            raise HTTPException(502) from None
        except HTTPException:
            raise
        except Exception:
            # Database, tokenizer or configuration unavailable. Never expose SDK messages.
            raise HTTPException(503) from None

    async def _attempts(self, doc, request):
        s = self.settings
        schema = Analysis.model_json_schema()
        repair = False
        for i in range(MAX_ATTEMPTS):
            content = prompt(doc, repair)
            combined = SYSTEM + content + json.dumps(schema, ensure_ascii=False)
            tokens = await run_in_threadpool(estimate, combined)
            # Proxy tokenization differs from Gemini. Include framing slack and
            # reserve the entire output allowance including minimal thinking.
            reserve = Usage(max(len(combined.encode()), tokens) + 128,
                            s.gemini_max_output_tokens, True)
            key = await run_in_threadpool(self.ledger.reserve, request.state.request_id, reserve)
            request.state.input_estimate += tokens
            try:
                reply = await asyncio.wait_for(
                    self.provider.generate(SYSTEM, content, schema), s.gemini_timeout_seconds)
            except ProviderFailure as exc:
                status = exc.status
                refused = status in (400, 401, 403, 404, 429)
                await run_in_threadpool(self.ledger.finish, key,
                                        "failed" if refused else "uncertain",
                                        Usage(0, 0, True) if refused else reserve)
                if not repair and (status == 429 or 500 <= status < 600) and i + 1 < MAX_ATTEMPTS:
                    await self.sleep(2**i + random.uniform(0, 0.25))
                    continue
                raise HTTPException(429 if status == 429 else 502) from None
            except (Exception, asyncio.CancelledError) as exc:
                await asyncio.shield(run_in_threadpool(self.ledger.finish, key, "uncertain", reserve))
                if isinstance(exc, asyncio.CancelledError):
                    raise
                raise HTTPException(502) from None
            actual = reply.usage or reserve
            await run_in_threadpool(self.ledger.finish, key, "reconciled", actual)
            if actual.tokens > reserve.tokens:
                raise HTTPException(409)
            try:
                return validated(reply.text, doc)
            except ValueError:
                if repair or i + 1 >= MAX_ATTEMPTS:
                    raise HTTPException(502) from None
                repair = True
        raise HTTPException(502)
