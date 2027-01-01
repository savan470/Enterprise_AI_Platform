from hashlib import sha256
from pathlib import Path

import psycopg

DIRECTORY = Path(__file__).resolve().parents[2] / "migrations"


class MigrationError(RuntimeError):
    pass


def migrations(directory: Path = DIRECTORY):
    files = sorted(directory.glob("[0-9][0-9][0-9].sql"))
    if not files:
        raise MigrationError("No numbered migrations found")
    for path in files:
        raw = path.read_bytes()
        yield path.stem, sha256(raw).hexdigest(), raw.decode("utf-8")


def apply(dsn: str, directory: Path = DIRECTORY) -> list[str]:
    applied = []
    with psycopg.connect(dsn, connect_timeout=5) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (78142001,))
        conn.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version text PRIMARY KEY, checksum text NOT NULL,
                applied_at timestamptz NOT NULL DEFAULT now()
            )
        """)
        existing = dict(conn.execute("SELECT version, checksum FROM schema_migrations"))
        for version, checksum, sql in migrations(directory):
            if version in existing:
                if existing.pop(version) != checksum:
                    raise MigrationError(f"Checksum mismatch for {version}")
                continue
            conn.execute(sql)
            conn.execute(
                "INSERT INTO schema_migrations(version, checksum) VALUES (%s, %s)",
                (version, checksum),
            )
            applied.append(version)
        if existing:
            raise MigrationError("Missing previously applied migration file")
    return applied
