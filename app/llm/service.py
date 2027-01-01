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
    def __init__(self, status):
        self.status = status


class Gemini:
    def __init__(self, settings):
        self.settings = settings
        self.client = None

    async def close(self):
        if self.client is not None:
            await self.client.aclose()

    async def generate(self, system, content, schema):
        s = self.settings
        gate(s)
        if self.client is None:
            self.client = genai.Client(
                api_key=s.gemini_api_key.get_secret_value(), vertexai=False,
                http_options=types.HttpOptions(
                    base_url="https://generativelanguage.googleapis.com",
                    timeout=int(s.gemini_timeout_seconds * 1000),
                    retry_options=types.HttpRetryOptions(attempts=1))).aio
        config = types.GenerateContentConfig(
            system_instruction=system, temperature=s.gemini_temperature, top_p=s.gemini_top_p,
            max_output_tokens=s.gemini_max_output_tokens, response_mime_type="application/json",
            response_json_schema=schema, thinking_config=types.ThinkingConfig(thinking_level="MINIMAL"),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True))
        try:
            result = await self.client.models.generate_content(
                model=s.gemini_model, contents=content, config=config)
        except errors.APIError as exc:
            raise ProviderFailure(exc.code) from None
        except httpx.TimeoutException:
            raise TimeoutError from None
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
