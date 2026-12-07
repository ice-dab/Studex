"""Bug srcfix-20261206-owl: OpenAlex 400 (param language) + CORE ValidationError (dict language).

RED dulu: mock response CORE v3 dengan field language berupa dict
{'code': 'en', 'name': 'English'}; assert Paper terbentuk dengan 'en'.
Assert params OpenAlex tidak memuat key 'language' (param sudah tidak valid,
bukti curl: ?language=en -> 400, ?filter=language:en -> 200).
"""
from __future__ import annotations

import asyncio

import httpx

import app.sources as src


def _patch_client(monkeypatch, handler):
    """Ganti httpx.AsyncClient di modul sources dengan client ber-MockTransport."""
    transport = httpx.MockTransport(handler)
    real_client = httpx.AsyncClient

    def factory(**kw):
        return real_client(transport=transport, **kw)

    monkeypatch.setattr(src.httpx, "AsyncClient", factory)


def test_openalex_params_no_language_key(monkeypatch):
    """BUG 1: params OpenAlex tidak boleh memuat key 'language' (400)."""
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured.update(dict(request.url.params))
        return httpx.Response(200, json={"results": [], "meta": {"next_cursor": None}})

    _patch_client(monkeypatch, handler)
    out = asyncio.run(src._fetch_openalex("math", 5))
    assert out == []
    assert "language" not in captured, f"params memuat 'language': {captured}"
    # tanpa argumen language: tidak ada filter bahasa sama sekali
    assert captured.get("filter") is None


def test_openalex_params_language_uses_filter(monkeypatch):
    """BUG 1: bahasa dikirim sebagai filter (curl 200), bukan param language."""
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured.update(dict(request.url.params))
        return httpx.Response(200, json={"results": [], "meta": {"next_cursor": None}})

    _patch_client(monkeypatch, handler)
    out = asyncio.run(src._fetch_openalex("math", 5, language="en"))
    assert out == []
    assert "language" not in captured
    assert captured.get("filter") == "language:en"


def test_core_language_dict_becomes_code(monkeypatch):
    """BUG 2: CORE v3 kirim language sebagai dict -> Paper.language harus 'en'."""
    core_body = {
        "results": [{
            "id": 12345,
            "title": "Can math solve human problems",
            "authors": [{"name": "A. Author"}],
            "yearPublished": 2023,
            "doi": "10.1/x",
            "downloadUrl": "https://core.ac.uk/pdf/12345",
            "language": {"code": "en", "name": "English"},
        }],
    }

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=core_body)

    _patch_client(monkeypatch, handler)
    monkeypatch.setenv("CORE_API_KEY", "test-key")
    out = asyncio.run(src._fetch_core("math", 5))
    assert len(out) == 1
    assert out[0].language == "en"


def test_core_language_plain_str_unchanged(monkeypatch):
    """CORE lama kirim string: nilainya tetap."""
    core_body = {
        "results": [{
            "id": 1, "title": "T", "authors": [],
            "language": "fr",
        }],
    }

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=core_body)

    _patch_client(monkeypatch, handler)
    monkeypatch.setenv("CORE_API_KEY", "test-key")
    out = asyncio.run(src._fetch_core("math", 5))
    assert out[0].language == "fr"
