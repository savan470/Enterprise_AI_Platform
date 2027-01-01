"""Cutoff-safe feature tables and fold-local sklearn preprocessing."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from app.data.sources import HASHES

CUTOFF = pd.Timestamp("2011-11-01")
FEATURES = {
    "churn": ["tenure", "monthly", "total", "contract", "internet"],
    "revenue": ["spend", "frequency", "recency", "month", "country"],
    "segment": ["recency", "frequency", "monetary"],
}
# Approved Phase 1 snapshot. Detect changed labels or split assignments before fitting.
FROZEN = {
    "customers": "fa8585aaf8ca73b05e1eac04bbe278484307ca6326240f771f8c1f9d4a232493",
    "telco_ids": "4d4346780f53ce5d6688f22f0b5ca6fd432f4b516e26f18ee96a4a02baf06812",
    "sales": "0abd83c098c7974e171cfe4ed38eb2ef86f91c2df578628d35d2667bf2eb49f5",
    "retail_ids": "9dc2fc772b28b5c382fda436fa75b2155dd702312e0c510da9490c35dfdf92af",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate_split(rows, parts):
    require(rows.index.is_unique and parts.index.is_unique and not rows.index.hasnans
            and rows.index.sort_values().equals(parts.index.sort_values()),
            "Split IDs must match eligible IDs exactly once")
    return parts.loc[rows.index, "split"]


def load_inputs(root=Path("data/processed")):
    meta = json.loads((root / "manifest.json").read_text())
    require(meta["demo"] is False and meta["seed"] == 42, "Required public seed-42 snapshot")
    for name in ("telco.csv", "retail.xlsx"):
        require(meta["sources"][name]["sha256"] == HASHES[name], "Source mismatch")
    tables = {}
    for name, digest in FROZEN.items():
        file = root / f"{name}.csv"
        require(sha256(file.read_bytes()).hexdigest() == digest, f"Frozen input changed: {name}")
        tables[name] = pd.read_csv(file, index_col="id")
    customers, sales = tables["customers"], tables["sales"]
    require(customers.index.is_unique and set(FEATURES["churn"] + ["churn", "source", "synthetic"])
            <= set(customers), "Invalid customer schema")
    telco = customers.loc[customers.source.eq("telco") & ~customers.synthetic].copy()
    require(telco.churn.isin([True, False]).all() and "telco:demo" not in telco.index, "Invalid labels")
    telco["split"] = validate_split(telco, tables["telco_ids"])
    require(telco.split.value_counts().to_dict() == {"development": 5634, "holdout": 1409},
            "Invalid Telco split")
    require({"customer_id", "invoice", "sold_at", "country", "gross_pence"} <= set(sales),
            "Invalid sales schema")
    retail = customers.index[customers.source.eq("retail") & ~customers.synthetic]
    require(sales.customer_id.isin(retail).all() and sales.gross_pence.gt(0).all(),
            "Unmatched or invalid sale")
    sales["sold_at"] = pd.to_datetime(sales.sold_at, errors="raise")
    split = validate_split(sales, tables["retail_ids"])
    expected = np.select([sales.sold_at < CUTOFF, sales.sold_at < "2011-12-01"],
                         ["history", "holdout"], default="excluded")
    require(sales.sold_at.notna().all() and (split == expected).all(), "Retail dates disagree with split")
    return telco, sales.loc[split != "excluded"], customers.loc[
        customers.source == "telco", FEATURES["churn"]]


def history_features(sales, cutoff):
    """Features for every previously seen customer. Never use a future dimension row."""
    past = sales.loc[sales.sold_at < cutoff].sort_values("sold_at", kind="stable")
    last = past.drop_duplicates("customer_id", keep="last").set_index("customer_id")
    recent = past.loc[past.sold_at >= cutoff - pd.Timedelta(days=90)].groupby("customer_id")
    result = pd.DataFrame(index=last.index)
    result["spend"] = recent.gross_pence.sum().reindex(last.index, fill_value=0) / 100
    result["frequency"] = recent.invoice.nunique().reindex(last.index, fill_value=0)
    result["recency"] = (cutoff - last.sold_at.dt.normalize()).dt.days
    result["month"] = cutoff.month
    result["country"] = last.country
    return result


def month_gross(sales, start, index):
    window = sales.sold_at.between(start, start + pd.offsets.MonthBegin(), inclusive="left")
    return sales.loc[window].groupby("customer_id").gross_pence.sum().reindex(index, fill_value=0) / 100


def revenue_table(sales):
    snapshots = []
    for date in pd.date_range("2011-05-01", CUTOFF, freq="MS"):
        frame = history_features(sales, date)
        frame["baseline"] = month_gross(sales, date - pd.offsets.MonthBegin(), frame.index)
        frame["target"] = month_gross(sales, date, frame.index)
        snapshots.append(frame)
    return pd.concat(snapshots)


def rolling(months):
    for month in (7, 8, 9):
        yield np.flatnonzero(months < month), np.flatnonzero(months == month)


def rfm(sales):
    past = sales.loc[sales.sold_at < CUTOFF].groupby("customer_id")
    return pd.DataFrame({
        "recency": (CUTOFF - past.sold_at.max().dt.normalize()).dt.days,
        "frequency": past.invoice.nunique(),
        "monetary": past.gross_pence.sum() / 100,
    })


def interactions(frame):
    if "tenure" in frame:
        return frame.assign(log_tenure=np.log1p(frame.tenure), tenure_charge=frame.tenure * frame.monthly)
    return frame.assign(log_spend=np.log1p(frame.spend), spend_frequency=frame.spend * frame.frequency)


def pipeline(task, estimator):
    categories = {"churn": ["contract", "internet"], "revenue": ["country"], "segment": []}[task]
    numeric = [name for name in FEATURES[task] if name not in categories]
    steps = []
    if task != "segment":
        steps.append(("engineer", FunctionTransformer(interactions)))
        numeric += ["log_tenure", "tenure_charge"] if task == "churn" else ["log_spend", "spend_frequency"]
    numbers = [("impute", SimpleImputer(strategy="median"))]
    if task == "segment":
        numbers.append(("log", FunctionTransformer(np.log1p, inverse_func=np.expm1)))
    numbers.append(("scale", StandardScaler()))
    transforms = [("numbers", Pipeline(numbers), numeric)]
    if categories:
        transforms.append(("categories", Pipeline([
            ("impute", SimpleImputer(strategy="most_frequent")),
            ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]), categories))
    return Pipeline(steps + [("transform", ColumnTransformer(transforms)), ("model", estimator)])
