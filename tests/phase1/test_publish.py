import psycopg
import pytest

from app.data.pipeline import prepare
from app.db.ingestion import publish
from app.db.migrations import apply


def test_repeat_and_rollback(isolated_db, tmp_path):
    admin, _ = isolated_db
    dsn = admin.get_secret_value()
    apply(dsn)
    tables, _ = prepare(tmp_path, tmp_path, demo=True, offline=True)
    publish(dsn, tables)
    publish(dsn, tables)
    with psycopg.connect(dsn) as db:
        assert db.execute("SELECT count(*), sum(quantity*price) FROM sales").fetchone() == (1, 7)
        assert db.execute("SELECT count(*) FROM customers").fetchone() == (13,)
        assert db.execute("SELECT count(*) FROM tickets").fetchone() == (3,)
        assert db.execute("SELECT status, version FROM crm").fetchone() == ("new", 0)
        assert db.execute("SELECT count(*) FROM tickets WHERE customer_id = 'telco:demo' "
                          "AND assignee IS NOT NULL").fetchone() == (1,)
    tables["customers"].loc[0, "monthly"] = 999
    tables["tickets"].loc[0, "assignee"] = "hr:missing"
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        publish(dsn, tables)
    with psycopg.connect(dsn) as db:
        assert db.execute("SELECT monthly FROM customers WHERE id = 'telco:sample-0'").fetchone() == (50,)
