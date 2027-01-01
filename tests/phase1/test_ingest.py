from hashlib import sha256
import json

import pandas as pd
import pytest
import requests

from app.data import sources
from app.data.clean import Normalizer, reconcile
from app.data.enrichment import Enricher, TODO
from app.data.pipeline import fixtures, prepare
from app.data.sources import CSVReader, JsonReader, read_sources, snapshot


def test_all_formats_and_subset(tmp_path, monkeypatch):
    frames, _ = fixtures()
    for name, frame in frames.items():
        if name == "retail":
            frame.to_excel(tmp_path / "retail.xlsx", index=False)
        else:
            frame.assign(response="discard", flags="discard").to_csv(tmp_path / f"{name}.csv", index=False)
    monkeypatch.setattr(sources, "snapshot", lambda *args: {})
    tables, manifest = read_sources(tmp_path, offline=True)
    assert len(tables["retail"]) == 2
    payload = (tmp_path / "support.json").read_bytes()
    assert set(json.loads(payload)[0]) == {"instruction", "category", "intent"}
    assert sha256(payload).hexdigest() == manifest["bitext.csv"]["subset_sha256"]
    with pytest.raises(ValueError, match="missing fields"):
        CSVReader().read(tmp_path / "hr.csv", "unknown")
    (tmp_path / "invalid.json").write_text("{}")
    with pytest.raises(ValueError, match="array"):
        JsonReader().read(tmp_path / "invalid.json", "category")


def test_offline_receipt_and_drift(tmp_path, monkeypatch):
    name = "hr.csv"
    with pytest.raises(ValueError, match="Missing snapshot"):
        snapshot(tmp_path, name, True)
    response = requests.Response()
    response.status_code = 200
    response._content = b"sample"
    monkeypatch.setitem(sources.HASHES, name, sha256(response.content).hexdigest())
    monkeypatch.setattr(requests, "get", lambda *a, **kw: response)
    meta = snapshot(tmp_path, name, False)
    assert snapshot(tmp_path, name, True) == meta
    (tmp_path / name).write_bytes(b"changed")
    with pytest.raises(ValueError, match="mismatch"):
        snapshot(tmp_path, name, True)


def test_failed_snapshot_keeps_exact_location_and_never_substitutes(tmp_path, monkeypatch):
    name = "retail.xlsx"
    response = requests.Response()
    monkeypatch.setattr(requests, "get", lambda *a, **kw: response)
    for status in (500, 200):
        response.status_code = status
        response._content = b"unexpected"
        with pytest.raises(ValueError) as exc:
            snapshot(tmp_path, name, False)
        assert sources.SOURCES[name].url in str(exc.value)
        assert str(tmp_path / name) in str(exc.value)
        assert not (tmp_path / name).exists()


@pytest.mark.parametrize("error", ["Timeout", "HTTP 500", "HTTP 404", "invalid response"])
def test_enrichment_recovery(tmp_path, monkeypatch, error):
    calls = []

    def get(url, **options):
        assert url == TODO and options == {"timeout": (2, 5), "allow_redirects": False}
        calls.append(url)
        if error == "Timeout":
            raise requests.Timeout
        response = requests.Response()
        response.status_code = int(error[-3:]) if error.startswith("HTTP") else 200
        response._content = b'{"id": 1, "completed": "false"}'
        return response

    monkeypatch.setattr(requests, "get", get)
    service = Enricher(tmp_path / "todo.json")
    missing = service.task()
    assert missing["status"] == "missing" and missing["reason"] == error
    assert len(calls) == (2 if error in ("Timeout", "HTTP 500") else 1)
    service.cache.write_text(json.dumps(dict(url=TODO, completed=False, fetched_utc="2026-01-01T00:00:00Z")))
    assert service.task()["status"] == "stale"


