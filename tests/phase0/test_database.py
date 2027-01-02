from uuid import UUID

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.conninfo import make_conninfo
from pydantic import SecretStr

from app.config import Settings
from app.db import Database
from app.db.migrations import DIRECTORY, MigrationError, apply
from app.main import create_app


def test_fresh_database_repeat_and_audit(isolated_db, settings, operator, tmp_path):
    admin, name = isolated_db
    runtime = Settings().database_url
    settings.database_url = SecretStr(make_conninfo(runtime.get_secret_value(), dbname=name))
    db = Database(settings.database_url)
    assert not db.ready()
    assert apply(admin.get_secret_value()) == ["001", "002", "003", "004"]
    assert apply(admin.get_secret_value()) == []
    assert db.ready()
    with TestClient(create_app(settings, model_root=tmp_path)) as client:
        success = client.get("/health", headers=operator)
        assert success.status_code == 200
        denied = client.get("/health")
        assert denied.status_code == 401
    with db.connect() as conn:
        assert conn.execute("SELECT version FROM schema_migrations ORDER BY version").fetchall() == [
            ("001",), ("002",), ("003",), ("004",)]
        rows = conn.execute("SELECT request_id, actor, outcome, details_redacted FROM audit")
        ledger = {r[0]: r[1:] for r in rows}
        assert len(ledger) == 2
        assert ledger[UUID(success.headers["x-request-id"])][:2] == ("operator", "allowed")
        assert ledger[UUID(denied.headers["x-request-id"])][2]["failure_code"] == "UNAUTHORIZED"
        assert operator["x-api-key"] not in str(ledger)
        for privilege in ["UPDATE", "DELETE", "TRUNCATE"]:
            assert not conn.execute(
                "SELECT has_table_privilege(current_user, 'audit', %s)", (privilege,)
            ).fetchone()[0]
    with psycopg.connect(admin.get_secret_value()) as conn:
        tables = conn.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
        assert {row[0] for row in tables} == {
            "customers", "sales", "crm", "employees", "tickets", "sessions", "messages",
            "summaries", "runs", "steps", "pending_action", "mock_outbox", "documents",
            "audit", "usage", "schema_migrations",
        }
        conn.execute("UPDATE schema_migrations SET checksum = 'drift'")
    assert not db.ready()
    with pytest.raises(MigrationError, match="Checksum mismatch"):
        apply(admin.get_secret_value())


def test_missing_migration(isolated_db, tmp_path):
    admin, _ = isolated_db
    with pytest.raises(MigrationError, match="No numbered"):
        apply(admin.get_secret_value(), tmp_path)
    apply(admin.get_secret_value())
    (tmp_path / "005.sql").write_text("SELECT 1")
    with pytest.raises(MigrationError, match="Missing previously applied"):
        apply(admin.get_secret_value(), tmp_path)


def test_atomic_failure(isolated_db, tmp_path):
    admin, _ = isolated_db
    (tmp_path / "001.sql").write_bytes((DIRECTORY / "001.sql").read_bytes())
    (tmp_path / "002.sql").write_text("SELECT 1/0")
    with pytest.raises(psycopg.errors.DivisionByZero):
        apply(admin.get_secret_value(), tmp_path)
    with psycopg.connect(admin.get_secret_value()) as conn:
        assert conn.execute(
            "SELECT to_regclass('audit'), to_regclass('schema_migrations')"
        ).fetchone() == (None, None)
