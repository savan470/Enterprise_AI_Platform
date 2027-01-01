from base64 import b64decode
from secrets import token_urlsafe

import pytest

from app.api import analytics
from app.api.errors import ErrorEnvelope
from app.data.pipeline import prepare
from app.data.report import ReportWriter, load_eda


@pytest.fixture(scope="module")
def rendered(tmp_path_factory):
    root = tmp_path_factory.mktemp("analytics")
    prepare(root, root, demo=True, offline=True)
    ReportWriter(root, root).render(*load_eda(root))
    return root


@pytest.fixture
def service(rendered, monkeypatch, client):
    monkeypatch.setattr(analytics, "REPORT", rendered)
    monkeypatch.setattr(analytics, "SUMMARY", rendered / "analytics.json")
    return client


@pytest.mark.parametrize("query,customers,charts", [
    ("", 12, ["monthly", "contract", "tenure", "charges", "categories"]),
    ("?source=retail", 2, ["monthly"]),
    ("?source=telco", 10, ["contract", "tenure", "charges"]),
])
def test_analytics(service, operator, query, customers, charts):
    response = service.get("/analytics" + query, headers=operator)
    assert response.status_code == 200
    data = response.json()
    assert data["customers"] == customers and data["charts"] == charts
    assert data["gross_gbp"] == (None if query == "?source=telco" else 7)
    assert data["employees"] == (None if query else 1)
    assert data["tickets"] == (None if query else 2)
    assert list(data["chart_png_base64"]) == charts
    for encoded in data["chart_png_base64"].values():
        assert b64decode(encoded, validate=True).startswith(b"\x89PNG\r\n\x1a\n")
    assert service.app.state.db.rows[-1][2] == "analytics"


def test_access_and_inputs(service, operator, settings, caplog):
    for headers, status in [({}, 401), ({"x-api-key": token_urlsafe()}, 401),
                            ({"x-api-key": settings.reviewer_api_key.get_secret_value()}, 403)]:
        response = service.get("/analytics", headers=headers)
        assert response.status_code == status
        ErrorEnvelope.model_validate(response.json())
    for query in ["?source=other", "?extra=1", "?source=all&source=retail"]:
        assert service.get("/analytics" + query, headers=operator).status_code == 422
    assert service.request("GET", "/analytics", headers=operator, content=b"{}").status_code == 413
    assert service.get("/reports/charts/monthly.png", headers=operator).status_code == 404
    assert settings.reviewer_api_key.get_secret_value() not in caplog.text


def test_analytics_dependencies_and_throttle(service, operator, tmp_path, monkeypatch):
    service.app.state.db.available = False
    assert service.get("/analytics", headers=operator).status_code == 503
    service.app.state.db.available = True
    monkeypatch.setattr(analytics, "SUMMARY", tmp_path / "missing.json")
    assert service.get("/analytics", headers=operator).status_code == 503
    for _ in range(28):
        assert service.get("/analytics?bad=1", headers=operator).status_code == 422
    assert service.get("/analytics", headers=operator).status_code == 429


def test_mismatched_chart_fails_closed(service, operator, tmp_path, monkeypatch):
    (tmp_path / "eda.md").touch()
    (tmp_path / "charts").mkdir()
    (tmp_path / "charts/monthly.png").write_bytes(b"changed")
    monkeypatch.setattr(analytics, "REPORT", tmp_path)
    assert service.get("/analytics?source=retail", headers=operator).status_code == 503
