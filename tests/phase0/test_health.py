import json
from secrets import token_urlsafe
from uuid import UUID

import psycopg
import pytest
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.errors import ErrorEnvelope
from app.main import create_app
from app.security import RateLimits
from app.security.redaction import redact

ROUTES = [("GET", "/health")]


def check_failure(response, status):
    assert response.status_code == status
    error = ErrorEnvelope.model_validate(response.json()).error
    assert str(error.request_id) == response.headers["x-request-id"]
    assert error.retryable == (status in (429, 503))
    return error.code


def test_protected_inventory(client, operator):
    paths = client.app.openapi()["paths"]
    expected = set(ROUTES) | {("GET", "/analytics")}
    expected.add(("POST", "/analyze/document"))
    expected.update({("POST","/agent/run"), ("POST","/agent/approve/{action_id}"),
                     ("GET","/agent/actions"), ("GET","/agent/runs/{run_id}")})
    expected.update({("POST","/documents/ingest"), ("POST","/search"), ("POST","/chat"),
                     ("GET","/sessions/{session_id}/messages")})
    expected.update(("POST", "/predict/" + task) for task in ("churn", "revenue", "segment", "ticket"))
    assert {(method.upper(), path) for path in paths for method in paths[path]} == expected
    for path in ["/docs", "/redoc", "/openapi.json"]:
        check_failure(client.get(path, headers=operator), 404)
    check_failure(client.post("/health", headers=operator), 405)


@pytest.mark.parametrize("method,path", ROUTES)
@pytest.mark.parametrize("role", ["operator", "reviewer"])
def test_health(client, settings, method, path, role, caplog):
    key = getattr(settings, role + "_api_key").get_secret_value()
    response = client.request(method, path, headers={"x-api-key": key})
    assert response.status_code == 200
    assert response.json() == {
        "status": "degraded", "db": "ready", "models": "unavailable",
        "index": "unavailable", "llm": "unavailable",
    }
    assert response.headers["cache-control"] == "no-store"
    row, = client.app.state.db.rows
    assert row[:4] == (UUID(response.headers["x-request-id"]), role, "health", "allowed")
    assert key not in str(row) + response.text + caplog.text


def test_denials(client, operator, caplog):
    wrong = token_urlsafe()
    for headers in [{}, {"x-api-key": wrong}, list(operator.items()) * 2]:
        response = client.get("/health", headers=headers)
        assert check_failure(response, 401) == "UNAUTHORIZED"
        assert wrong not in response.text
    rows = client.app.state.db.rows
    assert len({r[0] for r in rows}) == 3
    assert all(r[1] == "anonymous" and r[3] == "denied" for r in rows)
    assert wrong not in str(rows) + caplog.text


def test_no_fields_or_body(client, operator):
    check_failure(client.get("/health?x-api-key=ignored"), 401)
    check_failure(client.get("/health?extra=1", headers=operator), 422)
    for content in [b"{}", iter([b"a", b"b"])]:
        check_failure(client.request("GET", "/health", headers=operator, content=content), 413)


def test_throttle_by_actor_and_ip(client, operator, settings):
    for headers, status in [(operator, 200), ({}, 401)]:
        for _ in range(30):
            assert client.get("/health", headers=headers).status_code == status
        response = client.get("/health", headers=headers)
        check_failure(response, 429)
        assert response.headers["Retry-After"] == "60"
        assert client.app.state.db.rows[-1][-1]["failure_code"] == "RATE_LIMITED"
    reviewer = {"x-api-key": settings.reviewer_api_key.get_secret_value()}
    assert client.get("/health", headers=reviewer).status_code == 200


def test_generation_limit_and_expiry():
    now = 0
    limits = RateLimits(lambda: now)
    for _ in range(5):
        assert limits.check("operator", generation=True) == 0
    now = 59.8
    assert limits.check("operator", generation=True) == 1
    assert limits.check("operator") == 0
    now = 60
    assert limits.check("operator", generation=True) == 0


def test_database_outage_and_recovery(client, operator, caplog):
    client.app.state.db.available = False
    response = client.get("/health", headers=operator)
    check_failure(response, 503)
    record = json.loads(caplog.records[-1].message)
    assert record["request_id"] == response.headers["x-request-id"]
    assert record["audit_persisted"] is False
    assert operator["x-api-key"] not in caplog.text
    check_failure(client.get("/health"), 401)
    client.app.state.db.available = True
    assert client.get("/health", headers=operator).status_code == 200


def test_unreachable_database(settings, operator, tmp_path):
    with TestClient(create_app(settings, model_root=tmp_path)) as c:
        check_failure(c.get("/health", headers=operator), 503)


def test_audit_failure_blocks_success(client, operator, monkeypatch, caplog):
    def failed_write(*args):
        raise psycopg.OperationalError()

    monkeypatch.setattr(client.app.state.db, "audit", failed_write)
    check_failure(client.get("/health", headers=operator), 503)
    assert json.loads(caplog.records[-1].message)["failure_code"] == "UNAVAILABLE"


@pytest.mark.parametrize("status", [422, 500])
def test_errors_are_sanitized(client, operator, caplog, monkeypatch, status):
    secret = token_urlsafe()

    def broken():
        if status == 422:
            raise RequestValidationError([{"input": secret}])
        raise RuntimeError(secret)

    monkeypatch.setattr(client.app.state.db, "ready", broken)
    response = client.get("/health", headers=operator)
    check_failure(response, status)
    assert secret not in response.text + str(client.app.state.db.rows) + caplog.text


@pytest.mark.parametrize("mode", ["missing", "blank", "identical"])
def test_invalid_keys_fail_startup(monkeypatch, tmp_path, mode):
    monkeypatch.chdir(tmp_path)
    key = token_urlsafe()
    monkeypatch.setenv("OPERATOR_API_KEY", key)
    monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/unused")
    monkeypatch.delenv("REVIEWER_API_KEY", raising=False)
    if mode != "missing":
        monkeypatch.setenv("REVIEWER_API_KEY", key if mode == "identical" else " ")
    with pytest.raises(RuntimeError) as exc, TestClient(create_app()):
        pytest.fail("Started without two different credentials")
    assert key not in str(exc.value)


def test_provider_configuration_only(client, operator, settings):
    settings.gemini_api_key = SecretStr(token_urlsafe())
    settings.gemini_model = "fixture"
    response = client.get("/health", headers=operator)
    assert response.json()["llm"] == "configured"
    assert response.json()["status"] == "degraded"


def test_masking():
    text = "Name: Test Example. test@example.invalid +1 (555) 010-1234, 0000 0000 0000 0000"
    assert redact(text) == "[REDACTED]. [REDACTED] [REDACTED], [REDACTED]"
