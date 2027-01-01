import json
from secrets import token_urlsafe
from shutil import copytree

from fastapi.testclient import TestClient
import numpy as np
import pandas as pd
import pytest
from sklearn.cluster import KMeans
from sklearn.linear_model import LogisticRegression, Ridge

from app.api.errors import ErrorEnvelope
from app.main import create_app
from app.ml.features import FEATURES, pipeline
from app.ml.registry import Registry, dependencies, digest, outputs, save_bundle, verify

CASES = [
    ("churn", {"customer_id": "telco:item"}),
    ("revenue", {"customer_id": "retail:1", "month": "2011-11-01"}),
    ("segment", {"customer_id": "retail:1"}),
]


@pytest.fixture(scope="module")
def bundles(tmp_path_factory):
    root = tmp_path_factory.mktemp("registry")
    directory = root / "ml-fixture"
    directory.mkdir()
    values = {
        "churn": [[1, 20, 20, "A", "DSL"], [10, 15, 150, "B", "Cable"]],
        "revenue": [[2, 3, 7, 11, "UK"], [30, 4, 8, 11, "ES"]],
        "segment": [[2, 3, 100], [200, 1, 2]],
    }
    estimators = {"churn": LogisticRegression(), "revenue": Ridge(),
                  "segment": KMeans(n_clusters=2, n_init=2, random_state=42)}
    manifest = dict(version=directory.name, models={}, dependencies=dependencies())
    expected = {}
    for task, payload in CASES:
        x = pd.DataFrame(values[task], columns=FEATURES[task], index=[payload["customer_id"], "second"])
        model = pipeline(task, estimators[task]).fit(x, [0, 1])
        manifest["models"][task] = save_bundle(directory, task, model, x, ["a", "b"])
        expected[task] = model.predict_proba(x)[0, 1] if task == "churn" else model.predict(x)[0]
    (root / "manifest.json").write_text(json.dumps(manifest))
    return root, expected


@pytest.fixture
def service(bundles, client, settings):
    app = create_app(settings, database=client.app.state.db, clock=lambda: 0, model_root=bundles[0])
    with TestClient(app) as c:
        yield c


@pytest.mark.parametrize("task,payload", CASES)
def test_loaded_endpoint_matches_pipeline(service, bundles, task, payload, operator):
    response = service.post("/predict/" + task, json=payload, headers=operator)
    assert response.status_code == 200
    obj = response.json()
    assert obj["model_version"] == "ml-fixture"
    field = {"churn": "probability", "revenue": "gross_gbp", "segment": "cluster"}[task]
    assert np.isclose(obj[field], bundles[1][task])
    if task == "churn":
        assert obj["label"] == (obj["probability"] >= obj["threshold"])
    if task == "segment":
        assert obj["description"] == ["a", "b"][obj["cluster"]]
    audit = service.app.state.db.rows[-1]
    assert audit[-1]["model_version"] == "ml-fixture" and payload["customer_id"] not in str(audit)
    assert service.get("/health", headers=operator).json()["models"] == "ready"


@pytest.mark.parametrize("task,payload", CASES)
def test_access_limits_and_missing_artifacts(client, service, settings, operator, task, payload, caplog):
    path = "/predict/" + task
    assert client.post(path, headers=operator, json=payload).status_code == 503
    reviewer = settings.reviewer_api_key.get_secret_value()
    for headers, code in [({}, 401), ({"x-api-key": token_urlsafe()}, 401), ({"x-api-key": reviewer}, 403)]:
        response = service.post(path, headers=headers, json=payload)
        assert response.status_code == code
        error = ErrorEnvelope.model_validate(response.json()).error
        assert str(error.request_id) == response.headers["x-request-id"]
    assert reviewer not in caplog.text
    for _ in range(30):
        assert service.post(path, headers=operator, json={}).status_code == 422
    assert service.post(path, headers=operator, json=payload).status_code == 429


@pytest.mark.parametrize("task,payload", CASES)
def test_input_validation(service, operator, task, payload):
    path = "/predict/" + task
    foreign = "retail:1" if task == "churn" else "telco:item"
    unknown = "telco:missing" if task == "churn" else "retail:999"
    for change in [{"customer_id": foreign}, {"customer_id": 1}, {"customer_id": "../bad"},
                   {"customer_id": "telco:" + "a"*75}, {"churn": True}]:
        assert service.post(path, headers=operator, json=payload | change).status_code == 422
    assert service.post(path, headers=operator, json=payload | {"customer_id": unknown}).status_code == 404
    assert service.post(path + "?x=1", headers=operator, json=payload).status_code == 422
    assert service.post(path, headers=operator, content=b"{}").status_code == 415
    headers = operator | {"content-type": "application/json"}
    assert service.post(path, headers=headers, content=b"{").status_code == 422
    assert service.post(path, headers=headers, content=iter([b"a"*2048, b"b"])).status_code == 413


@pytest.mark.parametrize("month", ["2011-11-02", "2011-10-01", "2011-12-01", None])
def test_month_requires_supported_snapshot(service, operator, month):
    response = service.post("/predict/revenue", headers=operator,
                            json={"customer_id": "retail:1", "month": month})
    assert response.status_code == 422


@pytest.mark.parametrize("issue", ["digest", "features", "classes", "absent"])
def test_bad_artifact_isolated(bundles, tmp_path, issue):
    root = copytree(bundles[0], tmp_path / "bad")
    path = root / "manifest.json"
    meta = json.loads(path.read_text())
    if issue == "digest":
        (root / meta["version"] / "churn.joblib").write_bytes(b"corrupted")
    elif issue == "absent":
        del meta["models"]["churn"]
    else:
        meta["models"]["churn"][issue] = []
    path.write_text(json.dumps(meta))
    registry = Registry(root)
    assert set(registry.loaded) == {"segment", "revenue"}
    with pytest.raises(RuntimeError):
        registry.predict("churn", "telco:item")


def test_candidate_integrity_and_reload_parity(bundles, tmp_path):
    root = copytree(bundles[0], tmp_path / "models")
    registry = Registry(root)
    parity = root / registry.version / "parity.npz"
    np.savez(parity, **{task: outputs(task, obj["model"], obj["records"])
                        for task, obj in registry.loaded.items()})
    registry.manifest["files"] = {"parity.npz": digest(parity)}
    candidate = root / f"{registry.version}.pending"
    candidate.write_text(json.dumps(registry.manifest))
    assert verify(root, registry.version).version == registry.version
    parity.write_bytes(b"damaged")
    with pytest.raises(ValueError, match="integrity"):
        verify(root, registry.version)


@pytest.mark.parametrize("issue", ["version", "dependencies"])
def test_incompatible_manifest_disables_all_tasks(bundles, tmp_path, issue):
    root = copytree(bundles[0], tmp_path / "incompatible")
    path = root / "manifest.json"
    manifest = json.loads(path.read_text())
    manifest[issue] = "../invalid"
    path.write_text(json.dumps(manifest))
    assert not Registry(root).loaded
