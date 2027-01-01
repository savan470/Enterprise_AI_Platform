"""Run once from the project root. Inference never enters this module."""
import argparse
from datetime import datetime, timezone
import json
import subprocess
import sys

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold
from threadpoolctl import threadpool_limits

from app.data.sources import HASHES
from app.ml.features import (CUTOFF, FEATURES, FROZEN, history_features, load_inputs,
                             require, revenue_table, rfm)
from app.ml.registry import ROOT, dependencies, digest, outputs, save_bundle, verify
from app.ml.training import (evaluate_churn, evaluate_revenue, fit_churn, fit_revenue,
                             fit_segments)


def train(seed):
    telco, sales, churn_records = load_inputs()
    rows = revenue_table(sales)
    segments = rfm(sales)
    version = datetime.now(timezone.utc).strftime("ml-%Y%m%dT%H%M%S%fZ")
    folder = ROOT / version
    folder.mkdir(parents=True)
    print("Training", version, flush=True)
    plots = {}
    classifiers, churn = fit_churn(telco, seed, folder)
    regressors, revenue = fit_revenue(rows, seed, folder)
    clusterer, segment = fit_segments(segments, seed, folder, plots)
    choices = {key: result["selected"] for key, result in
               [("churn", churn), ("revenue", revenue), ("segment", segment)]}
    (folder / "selection.json").write_text(json.dumps(choices, indent=2))
    print("Validation choices frozen", choices, flush=True)
    evaluate_churn(telco, classifiers, churn, plots)
    evaluate_revenue(rows, regressors, revenue, plots)
    chosen = {
        "churn": (classifiers[choices["churn"]], churn_records),
        "revenue": (regressors[choices["revenue"]], rows.loc[rows.month == 11, FEATURES["revenue"]]),
        "segment": (clusterer, segments),
    }
    labels = [p["description"] for p in segment["profiles"]]
    models = {}
    parity = {}
    for task, (model, records) in chosen.items():
        models[task] = save_bundle(folder, task, model, records, labels if task == "segment" else None)
        parity[task] = outputs(task, model, records)
    np.savez_compressed(folder / "parity.npz", **parity)
    np.savez_compressed(folder / "diagnostics.npz", **plots)
    metrics = dict(version=version, churn=churn, revenue=revenue, segment=segment)
    (folder / "metrics.json").write_text(json.dumps(metrics, indent=2, allow_nan=False))
    manifest = dict(version=version, dependencies=dependencies(), seed=seed, models=models,
                    selected=choices, cutoff="2011-11-01", input_sha256=FROZEN,
                    source_sha256={k: HASHES[k] for k in ("telco.csv", "retail.xlsx")},
                    files={p.name: digest(p) for p in sorted(folder.iterdir())})
    content = json.dumps(manifest, indent=2)
    (folder / "manifest.json").write_text(content)
    # Validate the candidate in a separate interpreter before atomic promotion.
    pending = ROOT / f"{version}.pending"
    pending.write_text(content)
    subprocess.run([sys.executable, "-m", "scripts.train_ml", "--verify", "--candidate", version],
                   check=True)
    pending.replace(ROOT / "manifest.json")
    print("Published", version)


def audit_splits(registry):
    """Recheck membership and rebuild serving frames without any November sales."""
    folder = ROOT / registry.version
    telco, sales, serving = load_inputs()
    assignments = pd.read_csv(folder / "churn_folds.csv", index_col="id")
    pd.testing.assert_series_equal(assignments.split, telco.split)
    dev = telco.loc[telco.split == "development"]
    expected = pd.Series(0, index=telco.index, name="validation_fold")
    cv = StratifiedKFold(3, shuffle=True, random_state=registry.manifest["seed"])
    for i, (_, valid) in enumerate(cv.split(dev, dev.churn.astype(int)), 1):
        expected.loc[dev.index[valid]] = i
    pd.testing.assert_series_equal(assignments.validation_fold, expected)
    pd.testing.assert_frame_equal(registry.loaded["churn"]["records"], serving)
    history = sales.loc[sales.sold_at < CUTOFF]
    folds = pd.read_csv(folder / "revenue_folds.csv")
    require(not folds.duplicated(["month", "customer_id"]).any(), "Duplicate customer-month")
    require(set(folds.month) == set(range(5, 12)), "Unexpected month")
    for cutoff in pd.date_range("2011-05-01", CUTOFF, freq="MS"):
        actual = set(folds.loc[folds.month == cutoff.month, "customer_id"])
        eligible = set(history.loc[history.sold_at < cutoff, "customer_id"])
        require(actual == eligible, "Incorrect snapshot eligibility")
    require((folds.split == np.where(folds.month == 11, "holdout", "development")).all(),
            "Incorrect revenue split")
    for i, month in enumerate((7, 8, 9), 1):
        expected = np.select([folds.month < month, folds.month == month],
                             ["train", "validation"], default="unused")
        require((folds[f"fold_{i}"] == expected).all(), "Incorrect chronological fold")
    pd.testing.assert_frame_equal(registry.loaded["revenue"]["records"], history_features(history, CUTOFF))
    pd.testing.assert_frame_equal(registry.loaded["segment"]["records"], rfm(history))
    print("Frozen IDs, all folds and pre-cutoff serving frames matched")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, choices=[42], default=42)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--candidate")
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        if args.verify:
            audit_splits(verify(ROOT, args.candidate))
        else:
            train(args.seed)


if __name__ == "__main__":
    main()
