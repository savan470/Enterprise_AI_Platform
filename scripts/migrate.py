import psycopg
from pydantic import ValidationError

from app.config import MigrationSettings
from app.db.migrations import MigrationError, apply


def main():
    try:
        applied = apply(MigrationSettings().migration_database_url.get_secret_value())
    except MigrationError as exc:
        raise SystemExit(str(exc)) from None
    except (ValidationError, psycopg.Error, OSError, ValueError):
        raise SystemExit("Migration failed. Check configuration, DB and permissions.") from None
    print("Applied " + ", ".join(applied) if applied else "Schema current")


if __name__ == "__main__":
    main()
