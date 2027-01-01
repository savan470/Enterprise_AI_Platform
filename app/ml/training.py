"""Offline model comparison. Freeze winners before evaluating any test predictions."""
from time import perf_counter

import numpy as np
import pandas as pd
from sklearn import metrics
from sklearn.cluster import KMeans
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import Lasso, LinearRegression, LogisticRegression, Ridge
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from app.ml.features import FEATURES, pipeline, rolling


def identity(values):
    return values


def nonnegative(values):
    return np.maximum(values, 0)


def candidates(task, seed):
    if task == "churn":
        return {
            "Logistic regression": (LogisticRegression(max_iter=2000, random_state=seed),
                                    {"model__C": [0.1, 1]}),
            "Decision tree": (DecisionTreeClassifier(random_state=seed), {"model__max_depth": [4, 8]}),
            "Random forest": (RandomForestClassifier(n_estimators=100, n_jobs=1, random_state=seed),
                              {"model__max_depth": [6, 12]}),
            "XGBoost": (XGBClassifier(n_estimators=80, n_jobs=1, random_state=seed,
                                     tree_method="hist"), {"model__max_depth": [3, 5]}),
        }
    # Gross sales cannot be negative. Apply the same floor in CV, evaluation and serving.
    return {name: (TransformedTargetRegressor(regressor=model, func=identity,
                                              inverse_func=nonnegative), params)
            for name, model, params in [
                ("Linear regression", LinearRegression(), {"model__regressor__fit_intercept": [True, False]}),
                ("Ridge", Ridge(), {"model__regressor__alpha": [0.1, 1, 10]}),
                ("Lasso", Lasso(max_iter=20000), {"model__regressor__alpha": [0.1, 1, 10]}),
            ]}


def search(task, x, y, folds, seed):
    results, models = {}, {}
    score = "f1" if task == "churn" else "neg_mean_absolute_error"
    for name, (model, grid) in candidates(task, seed).items():
        start = perf_counter()
        cv = GridSearchCV(pipeline(task, model), grid, scoring=score, cv=folds, n_jobs=1,
                          refit=True, error_score="raise")
        cv.fit(x, y)
        seconds = perf_counter() - start
        models[name] = cv.best_estimator_
        validation = [abs(float(cv.cv_results_[f"split{i}_test_score"][cv.best_index_]))
                      for i in range(len(folds))]
        results[name] = dict(cv=float(np.mean(validation)), folds=validation,
                             seconds=seconds, best=cv.best_params_, grid=grid)
    choose = max if task == "churn" else min
    winner = choose(results, key=lambda name: results[name]["cv"])
    return models, {"selected": winner, "results": results}


def fit_churn(telco, seed, folder):
    dev = telco.loc[telco.split == "development"]
    x, y = dev[FEATURES["churn"]], dev.churn.astype(int)
    folds = list(StratifiedKFold(3, shuffle=True, random_state=seed).split(x, y))
    membership = telco[["split"]].copy()
    membership["validation_fold"] = 0
    for i, (_, valid) in enumerate(folds, 1):
        membership.loc[dev.index[valid], "validation_fold"] = i
    membership.to_csv(folder / "churn_folds.csv")
    models, result = search("churn", x, y, folds, seed)
    result.update(development=len(dev), holdout=len(telco)-len(dev), threshold=0.5,
                  class_order=[0, 1], seed=seed)
    return models, result


def fit_revenue(rows, seed, folder):
    dev = rows.loc[rows.month < 11]
    folds = list(rolling(dev.month))
    membership = rows[["month"]].copy()
    for i, (train, valid) in enumerate(folds, 1):
        column = f"fold_{i}"
        membership[column] = "unused"
        membership.iloc[train, -1] = "train"
        membership.iloc[valid, -1] = "validation"
    membership["split"] = np.where(rows.month == 11, "holdout", "development")
    membership.to_csv(folder / "revenue_folds.csv")
    models, result = search("revenue", dev[FEATURES["revenue"]], dev.target, folds, seed)
    result.update(development=len(dev), holdout=len(rows)-len(dev),
                  snapshots=rows.groupby("month").size().to_dict(),
                  fold_sizes=[[len(t), len(v)] for t, v in folds])
    return models, result


