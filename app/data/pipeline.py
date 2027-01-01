from hashlib import sha256
import json
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from app.data.clean import Normalizer, reconcile
from app.data.enrichment import Enricher
from app.data.sources import read_sources


def fixtures():
    """Explicit smoke inputs only. Never substitute these after a download failure."""
    frames = {
        "telco": pd.DataFrame({
            "customerID": [f"sample-{i}" for i in range(10)], "tenure": range(10),
            "MonthlyCharges": range(50, 60), "TotalCharges": range(100, 110),
            "Contract": ["Monthly", "Annual"] * 5, "InternetService": "DSL",
            "Churn": ["Yes", "No"] * 5,
        }),
        "retail": pd.DataFrame({
            "CustomerID": [1, 2], "InvoiceNo": ["I1", "C2"], "StockCode": "SKU",
            "Quantity": [2, -1], "UnitPrice": 3.5, "Country": "UK",
            "InvoiceDate": "2011-01-01",
        }),
        "hr": pd.DataFrame({"EmployeeNumber": [1], "Department": ["Support"], "JobRole": ["Agent"]}),
        "bitext": pd.DataFrame({
            "instruction": ["Check delivery", "Request refund"], "category": ["ORDER", "REFUND"],
            "intent": ["track", "refund"],
        }),
    }
    manifest = {}
    for name, frame in frames.items():
        key = name + (".xlsx" if name == "retail" else ".csv")
        manifest[key] = dict(source_type="demo fixture", rows=len(frame), url=None,
                             fetched_utc=None, license="local fixture",
                             sha256=sha256(frame.to_csv(index=False).encode()).hexdigest())
    return frames, manifest


def split_ids(telco, sales, tickets, seed):
    dev, test = train_test_split(telco.id, test_size=0.2, random_state=seed,
                                 stratify=telco.churn)
    parts = pd.concat([dev.to_frame().assign(split="development"),
                       test.to_frame().assign(split="holdout")])
    retail = sales[["id"]].copy()
    retail["split"] = "history"
    retail.loc[sales.sold_at >= "2011-11-01", "split"] = "holdout"
    retail.loc[sales.sold_at >= "2011-12-01", "split"] = "excluded"
    # Preserve the unsampled ticket population. Template grouping belongs to Phase 3.
    return {"telco": parts, "retail": retail, "bitext": tickets[["id"]].assign(split="candidate")}


def prepare(raw: Path, output: Path, seed=42, offline=False, demo=False):
    frames, sources = fixtures() if demo else read_sources(raw, offline)
    output.mkdir(parents=True, exist_ok=True)
    clean = Normalizer()
    telco = clean.telco(frames["telco"])
    hr = clean.employees(frames["hr"])
    tickets = clean.tickets(frames["bitext"])
    retail, sales = clean.retail(frames["retail"], sources["retail.xlsx"]["sha256"])
    if any(frame.empty for frame in (telco, hr, tickets, retail, sales)):
        raise ValueError("No usable data for a required table")
    splits = split_ids(telco, sales, tickets, seed)

    demo_customer = pd.DataFrame([dict(
        id="telco:demo", source="telco", tenure=12, monthly=75.0, total=900.0,
        contract="Month-to-month", internet="DSL", synthetic=True,
    )])
    task = Enricher(output / "todo.json").task(offline)
    demo_ticket = pd.DataFrame([dict(
        id="demo:ticket", customer_id="telco:demo", assignee=hr.id.min(),
        body_redacted="Please check the demo invoice.", synthetic=True,
        task_completed=task["completed"], task_status=task["status"],
    )])
    left, outer, joins = reconcile(retail, sales, demo_ticket, hr)
    customers = pd.concat([telco, retail, demo_customer], ignore_index=True)
    if not customers.id.is_unique:
        raise ValueError("Customer key collision with demo or retail namespace")
    tables = dict(customers=customers, employees=hr, sales=sales,
                  tickets=pd.concat([tickets, demo_ticket], ignore_index=True))
    for name, frame in tables.items():
        frame.to_csv(output / f"{name}.csv", index=False)
    for name, frame in splits.items():
        frame.to_csv(output / f"{name}_ids.csv", index=False)
    left.to_csv(output / "retail_totals.csv", index=False)
    outer.to_csv(output / "staff_assignment.csv", index=False)
    pd.concat(clean.issues).to_csv(output / "quarantine.csv", index=False)
    manifest = dict(seed=seed, demo=demo, sources=sources, task=task, joins=joins,
                    cleaning=clean.counts, counts=dict(telco=len(telco), retail=len(retail),
                    employees=len(hr), tickets=len(tickets), sales=len(sales)))
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return tables, manifest
