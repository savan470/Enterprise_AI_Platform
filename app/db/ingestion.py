"""Transactional offline loader. Never expose this connection to the API."""
import psycopg
from psycopg import sql

COLUMNS = {
    "customers": "id source tenure monthly total contract internet churn country synthetic",
    "employees": "id department role synthetic",
    "sales": "id customer_id invoice sku sold_at quantity price country",
    "tickets": "id customer_id assignee body_redacted category intent synthetic",
}


def publish(dsn, tables):
    with psycopg.connect(dsn) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (78142002,))
        for name, fields in COLUMNS.items():
            table = sql.Identifier(name)
            stage = sql.Identifier("stage_" + name)
            names = fields.split()
            columns = sql.SQL(", ").join(map(sql.Identifier, names))
            conn.execute(sql.SQL("CREATE TEMP TABLE {} ON COMMIT DROP AS "
                                 "SELECT {} FROM {} WITH NO DATA").format(stage, columns, table))
            with conn.cursor().copy(sql.SQL("COPY {} FROM STDIN WITH (FORMAT CSV)").format(stage)) as copy:
                data = tables[name][names]
                for start in range(0, len(data), 20000):
                    copy.write(data.iloc[start:start+20000].to_csv(index=False, header=False))
            # A sale is immutable within a snapshot. Its ID includes the file digest.
            action = sql.SQL("NOTHING")
            if name != "sales":
                assignments = sql.SQL(", ").join(
                    sql.SQL("{0}=EXCLUDED.{0}").format(sql.Identifier(n)) for n in names[1:])
                action = sql.SQL("UPDATE SET {}").format(assignments)
            conn.execute(sql.SQL("INSERT INTO {} ({}) SELECT * FROM {} "
                                 "ON CONFLICT (id) DO {}").format(table, columns, stage, action))
        conn.execute("""INSERT INTO crm(customer_id, status, updated_at)
                        VALUES (%s, %s, now()) ON CONFLICT (customer_id) DO NOTHING""",
                     ("telco:demo", "new"))
