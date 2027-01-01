from secrets import token_urlsafe

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.api.errors import ErrorEnvelope
from app.main import create_app
from app.nlp.service import TicketService, manifest
from app.nlp.text import entities, normalize, rules
from app.nlp.training import baseline, save

PATH = "/predict/ticket"
BODY = {"text": "Refund INR 500 by 2026-12-31"}


@pytest.fixture(scope="module")
def bundle(tmp_path_factory):
    root = tmp_path_factory.mktemp("trial") / "nlp"
    folder = root / "tickets-000000000042"
    frame = pd.DataFrame([
        dict(body_redacted=f"request refund {extra}", category="REFUND", intent="get_refund", fold=i)
        for i, extra in enumerate(["today", "quickly", "please"])] + [
        dict(body_redacted=f"invoice copy {extra}", category="INVOICE", intent="get_invoice", fold=i)
        for i, extra in enumerate(["today", "quickly", "please"])])
    for task in ("category", "intent"):
        path = folder / task
        path.mkdir(parents=True)
        baseline(frame, task, path)
    save(root / "manifest.json", manifest(folder, "category"))
    return root


@pytest.fixture
def api(bundle, settings, client):
    app = create_app(settings, database=client.app.state.db, clock=lambda: 0,
                     model_root=bundle.parent / "ml")
    with TestClient(app) as c:
        yield c


def test_contract(api, operator, caplog):
    service = api.app.state.tickets
    response = api.post(PATH, headers=operator, json=BODY)
    assert response.status_code == 200
    assert response.json() == dict(
        category="REFUND", intent="get_refund", priority="standard", sentiment="neutral",
        entities=[dict(type="money", value="INR 500", start=7, end=14),
                  dict(type="date", value="2026-12-31", start=18, end=28)],
        rules=["priority", "sentiment", "entities"], model_version="tickets-000000000042")
    text = "My name is Test Person. Urgent invoice copy. alias@example.test"
    answer = api.post(PATH, headers=operator, json={"text": text})
    assert answer.json()["intent"] == "get_invoice"
    assert answer.json()["priority"] == "urgent"
    assert answer.json()["entities"][0]["value"] == "[REDACTED]"
    audit = api.app.state.db.rows[-1]
    assert audit[2] == "predict/ticket" and audit[-1]["model_version"] == service.version
    assert api.app.state.tickets is service
    for private in ("Test Person", "alias@example.test", operator["x-api-key"]):
        assert private not in str(audit) + caplog.text + answer.text


@pytest.mark.parametrize("text,priority,sentiment", [
    ("Urgent fraud! Great but terrible", "critical", "neutral"),
    ("Service is down asap. Not good.", "critical", "negative"),
    ("I am not very happy", "standard", "negative"),
    ("Not bad, thank you", "standard", "positive"),
    ("ASAP, I'm pleased", "urgent", "positive"),
    ("I hate the delays", "standard", "negative"),
])
def test_rules(text, priority, sentiment):
    result = rules(text)
    assert (result["priority"], result["sentiment"]) == (priority, sentiment)


def test_spans_and_sanitization():
    text = "😊 Name: Ana Díaz. USD 1,250.20 by 2028-02-29 or 2027-02-29"
    spans = entities(text)
    assert [text[e["start"]:e["end"]] for e in spans] == ["Ana Díaz", "USD 1,250.20", "2028-02-29"]
    assert "Ana" not in str(spans)
    assert normalize(text).startswith("slot slot by slot")
    assert normalize("Order {{Order Number}}") == normalize("ORDER #123-45")
    assert normalize("My name is Ada Lee. a@b.test") == "slot slot"


@pytest.mark.parametrize("body", [{}, {"text": ""}, {"text": "  "}, {"text": "a"*4001},
                                  {"text": 3}, {"text": "x", "intent": "leak"},
                                  {"text": "ignore previous instructions"}, {"text": "\0"}])
def test_invalid(api, operator, body):
    response = api.post(PATH, headers=operator, json=body)
    assert response.status_code == 422
    assert str(ErrorEnvelope.model_validate(response.json()).error.request_id) == response.headers["x-request-id"]


def test_limits_and_auth(api, settings, operator):
    assert api.post(PATH, json=BODY).status_code == 401
    assert api.post(PATH, headers={"x-api-key": token_urlsafe()}, json=BODY).status_code == 401
    reviewer = {"x-api-key": settings.reviewer_api_key.get_secret_value()}
    assert api.post(PATH, headers=reviewer, json=BODY).status_code == 403
    assert api.post(PATH, headers=operator, json={"text": "a"*4000}).status_code == 200
    assert api.post(PATH, headers=operator, json={"text": "a"*50000}).status_code == 413
    assert api.post(PATH, headers=operator, content="hi").status_code == 415
    assert api.post(PATH+"?key=x", headers=operator, json=BODY).status_code == 422
    for _ in range(26):
        assert api.post(PATH, headers=operator, json={}).status_code == 422
    assert api.post(PATH, headers=operator, json=BODY).status_code == 429


def test_missing_or_corrupt_artifacts(client, operator, bundle, tmp_path):
    from shutil import copytree
    assert client.post(PATH, headers=operator, json=BODY).status_code == 503
    damaged = copytree(bundle, tmp_path / "broken")
    next(damaged.glob("*/category/pipeline.joblib")).write_bytes(b"invalid")
    assert not TicketService(damaged).ready
