"""Load only trusted, local, versioned Phase 2 artifacts at startup."""
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
import re
import threading

import joblib
import numpy as np
from pydantic import BaseModel, Field

from app.ml.features import FEATURES, require

ROOT = Path("artifacts/ml")


class ChurnResult(BaseModel):
    probability: float = Field(ge=0, le=1)
    label: bool
    threshold: float
    model_version: str


class RevenueResult(BaseModel):
    gross_gbp: float = Field(ge=0, allow_inf_nan=False)
    model_version: str


class SegmentResult(BaseModel):
    cluster: int = Field(ge=0)
    description: str
    model_version: str


def dependencies():
    return {"python": platform.python_version(), **{
        name: version(name) for name in ("scikit-learn", "numpy", "scipy", "pandas", "xgboost", "joblib")
    }}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save_bundle(directory, task, model, records, descriptions=None):
    fields = FEATURES[task]
    require(list(records) == fields and records.index.is_unique, "Invalid serving schema")
    bundle = dict(version=directory.name, task=task, model=model, records=records,
                  descriptions=descriptions, classes=[0, 1] if task == "churn" else None)
    path = directory / f"{task}.joblib"
    joblib.dump(bundle, path, compress=3)
    return dict(features=fields, sha256=digest(path), classes=bundle["classes"], rows=len(records))


class Registry:
    def __init__(self, root=ROOT, candidate=None):
        self.loaded = {}
        self.lock = threading.Lock()
        try:
            if candidate is not None:
                require(re.fullmatch(r"ml-[a-zA-Z0-9-]+", candidate), "Invalid candidate")
            meta = json.loads((root / ("manifest.json" if candidate is None else
                                      f"{candidate}.pending")).read_text())
            self.version = meta["version"]
            require(re.fullmatch(r"ml-[a-zA-Z0-9-]+", self.version), "Invalid version")
            require(candidate is None or self.version == candidate, "Candidate version mismatch")
            require(meta["dependencies"] == dependencies(), "Incompatible environment")
            self.manifest = meta
        except (OSError, KeyError, TypeError, ValueError):
            return
        for task, fields in FEATURES.items():
            try:
                info = meta["models"][task]
                path = root / self.version / f"{task}.joblib"
                require(path.resolve().is_relative_to(root.resolve()) and digest(path) == info["sha256"],
                        "Artifact digest mismatch")
                obj = joblib.load(path)
                model, records = obj["model"], obj["records"]
                require(obj["version"] == self.version and obj["task"] == task, "Version mismatch")
                require(list(records) == fields == info["features"] == list(model.feature_names_in_)
                        and records.index.is_unique and len(records) == info["rows"], "Invalid schema")
                if task == "churn":
                    require(list(model.classes_) == info["classes"] == obj["classes"] == [0, 1],
                            "Incorrect class map")
                if task == "segment":
                    require(len(obj["descriptions"]) == model.named_steps["model"].n_clusters,
                            "Invalid segment labels")
                self.loaded[task] = obj
            except Exception:
                # A corrupt optional component must not disable other tasks.
                continue

    def predict(self, task, customer_id):
        if task not in self.loaded:
            raise RuntimeError("Task unavailable")
        bundle = self.loaded[task]
        frame = bundle["records"].loc[[customer_id]]
        model = bundle["model"]
        with self.lock:
            if task == "churn":
                p = float(model.predict_proba(frame)[0, 1])
                return ChurnResult(probability=p, label=p >= .5, threshold=.5, model_version=self.version)
            value = model.predict(frame)[0]
            if task == "revenue":
                return RevenueResult(gross_gbp=float(value), model_version=self.version)
            return SegmentResult(cluster=int(value), description=bundle["descriptions"][int(value)],
                                 model_version=self.version)


def outputs(task, model, records):
    if task == "churn":
        return model.predict_proba(records)[:, 1]
    return model.predict(records)


def verify(root=ROOT, candidate=None):
    registry = Registry(root, candidate)
    require(set(registry.loaded) == set(FEATURES), "Incomplete registry")
    folder = root / registry.version
    for name, checksum in registry.manifest["files"].items():
        require(Path(name).name == name and digest(folder / name) == checksum,
                "Artifact set failed integrity check")
    with np.load(folder / "parity.npz") as reference:
        for task, bundle in registry.loaded.items():
            actual = outputs(task, bundle["model"], bundle["records"])
            np.testing.assert_allclose(actual, reference[task], rtol=1e-10, atol=1e-10)
            print(task, len(actual), "reloaded predictions matched")
    return registry
