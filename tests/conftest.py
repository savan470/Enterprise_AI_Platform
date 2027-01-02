from secrets import token_urlsafe
from contextlib import contextmanager
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import make_conninfo
from pydantic import SecretStr, ValidationError

from app.config import MigrationSettings, Settings
from app.main import create_app


class RecordingDatabase:
    available = True

    def __init__(self):
        self.rows = []

    def ready(self):
        return self.available

    def audit(self, *row):
        if not self.available:
            raise psycopg.OperationalError("unavailable")
        self.rows.append(row)


@pytest.fixture
def settings():
    return Settings(
        _env_file=None, database_url="postgresql://127.0.0.1:1/unused",
        operator_api_key=token_urlsafe(), reviewer_api_key=token_urlsafe(),
        gemini_api_key=None, gemini_model=None,
    )


@pytest.fixture
def client(settings, tmp_path):
    with TestClient(create_app(settings, database=RecordingDatabase(), clock=lambda: 0,
                               model_root=tmp_path / "models")) as c:
        yield c


@pytest.fixture
def operator(settings):
    return {"x-api-key": settings.operator_api_key.get_secret_value()}


@pytest.fixture
def isolated_db():
    with temporary_database() as db:
        yield db


@contextmanager
def temporary_database():
    """Create and drop only a newly allocated, random test database."""
    try:
        admin = MigrationSettings().migration_database_url
    except ValidationError:
        pytest.skip("MIGRATION_DATABASE_URL required for disposable PostgreSQL tests")
    name = "yoho_test_" + uuid4().hex
    identifier = sql.Identifier(name)
    with psycopg.connect(admin.get_secret_value(), autocommit=True) as conn:
        conn.execute(sql.SQL("CREATE DATABASE {}").format(identifier))
        try:
            yield SecretStr(make_conninfo(admin.get_secret_value(), dbname=name)), name
        finally:
            conn.execute(sql.SQL("DROP DATABASE {}").format(identifier))
