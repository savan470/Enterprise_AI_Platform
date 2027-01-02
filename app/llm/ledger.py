"""One metered attempt per row. The standalone document budget is request-scoped."""
from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID, uuid4

from fastapi import HTTPException

LIMIT = 12_000
MAX_ATTEMPTS = 3


@dataclass(frozen=True)
class Usage:
    inputs: int
    outputs: int
    estimated: bool = False

    @property
    def tokens(self):
        return self.inputs + self.outputs

    def cost(self, settings):
        return (self.inputs * settings.gemini_input_usd_per_million
                + self.outputs * settings.gemini_output_usd_per_million) / Decimal(1_000_000)


class Ledger:
    def __init__(self, database, settings):
        self.database = database
        self.settings = settings

    def reserve(self, request_id: UUID, usage: Usage, run_id=None):
        settings = self.settings
        amount = usage.cost(settings)
        if amount != 0:
            raise HTTPException(409)
        with self.database.connect() as conn:
            if run_id is not None:
                row = conn.execute("""SELECT max_tokens,max_usd FROM runs
                    WHERE id=%s AND state='running' FOR UPDATE""", (run_id,)).fetchone()
                spent, cost = conn.execute("""SELECT coalesce(sum(input_tokens+output_tokens),0),
                    coalesce(sum(cost_usd),0) FROM usage WHERE run_id=%s""", (run_id,)).fetchone()
                if not row or cost or row[1] != 0 or spent + usage.tokens > min(LIMIT, row[0]):
                    raise HTTPException(409)
            # The advisory lock serializes first inserts even when no row exists yet.
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (request_id.int % (2**63),))
            prior = conn.execute(
                """SELECT input_tokens + output_tokens, cost_usd, attempt
                   FROM usage WHERE request_id = %s FOR UPDATE""", (request_id,)).fetchall()
            attempt = 1 + max((r[2] for r in prior), default=0)
            if ((run_id is None and attempt > MAX_ATTEMPTS) or any(r[1] for r in prior)
                    or usage.tokens + sum(r[0] for r in prior) > LIMIT):
                raise HTTPException(409)
            key = uuid4()
            conn.execute(
                """INSERT INTO usage(id,request_id,provider,model,attempt,input_tokens,
                   output_tokens,estimated,cost_usd,price_version,state,run_id)
                   VALUES (%s,%s,'gemini',%s,%s,%s,%s,true,%s,%s,'reserved',%s)""",
                (key, request_id, settings.gemini_model, attempt, usage.inputs, usage.outputs,
                 amount, settings.gemini_price_version, run_id))
            return key

    def finish(self, key, state, usage):
        with self.database.connect() as conn:
            row = conn.execute(
                """UPDATE usage SET state=%s, input_tokens=%s, output_tokens=%s,
                   estimated=%s, cost_usd=%s WHERE id=%s AND state='reserved'""",
                (state, usage.inputs, usage.outputs, usage.estimated,
                 usage.cost(self.settings), key))
            if row.rowcount != 1:
                raise RuntimeError("Reservation lost")

    def totals(self, request_id):
        with self.database.connect() as conn:
            row = conn.execute("""SELECT coalesce(sum(input_tokens),0), coalesce(sum(output_tokens),0),
                coalesce(sum(cost_usd),0), coalesce(bool_or(estimated),false)
                FROM usage WHERE request_id=%s""", (request_id,)).fetchone()
        return dict(input_tokens=row[0], output_tokens=row[1], cost_usd=float(row[2]), estimated=row[3])
