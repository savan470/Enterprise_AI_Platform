import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.model_selection import cross_validate, StratifiedKFold

from app.ml.features import (CUTOFF, FEATURES, history_features, pipeline, revenue_table, rfm,
                             rolling, validate_split)
from app.ml.training import evaluate_churn, evaluate_revenue, fit_churn, fit_revenue, fit_segments


def sales():
    return pd.DataFrame({
        "customer_id": ["retail:1"] * 5 + ["retail:2", "retail:3"],
        "sold_at": pd.to_datetime(["2011-05-01", "2011-08-03", "2011-10-31",
                                   "2011-11-01", "2011-12-01", "2011-11-02", "2011-02-01"]),
        "country": ["A", "B", "C", "future", "future", "future", "D"],
        "invoice": [1, 2, 2, 3, 4, 5, 6],
        "gross_pence": [200, 500, 600, 700, 800, 999, 125],
    })


def test_future_sentinel_and_boundaries():
    df = sales()
    past = df[df.sold_at < CUTOFF]
    nov = history_features(df, CUTOFF)
    pd.testing.assert_frame_equal(nov, history_features(past, CUTOFF))
    pd.testing.assert_frame_equal(rfm(df), rfm(past))
    assert nov.loc["retail:1"].to_list() == [11, 1, 1, 11, "C"]
    assert rfm(df).loc["retail:1"].to_list() == [1, 2, 13]
    assert nov.loc["retail:3", "spend"] == 0
    assert "retail:2" not in nov.index
    df.loc[df.sold_at >= CUTOFF, "gross_pence"] *= 1000
    pd.testing.assert_frame_equal(nov, history_features(df, CUTOFF))
    pd.testing.assert_frame_equal(rfm(df), rfm(past))


def test_forecast_month_and_rolling_folds():
    table = revenue_table(sales())
    november = table.loc[table.month == 11]
    assert november.loc["retail:1", ["baseline", "target"]].tolist() == [6, 7]
    assert november.loc["retail:3", "target"] == 0
    assert table.month.max() == 11
    for month, (train, valid) in enumerate(rolling(table.month), 7):
        assert table.iloc[train].month.max() < month
        assert set(table.iloc[valid].month) == {month}
        assert not set(train) & set(valid)


@pytest.mark.parametrize("ids", [["a", "a"], ["a"], ["a", "c"], ["a", "b", "d"]])
def test_split_rejects_duplicate_missing_or_foreign_ids(ids):
    with pytest.raises(ValueError, match="Split IDs"):
        validate_split(pd.DataFrame(index=["a", "b"]), pd.DataFrame({"split": "test"}, index=ids))


def telco():
    return pd.DataFrame({
        "tenure": np.arange(48, dtype=float), "monthly": np.arange(48) + 12.,
        "total": np.arange(48) * 25., "contract": ["A", "B"] * 24, "internet": ["Y", "N"] * 24,
        "churn": [0, 1] * 24, "split": ["development"] * 42 + ["holdout"] * 6,
    }, index=pd.Index([f"telco:{i}" for i in range(48)], name="id"))


def test_preprocessing_fits_only_fold_training_rows():
    data = telco()
    data.iloc[1, 0] = np.nan
    x = data[FEATURES["churn"]]
    folds = list(StratifiedKFold(3).split(x, data.churn))
    result = cross_validate(pipeline("churn", LogisticRegression()), x, data.churn,
                            cv=folds, return_estimator=True)
    for (train, valid), fitted in zip(folds, result["estimator"]):
        transformer = fitted.named_steps["transform"]
        imputer = transformer.named_transformers_["numbers"].named_steps["impute"]
        assert imputer.statistics_[0] == x.iloc[train].tenure.median()
        example = x.iloc[valid[:1]].copy()
        example.loc[:, ["tenure", "monthly"]] = np.nan
        example["internet"] = "new value"
        example["contract"] = np.nan
        assert np.isfinite(fitted.predict_proba(example)).all()
        assert set(fitted.feature_names_in_) == set(FEATURES["churn"])


def test_unseen_country_and_numeric_gaps():
    x = history_features(sales(), CUTOFF)
    fitted = pipeline("revenue", Ridge()).fit(x, [3, 2])
    assert np.isfinite(fitted.predict(x.assign(spend=np.nan, country="new"))).all()


def test_development_search_never_touches_holdout(tmp_path):
    frame = telco()
    frame.loc[frame.split == "holdout", "tenure"] = np.inf
    models, results = fit_churn(frame, 42, tmp_path)
    assert len(models) == 4
    assert results["selected"] == max(results["results"], key=lambda k: results["results"][k]["cv"])
    ids = pd.read_csv(tmp_path / "churn_folds.csv")
    assert set(ids.loc[ids.split == "holdout", "validation_fold"]) == {0}
    assert set(ids.loc[ids.split == "development", "validation_fold"]) == {1, 2, 3}
    for model in models.values():
        assert not {"churn", "id", "split"}.intersection(model.feature_names_in_)
    diagnostic = {}
    evaluate_churn(telco(), models, results, diagnostic)
    assert results["support"] == [3, 3]
    for row in results["results"].values():
        assert np.sum(row["matrix"]) == 6
        assert 0 <= row["auc"] <= 1
    rows = revenue_table(sales())
    # Provide varying development labels in each fold, even in this tiny fixture.
    rows["target"] = np.arange(len(rows), dtype=float)
    rows.loc[rows.month == 11, "target"] = np.inf
    models, results = fit_revenue(rows, 42, tmp_path)
    assert len(models) == 3
    assert results["selected"] == min(results["results"], key=lambda k: results["results"][k]["cv"])
    for model in models.values():
        assert not {"target", "baseline", "customer_id"}.intersection(model.feature_names_in_)
    evaluate_revenue(revenue_table(sales()), models, results, diagnostic)
    assert results["results"]["Previous month"]["mae"] == .5
    assert (diagnostic["Ridge_prediction"] >= 0).all()


def test_cluster_selection_and_assignment(tmp_path):
    records = pd.DataFrame(np.random.default_rng(42).uniform(1, 100, (50, 3)),
                           columns=FEATURES["segment"])
    plots = {}
    model, result = fit_segments(records, 42, tmp_path, plots)
    assert [row["k"] for row in result["candidates"]] == list(range(2, 9))
    assert len(result["profiles"]) == result["selected"]
    assert sum(p["customers"] for p in result["profiles"]) == len(records)
    np.testing.assert_array_equal(model.predict(records), plots["labels"])
