"""Normalize the four populations without inventing cross-source keys."""
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256

import pandas as pd

from app.security.redaction import redact


def text(series):
    return series.astype("string").str.strip().replace("", pd.NA)


def number(series):
    return pd.to_numeric(text(series), errors="coerce").replace(
        [float("inf"), -float("inf")], pd.NA)


def integer(series):
    values = number(series)
    return values.where((values % 1 == 0) & values.between(0, 2147483647)).astype("Int64")


def ticket_id(body):
    normalized = " ".join(body.casefold().split())
    return sha256(normalized.encode()).hexdigest()


class Normalizer:
    def __init__(self):
        self.issues = []
        self.counts = {}

    def flag(self, name, rule, mask):
        rows = mask.fillna(False)
        self.counts[f"{name}.{rule}"] = int(rows.sum())
        self.issues.append(pd.DataFrame({"source": name, "ordinal": rows.index[rows] + 1,
                                         "reason": rule}))

    def dimension(self, name, frame, required):
        invalid = frame[required].isna().any(axis=1)
        self.flag(name, "missing key or label", invalid)
        clean = frame.loc[~invalid]
        duplicates = clean.duplicated(["id", "category", "intent"] if name == "bitext" else None)
        self.flag(name, "exact duplicate", duplicates)
        clean = clean.loc[~duplicates]
        conflict = clean.id.duplicated(keep=False)
        self.flag(name, "conflicting key", conflict)
        return clean.loc[~conflict].copy()

    def telco(self, raw):
        key = text(raw.customerID)
        data = pd.DataFrame({
            "id": "telco:" + key.where(key.str.fullmatch(r"[A-Za-z0-9_-]{1,74}")),
            "source": "telco", "tenure": integer(raw.tenure),
            "monthly": number(raw.MonthlyCharges), "total": number(raw.TotalCharges),
            "contract": text(raw.Contract), "internet": text(raw.InternetService),
            "churn": text(raw.Churn).str.lower().map({"yes": True, "no": False}),
            "synthetic": False,
        })
        for field, original in [("tenure", raw.tenure), ("monthly", raw.MonthlyCharges),
                                ("total", raw.TotalCharges)]:
            self.flag("telco", "invalid " + field, data[field].isna() & text(original).notna())
        return self.dimension("telco", data, ["id", "churn"])

    def employees(self, raw):
        data = pd.DataFrame({
            "id": "hr:" + integer(raw.EmployeeNumber).astype("string"),
            "department": text(raw.Department), "role": text(raw.JobRole), "synthetic": True,
        })
        return self.dimension("hr", data, ["id", "department", "role"])

    def tickets(self, raw):
        body = text(raw.instruction).str.replace(r"\s+", " ", regex=True)
        data = pd.DataFrame({
            "id": body.map(ticket_id, na_action="ignore"),
            "body_redacted": body.map(redact, na_action="ignore"),
            "category": text(raw.category), "intent": text(raw.intent), "synthetic": True,
        })
        return self.dimension("bitext", data, ["id", "body_redacted", "category", "intent"])

    def retail(self, raw, digest):
        customer = integer(raw.CustomerID)
        qty = number(raw.Quantity)
        price = number(raw.UnitPrice)
        # Apply the PostgreSQL numeric(12,2) scale before eligibility checks.
        pence = price.map(lambda p: int((Decimal(str(p)) * 100).to_integral_value(
            rounding=ROUND_HALF_UP)), na_action="ignore")
        lines = pd.DataFrame({
            "customer_id": "retail:" + customer.where(customer > 0).astype("string"),
            "invoice": text(raw.InvoiceNo), "sku": text(raw.StockCode),
            "sold_at": pd.to_datetime(raw.InvoiceDate, errors="coerce"),
            "quantity": qty, "price": price, "country": text(raw.Country),
        })
        dimension = (lines.dropna(subset=["customer_id"]).sort_values("sold_at")
                     .drop_duplicates("customer_id")[["customer_id", "country"]]
                     .rename(columns={"customer_id": "id"}).assign(source="retail", synthetic=False))
        rules = {
            "missing customer": lines.customer_id.isna(),
            "invalid date or fields": lines[["sold_at", "invoice", "sku", "country"]].isna().any(axis=1),
            "cancelled": lines.invoice.str.upper().str.startswith("C"),
            "invalid or nonpositive quantity": qty.isna() | (qty <= 0) | (qty % 1 != 0),
            "invalid or nonpositive price": price.isna() | (price <= 0),
            "positive price below penny precision": (price > 0) & (pence == 0),
        }
        for reason, mask in rules.items():
            self.flag("retail", reason, mask)
        excluded = pd.DataFrame(rules).fillna(False).any(axis=1)
        self.counts["retail.excluded total"] = int(excluded.sum())
        sales = lines.loc[~excluded].copy()
        self.flag("retail", "identical line retained", sales.duplicated(keep=False))
        sales["id"] = digest + ":" + (sales.index + 1).astype(str)
        sales["quantity"] = sales.quantity.astype(int)
        sales["pence"] = pence.loc[sales.index].astype("int64")
        sales["price"] = sales.pence / 100
        sales["gross_pence"] = sales.quantity * sales.pence
        return dimension, sales


def reconcile(customers, sales, demo_tickets, employees):
    inner = sales.merge(customers[["id"]].rename(columns={"id": "customer_id"}),
                        on="customer_id", how="inner", validate="many_to_one")
    totals = inner.groupby("customer_id", as_index=False).gross_pence.sum()
    left = customers.merge(totals, how="left", left_on="id", right_on="customer_id",
                           validate="one_to_one")
    left["gross_pence"] = left.gross_pence.fillna(0).astype("int64")
    outer = demo_tickets.merge(employees, left_on="assignee", right_on="id",
                               how="outer", indicator=True, validate="many_to_one")
    gross = int(sales.gross_pence.sum())
    if (len(inner) != len(sales) or len(left) != len(customers)
            or gross != inner.gross_pence.sum() or gross != left.gross_pence.sum()):
        raise ValueError("Retail join lost or multiplied data")
    audit = dict(input_lines=len(sales), inner_lines=len(inner), left_customers=len(left),
                 zero_customers=int(left.gross_pence.eq(0).sum()),
                 gross_pence=gross, inner_pence=int(inner.gross_pence.sum()),
                 left_pence=int(left.gross_pence.sum()),
                 outer=outer["_merge"].value_counts().to_dict())
    return left, outer, audit
