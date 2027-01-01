import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from app.ml import features
from app.ml.registry import digest
from app.ml.report import draw, markdown


def test_snapshot_integrity_and_demo_isolation(tmp_path, monkeypatch):
    # Use the approved split dimensions with distinct fixture IDs and no real records.
    parts = pd.DataFrame({
        "id": [f"telco:test-{i}" for i in range(7043)],
        "split": ["development"] * 5634 + ["holdout"] * 1409,
    })
    extra = pd.Series(["telco:demo", "retail:1"])
    ids = pd.concat([parts.id, extra], ignore_index=True)
    customers = pd.DataFrame({
        "id": ids, "source": ids.str.split(":").str[0], "synthetic": ids.eq("telco:demo"),
        "churn": np.arange(len(ids)) % 2 == 0, "tenure": 1, "monthly": 2,
        "total": 2, "contract": "Annual", "internet": "DSL",
    })
    sales = pd.DataFrame({
        "id": ["a", "b", "c"], "customer_id": "retail:1", "country": "UK",
        "gross_pence": 100, "invoice": [1, 2, 3],
        "sold_at": ["2011-10-31", "2011-11-01", "2011-12-01"],
    })
    retail_ids = pd.DataFrame({"id": sales.id, "split": ["history", "holdout", "excluded"]})
    meta = {"seed": 42, "demo": False, "sources": {
        name: {"sha256": features.HASHES[name]} for name in ("telco.csv", "retail.xlsx")}}
    (tmp_path / "manifest.json").write_text(json.dumps(meta))
    tables = {"customers": customers, "sales": sales, "telco_ids": parts, "retail_ids": retail_ids}
    for name, frame in tables.items():
        path = tmp_path / (name + ".csv")
        frame.to_csv(path, index=False)
        monkeypatch.setitem(features.FROZEN, name, digest(path))
    train, lines, serving = features.load_inputs(tmp_path)
    assert "telco:demo" in serving.index and "telco:demo" not in train.index
    assert "churn" not in serving and "id" not in serving
    assert list(lines.index) == ["a", "b"]
    path = tmp_path / "retail_ids.csv"
    retail_ids.assign(split="history").to_csv(path, index=False)
    with pytest.raises(ValueError, match="Frozen input"):
        features.load_inputs(tmp_path)
    monkeypatch.setitem(features.FROZEN, "retail_ids", digest(path))
    with pytest.raises(ValueError, match="dates disagree"):
        features.load_inputs(tmp_path)


def test_saved_comparison_tables_and_figures(tmp_path):
    # The public aggregate report is checked in. Local training artifacts are optional.
    reports = Path(__file__).resolve().parents[2] / "reports"
    metrics = json.loads((reports / "ml_metrics.json").read_text(encoding="utf-8"))
    assert markdown(metrics) == (reports / "ml.md").read_text(encoding="utf-8")
    assert metrics["version"] == metrics["manifest"]["version"]
    plots = {"actual": np.array([0, 10, 100]), "rfm": np.ones((4, 3)), "labels": np.arange(4)}
    for name in metrics["churn"]["results"]:
        plots[name + "_roc"] = np.array([[0, 1], [0, 1]])
    for name in metrics["revenue"]["results"]:
        plots[name + "_prediction"] = np.array([1, 20, 50])
    draw(metrics, plots, tmp_path)
    assert {p.stem for p in tmp_path.glob("*.png")} == {
        "roc", "confusion", "importance", "revenue", "elbow", "segments"}
