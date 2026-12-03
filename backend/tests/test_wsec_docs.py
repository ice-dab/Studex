"""API8/API9: /docs, /redoc, /openapi.json hanya aktif bila ENABLE_API_DOCS=1."""
from __future__ import annotations

PATHS = ("/docs", "/redoc", "/openapi.json")


def test_docs_404_when_env_unset(make_client, monkeypatch):
    monkeypatch.delenv("ENABLE_API_DOCS", raising=False)
    c = make_client()
    for p in PATHS:
        assert c.get(p).status_code == 404, p


def test_docs_404_when_env_not_1(make_client, monkeypatch):
    monkeypatch.setenv("ENABLE_API_DOCS", "true")
    c = make_client()
    for p in PATHS:
        assert c.get(p).status_code == 404, p


def test_docs_200_when_enabled(make_client, monkeypatch):
    monkeypatch.setenv("ENABLE_API_DOCS", "1")
    c = make_client()
    for p in PATHS:
        assert c.get(p).status_code == 200, p
