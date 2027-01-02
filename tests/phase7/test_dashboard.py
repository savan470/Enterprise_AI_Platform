from pathlib import Path
import re

import pytest

ROOT = Path("frontend")


def test_public_shell_same_origin(client,settings):
    r=client.get("/")
    assert r.status_code==200 and "Enterprise AI Platform" in r.text
    assert "default-src 'self'" in r.headers["Content-Security-Policy"]
    assert "frame-ancestors 'none'" in r.headers["Content-Security-Policy"]
    assert 'type="password"' in r.text and 'autocomplete="off"' in r.text
    for key in [settings.operator_api_key,settings.reviewer_api_key]:
        assert key.get_secret_value() not in r.text
    for ref in re.findall(r'(?:src|href)="([^"]+)"',r.text):
        assert ref.startswith(("/static/","#"))
        if ref.startswith("/static/"):
            assert client.get(ref.split("#")[0]).status_code==200
    assert not client.app.state.db.rows


@pytest.mark.parametrize("path",sorted(str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file()))
def test_public_assets(client,path):
    response=client.get("/static/"+path)
    assert response.status_code==200
    assert response.content==(ROOT/path).read_bytes()
    assert response.headers["x-content-type-options"]=="nosniff"


@pytest.mark.parametrize("path",["/static/.env","/static/%2e%2e/.env","/static/reports/answers.jsonl",
                                  "/static/app/config.py","/static/data/raw/source.csv"])
def test_static_isolation(client,path):
    assert client.get(path).status_code==404


def test_browser_boundaries(client,operator,settings):
    assert client.get("/health").status_code==401
    assert client.get("/analytics").status_code==401
    assert client.get("/agent/actions",headers=operator).status_code==403
    reviewer={"x-api-key":settings.reviewer_api_key.get_secret_value()}
    assert client.get("/analytics",headers=reviewer).status_code==403
    assert client.get("/health",headers=reviewer).status_code==200
    for path,methods in client.app.openapi()["paths"].items():
        for method in methods:
            assert client.request(method,path).status_code==401


def test_no_persistence_or_unsafe_sinks():
    sources="\n".join(p.read_text() for p in [ROOT/"app.js",*ROOT.glob("js/*.js")])
    for excluded in ("localStorage","sessionStorage","indexedDB","innerHTML","insertAdjacentHTML",
                     "document.write","document.cookie","console.","GEMINI_API_KEY","eval("):
        assert excluded not in sources
    assert sources.count("fetch(")==1 and "x-api-key" in sources
    assert "TextDecoder" in sources and "AbortController" in sources
    assert not (ROOT/".env").exists()