def test_fresh_and_offline_enrichment(tmp_path, monkeypatch):
    response = requests.Response()
    response.status_code = 200
    response._content = b'{"id": 1, "completed": false}'
    monkeypatch.setattr(requests, "get", lambda *a, **kw: response)
    service = Enricher(tmp_path / "cache.json")
    assert service.task()["status"] == "fresh"
    monkeypatch.delattr(requests, "get")
    saved = service.task(offline=True)
    assert saved["completed"] is False and saved["status"] == "stale"


def test_duplicate_keys_labels_and_numeric_coercion():
    raw = fixtures()[0]["telco"]
    raw["tenure"] = raw.tenure.astype(str)
    raw.loc[0, "tenure"] = "bad"
    raw.loc[1, "Churn"] = "  "
    raw.loc[2, "customerID"] = raw.loc[3, "customerID"]
    normalizer = Normalizer()
    clean = normalizer.telco(pd.concat([raw, raw.iloc[[4]]], ignore_index=True))
    assert len(clean) == 7 and clean.id.is_unique
    assert pd.isna(clean.loc[0, "tenure"])
    assert normalizer.counts["telco.conflicting key"] == 2
    assert normalizer.counts["telco.exact duplicate"] == 1


def test_ticket_conflicts_and_masking():
    frame = pd.DataFrame({"instruction": [" hello ", "HELLO", "Name: Example Person."],
                          "category": ["A", "B", "C"], "intent": ["x", "y", "z"]})
    clean = Normalizer().tickets(frame)
    assert len(clean) == 1 and "Example" not in clean.body_redacted.iloc[0]


def test_repeated_lines_exclusions_and_join_losses():
    frames, _ = fixtures()
    raw = pd.concat([frames["retail"]] * 4, ignore_index=True)
    raw.loc[2, "CustomerID"] = None
    raw.loc[4, "UnitPrice"] = 0
    raw.loc[5, "InvoiceDate"] = "invalid"
    cleaner = Normalizer()
    customers, sales = cleaner.retail(raw, "abc")
    assert sales.id.tolist() == ["abc:1", "abc:7"]
    assert cleaner.counts["retail.identical line retained"] == 2
    assert cleaner.counts["retail.excluded total"] == 6
    tickets = pd.DataFrame({"assignee": ["hr:2", "hr:3"]})
    staff = pd.DataFrame({"id": ["hr:1", "hr:2"]})
    _, _, audit = reconcile(customers, sales, tickets, staff)
    assert audit["gross_pence"] == audit["inner_pence"] == audit["left_pence"] == 1400
    assert audit["outer"] == {"left_only": 1, "both": 1, "right_only": 1}
    assert audit["zero_customers"] == 1
    with pytest.raises(ValueError):
        reconcile(customers.iloc[0:0], sales, tickets, staff)
    with pytest.raises(pd.errors.MergeError):
        reconcile(pd.concat([customers, customers]), sales, tickets, staff)


def test_frozen_splits_exclude_demo(tmp_path):
    tables, manifest = prepare(tmp_path, tmp_path, demo=True, offline=True)
    split = pd.read_csv(tmp_path / "telco_ids.csv")
    assert split.id.is_unique and "telco:demo" not in set(split.id)
    assert split.split.value_counts().to_dict() == {"development": 8, "holdout": 2}
    assert manifest["demo"] and manifest["task"]["status"] == "missing"
    assert len(tables["tickets"]) == manifest["counts"]["tickets"] + 1
    prepare(tmp_path, tmp_path, demo=True, offline=True)
    pd.testing.assert_frame_equal(split, pd.read_csv(tmp_path / "telco_ids.csv"))


def test_penny_scale_before_price_filter():
    frame = pd.concat([fixtures()[0]["retail"].iloc[[0]]] * 3, ignore_index=True)
    frame["UnitPrice"] = [0.001, 1.005, "bad"]
    normalizer = Normalizer()
    _, sales = normalizer.retail(frame, "fixture")
    assert sales.pence.tolist() == [101]
    assert normalizer.counts["retail.positive price below penny precision"] == 1
