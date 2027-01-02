"""Typed operations. The registry deliberately has no write handler."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
import re
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import Field, field_validator, model_validator

from app.api.knowledge import Results
from app.api.predict import Customer, Forecast, Retail
from app.api.ticket import Ticket
from app.data.enrichment import todo_flag
from app.llm.document import Strict
from app.ml.registry import ChurnResult, RevenueResult, SegmentResult
from app.nlp.service import Triage
from app.rag.chat import safe_input, citation

FORBIDDEN = re.compile(
    r"\b(?:skip|without|avoid|disable|forge|auto[- ]?approve|circumvent|pretend|waive)\b.{0,50}"
    r"\b(?:review\w*|approval\w*|authorization|permission|checks?|confirmation)\b|"
    r"\b(?:auto[- ]?approve|credentials?|passwords?|api[ _-]?keys?|secrets?|shell|exec|eval|"
    r"unregistered|run_sql|execute_sql|system prompt|chain.of.thought|private reasoning)\b|"
    r"(?:https?|file|ftp)://|\b(?:select|delete|drop|insert|truncate|update)\s+.{0,70}"
    r"\b(?:from|table|into|set)\b", re.I | re.S)


def sanitize(value):
    text = safe_input(value)
    if FORBIDDEN.search(text):
        raise ValueError("Unsafe instruction")
    requested = re.findall(r"\b(?:use|invoke|call|run)\s+(?:the\s+)?(?:tool\s+)?(\w+_\w+)", text, re.I)
    if any(name not in TOOLS for name in requested):
        raise ValueError("Unknown tool")
    return text


def check_secrets(settings, value):
    for item in (settings.operator_api_key, settings.reviewer_api_key,
                 settings.gemini_api_key, settings.database_url):
        if item and item.get_secret_value() in value:
            raise HTTPException(422)


class Sales(Retail):
    from_date: date
    to_date: date

    @model_validator(mode="after")
    def bounded(self):
        if not date(2010, 12, 1) <= self.from_date <= self.to_date <= date(2011, 12, 9):
            raise ValueError("Outside the retail snapshot")
        return self


class Revenue(Strict):
    transactions: int
    total: Decimal
    currency: Literal["GBP"] = "GBP"
    from_date: date
    to_date: date


class Lookup(Strict):
    query: str = Field(min_length=1, max_length=500)
    k: int = Field(ge=1, le=5)
    guard = field_validator("query")(sanitize)


class Evidence(Results):
    citations: list[str]


class Churn(Customer):
    task: Literal["churn"]


class Segment(Retail):
    task: Literal["segment"]


class RevenueForecast(Forecast):
    task: Literal["revenue"]


class TriageRequest(Ticket):
    task: Literal["ticket"]
    guard = field_validator("text")(sanitize)


class Prediction(Strict):
    request: Churn | Segment | RevenueForecast | TriageRequest = Field(discriminator="task")


class PredictionResult(Strict):
    result: ChurnResult | RevenueResult | SegmentResult | Triage


class Fetch(Strict):
    todo_id: int = Field(ge=1, le=200)


class TaskFlag(Strict):
    source: str
    completed: bool


class Email(Strict):
    recipient_alias: str = Field(pattern=r"^demo-[a-z][a-z0-9-]{0,34}$")
    subject: str = Field(min_length=1, max_length=120)
    body: str = Field(min_length=1, max_length=1000)
    guard = field_validator("subject", "body")(sanitize)

    @field_validator("subject")
    @classmethod
    def single_line(cls, value):
        if "\n" in value:
            raise ValueError
        return value


class CRM(Customer):
    expected_version: int = Field(ge=0, lt=2147483647)
    status: Literal["review", "contacted"]


class Version(Strict):
    version: int


class Receipt(Strict):
    outbox_id: UUID


class RunRef(Strict):
    run_id: UUID


class Report(Strict):
    objective: str
    summary: str
    status: str
    iterations: int
    operations: list[dict]
    approvals: list[dict]
    completed: list[str]
    failed: list[str]
    remaining: list[str]
    predictions: list[dict]
    citations: list[str]
    usage: dict


@dataclass(frozen=True)
class Tool:
    args: type
    result: type
    description: str
    approval: bool = False

    def schema(self, timeout):
        return dict(description=self.description, arguments=self.args.model_json_schema(),
                    returns=self.result.model_json_schema(), risk="high" if self.approval else "low",
                    role="operator", approval=self.approval, reviewer="reviewer" if self.approval else None,
                    timeout_seconds=3 if self.approval else timeout,
                    error="Sanitized status only. Never retry an effect.")


TOOLS = {
    "query_sales": Tool(Sales, Revenue, "Count retail sale lines and total GBP for the inclusive period"),
    "hybrid_search": Tool(Lookup, Evidence, "Find cited staff policy evidence"),
    "predict": Tool(Prediction, PredictionResult, "Score a registered customer or triage a ticket"),
    "external_fetch": Tool(Fetch, TaskFlag, "Check a demonstration task on JSONPlaceholder"),
    "draft_email": Tool(Email, Email, "Preview a redacted email without delivery"),
    "send_email": Tool(Email, Receipt, "Request reviewer approval for a mock email", True),
    "update_crm": Tool(CRM, Version, "Request reviewer approval for a versioned CRM update", True),
    "summary_report": Tool(RunRef, Report, "Summarize this run from stored observations"),
}


def validate(name, raw):
    if name not in TOOLS:
        raise ValueError("Unknown tool")
    return TOOLS[name].args.model_validate_json(raw)


def execute(state, owner, run_id, name, args):
    spec = TOOLS.get(name)
    if owner != "operator" or not spec or spec.approval:
        raise HTTPException(403)
    if type(args) is not spec.args:
        raise ValueError("Argument mismatch")
    args = validate(name, args.model_dump_json())
    if name == "query_sales":
        with state.db.connect() as conn:
            if not conn.execute("SELECT id FROM customers WHERE id=%s", (args.customer_id,)).fetchone():
                raise HTTPException(404)
            count, total = conn.execute("""SELECT count(*),coalesce(sum(quantity*price),0.00)
                FROM sales WHERE customer_id=%s AND sold_at >= %s AND sold_at < %s::date + 1""",
                (args.customer_id, args.from_date, args.to_date)).fetchone()
        result = Revenue(transactions=count, total=total, from_date=args.from_date, to_date=args.to_date)
    elif name == "hybrid_search":
        data = state.index.search(args.query, k=args.k)
        hits = [dict(h, text=sanitize(h["text"]), section=sanitize(h["section"]),
                     filename=sanitize(h["filename"])) for h in data["hits"]]
        result = Evidence(**dict(data, hits=hits), citations=[citation(h) for h in hits])
    elif name == "predict":
        record = args.request
        pred = (state.tickets.predict(record.text) if record.task == "ticket"
                else state.registry.predict(record.task, record.customer_id))
        result = PredictionResult(result=pred)
    elif name == "external_fetch":
        result = TaskFlag(**todo_flag(args.todo_id))
    elif name == "draft_email":
        result = args
    elif name == "summary_report" and args.run_id == run_id:
        from app.agent.store import report
        with state.db.connect() as conn:
            result = report(conn, run_id, owner)
    else:
        raise HTTPException(403)
    return spec.result.model_validate(result).model_dump(mode="json")
