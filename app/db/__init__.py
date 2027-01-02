from uuid import uuid4

import psycopg
from psycopg.types.json import Jsonb
from pydantic import SecretStr

from app.db.migrations import migrations


class Database:
    def __init__(self, url: SecretStr):
        self.url = url
        self.expected = {v: digest for v, digest, _ in migrations()}

    def connect(self):
        return psycopg.connect(
            self.url.get_secret_value(), connect_timeout=3,
            options="-c statement_timeout=3000 -c timezone=UTC",
        )

    def ready(self) -> bool:
        try:
            with self.connect() as conn:
                rows = conn.execute("SELECT version, checksum FROM schema_migrations")
                return dict(rows) == self.expected
        except (psycopg.Error, ValueError):
            return False

    def audit(self, request_id, actor, event, outcome, details):
        with self.connect() as conn:
            self.record(conn, request_id, actor, event, outcome, details)

    @staticmethod
    def record(conn, request_id, actor, event, outcome, details, resource=None):
        conn.execute(
            """INSERT INTO audit
               (id, request_id, actor, event, outcome, details_redacted, resource_id)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (uuid4(), request_id, actor, event, outcome, Jsonb(details), resource),
        )
