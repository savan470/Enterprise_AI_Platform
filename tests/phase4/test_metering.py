"""Real isolated PostgreSQL ledger, fake network responses."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

from fastapi import HTTPException
from fastapi.testclient import TestClient
import httpx
from psycopg.conninfo import make_conninfo
from pydantic import SecretStr
import pytest

from app.config import Settings
from app.db import Database
from app.db.migrations import apply
from app.llm import service
from app.llm.document import Analysis
from app.llm.ledger import Ledger, Usage
from app.main import create_app


@pytest.fixture
def provider_settings(settings):
    settings.gemini_api_key = SecretStr("offline-fixture")
    settings.gemini_model = "gemini-3.1-flash-lite"
    settings.gemini_free_tier_confirmed = True
    settings.gemini_input_usd_per_million = Decimal(0)
    settings.gemini_output_usd_per_million = Decimal(0)
    settings.gemini_price_version = "fixture"
    return settings


@pytest.fixture
def database(isolated_db, provider_settings):
    admin, name = isolated_db
    apply(admin.get_secret_value())
    url = Settings().database_url.get_secret_value()
    provider_settings.database_url = SecretStr(make_conninfo(url, dbname=name))
    return Database(provider_settings.database_url)


def test_parallel_budget_and_states(database, provider_settings):
    ledger = Ledger(database, provider_settings)
    request = uuid4()

    def reserve(_):
        try:
            return ledger.reserve(request, Usage(5000, 1500, True))
        except HTTPException as exc:
            assert exc.status_code == 409

    with ThreadPoolExecutor(max_workers=2) as pool:
        keys = [k for k in pool.map(reserve, range(2)) if k]
    assert len(keys) == 1
    ledger.finish(keys[0], "reconciled", Usage(40, 10))
    with pytest.raises(RuntimeError):
        ledger.finish(keys[0], "reconciled", Usage(40, 10))
    key = ledger.reserve(request, Usage(4999, 1500, True))
    ledger.finish(key, "uncertain", Usage(4999, 1500, True))
    assert reserve(0) is None
    provider_settings.gemini_input_usd_per_million = Decimal("1.50")
    assert Usage(2000, 0).cost(provider_settings) == Decimal("0.003")
    with pytest.raises(HTTPException):
        ledger.reserve(uuid4(), Usage(500, 1))


def test_document_accounting(database, provider_settings, operator, tmp_path, monkeypatch):
    app = create_app(provider_settings, database=database, model_root=tmp_path / "ml")
    monkeypatch.setattr(service, "estimate", lambda text: 800)
    valid = '{"attributes":{"skills":[],"experience_years":null},"strengths":[],"gaps":["SQL"],' \
            '"reasoning":"0 of 1 required skills evidenced.","suitability_score":0,"evidence":[]}'
    with TestClient(app) as client:
        svc = app.state.generation
        svc.provider.generate = AsyncMock(side_effect=[
            service.Reply("invalid", Usage(25, 10)), service.Reply(valid, Usage(30, 40))])
        payload = dict(kind="evaluation", text="Helped the school.", required_skills=["SQL"])
        r = client.post("/analyze/document", json=payload, headers=operator)
        assert r.status_code == 200
        request_id = UUID(r.headers["x-request-id"])
        payload["text"] = "a"*11999
        too_big = client.post("/analyze/document", json=payload, headers=operator)
        assert too_big.status_code == 409 and svc.provider.generate.await_count == 2
    with database.connect() as conn:
        rows = conn.execute("""SELECT attempt, input_tokens, output_tokens, estimated, cost_usd, state
            FROM usage WHERE request_id=%s ORDER BY attempt""", (request_id,)).fetchall()
        assert rows == [(1, 25, 10, False, 0, "reconciled"), (2, 30, 40, False, 0, "reconciled")]
        audit = conn.execute("SELECT details_redacted FROM audit WHERE request_id=%s",
                             (request_id,)).fetchone()[0]
        assert audit["estimated_input_tokens"] == 1600 and audit["spent_usd"] == 0
        assert "school" not in str(audit)
        assert not conn.execute("SELECT has_table_privilege(current_user,'usage','DELETE')").fetchone()[0]


def test_sdk_configuration_metadata_and_timeout(provider_settings, monkeypatch):
    client = SimpleNamespace(models=SimpleNamespace(generate_content=AsyncMock()), aclose=AsyncMock())
    meta = SimpleNamespace(prompt_token_count=12, candidates_token_count=11, thoughts_token_count=8,
                           total_token_count=31)
    client.models.generate_content.side_effect = [
        SimpleNamespace(text="{}", usage_metadata=meta), httpx.ReadTimeout("fixture"),
        service.errors.ClientError(429, {"error": {"message": "fixture"}})]
    initialized = []

    def connect(**kwargs):
        initialized.append(kwargs["http_options"].retry_options.attempts)
        return SimpleNamespace(aio=client)

    monkeypatch.setattr(service.genai, "Client", connect)
    adapter = service.Gemini(provider_settings)

    async def exercise():
        reply = await adapter.generate("system", "input", Analysis.model_json_schema())
        assert reply.usage == Usage(12, 19)
        config = client.models.generate_content.await_args.kwargs["config"]
        assert config.temperature == 0.1 and config.top_p == 0.9
        assert config.max_output_tokens == 1536 and config.response_mime_type == "application/json"
        assert config.response_json_schema == Analysis.model_json_schema()
        with pytest.raises(TimeoutError):
            await adapter.generate("system", "input", {})
        with pytest.raises(service.ProviderFailure) as error:
            await adapter.generate("system", "input", {})
        assert error.value.status == 429 and initialized == [1]
        await adapter.close()
        client.aclose.assert_awaited_once()

    asyncio.run(exercise())