def evaluate_churn(telco, models, result, plots):
    test = telco.loc[telco.split == "holdout"]
    truth = test.churn.astype(int)
    result["support"] = np.bincount(truth).tolist()
    result["importance"] = {}
    for name, model in models.items():
        prob = model.predict_proba(test[FEATURES["churn"]])[:, 1]
        pred = prob >= 0.5
        fpr, tpr, _ = metrics.roc_curve(truth, prob)
        plots[name + "_roc"] = np.array([fpr, tpr])
        result["results"][name].update(
            accuracy=metrics.accuracy_score(truth, pred),
            precision=metrics.precision_score(truth, pred, zero_division=0),
            recall=metrics.recall_score(truth, pred, zero_division=0),
            f1=metrics.f1_score(truth, pred, zero_division=0),
            auc=metrics.roc_auc_score(truth, prob),
            matrix=metrics.confusion_matrix(truth, pred, labels=[0, 1]).tolist())
        fitted = model.named_steps["model"]
        labels = model.named_steps["transform"].get_feature_names_out()
        weights = fitted.coef_[0] if hasattr(fitted, "coef_") else fitted.feature_importances_
        result["importance"][name] = {k.split("__", 1)[1]: float(v) for k, v in zip(labels, weights)}


def evaluate_revenue(rows, models, result, plots):
    test = rows.loc[rows.month == 11]
    plots["actual"] = test.target.to_numpy()
    for name, model in {**models, "Previous month": None}.items():
        pred = test.baseline.to_numpy() if model is None else model.predict(test[FEATURES["revenue"]])
        plots[name + "_prediction"] = pred
        result["results"].setdefault(name, {}).update(
            mae=metrics.mean_absolute_error(test.target, pred),
            rmse=metrics.root_mean_squared_error(test.target, pred),
            r2=metrics.r2_score(test.target, pred))


def fit_segments(frame, seed, folder, plots):
    size = min(2000, len(frame))
    sample = np.random.default_rng(seed).choice(len(frame), size, replace=False)
    candidates, models = [], []
    for k in range(2, 9):
        model = pipeline("segment", KMeans(n_clusters=k, n_init=10, random_state=seed)).fit(frame)
        models.append(model)
        km = model.named_steps["model"]
        transformed = model.named_steps["transform"].transform(frame)
        score = metrics.silhouette_score(transformed[sample], km.labels_[sample])
        candidates.append(dict(k=k, inertia=km.inertia_, silhouette=score))
    # Largest normalized distance below the end-to-end inertia chord.
    # Break near ties (within .05 of the largest gap) by silhouette.
    inertia = np.array([row["inertia"] for row in candidates])
    gap = np.linspace(1, 0, len(inertia)) - (inertia - inertia[-1]) / np.ptp(inertia)
    for row, value in zip(candidates, gap):
        row["elbow_gap"] = float(value)
    chosen = max((i for i in range(len(models)) if gap[i] >= gap.max() - .05),
                 key=lambda i: candidates[i]["silhouette"])
    model = models[chosen]
    km = model.named_steps["model"]
    labels = km.labels_
    frame.assign(cluster=labels, sampled=np.isin(np.arange(len(frame)), sample)).to_csv(
        folder / "segment_members.csv")
    inverse = model.named_steps["transform"].named_transformers_["numbers"]
    centers = inverse.named_steps["scale"].inverse_transform(km.cluster_centers_)
    profiles = []
    for i, (days, freq, amount) in enumerate(np.expm1(centers)):
        group = frame.iloc[labels == i]
        activity = "Recent" if days <= 30 else "Cooling" if days <= 90 else "Dormant"
        repeat = "frequent" if freq >= 5 else "repeat" if freq >= 1.5 else "occasional"
        spend = "high spend" if amount >= frame.monetary.quantile(.75) else "typical spend"
        profiles.append(dict(cluster=i, customers=len(group), recency=days,
                             frequency=freq, monetary=amount, means=group.mean().to_dict(),
                             description=f"{activity} {repeat} buyers, {spend}"))
    plots.update(rfm=frame.to_numpy(), labels=labels)
    return model, dict(selected=chosen+2, sample=size, customers=len(frame), seed=seed,
                       n_init=10, candidates=candidates, profiles=profiles)
