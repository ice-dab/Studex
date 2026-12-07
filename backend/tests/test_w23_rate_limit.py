"""Rate-limit (429) handling literature search — RED first.

Skenario bug: anonim S2/OpenAlex kena 429 persisten; raise_for_status langsung
matikan sumber, RETRIES=1 tanpa jeda, tanpa negative cache -> tiap request
user memukul ulang API yang sudah throttle.

RUN_ID=rl-20261205-owl
"""
from __future__ import annotations

import asyncio

import httpx
import pytest

import app.sources as src


def _r429(retry_after: str | None = None) -> httpx.Response:
    headers = {"Retry-After": retry_after} if retry_after is not None else {}
    return httpx.Response(429, headers=headers, request=httpx.Request("GET", "https://x.test"))


def _fetch_fail_429_then_ok(retry_after: str | None, result, calls: list):
    async def fetcher(query, limit):
        calls.append(1)
        if len(calls) == 1:
            exc = httpx.HTTPStatusError("429", request=httpx.Request("GET", "https://x.test"),
                                        response=_r429(retry_after))
            raise exc
        return result
    return fetcher


def _mk_sleep_tracker(sleeps: list):
    async def fake_sleep(sec):
        sleeps.append(sec)
    return fake_sleep


# ---- 429: tunggu sesuai Retry-After, retry 1x ----

def test_429_waits_retry_after_then_retries(monkeypatch):
    calls, sleeps = [], []
    fetcher = _fetch_fail_429_then_ok("3", ["ok"], calls)
    monkeypatch.setattr(src.asyncio, "sleep", _mk_sleep_tracker(sleeps))
    out = asyncio.run(src._fetch_with_retry(fetcher, "q", 5))
    assert out == ["ok"]
    assert len(calls) == 2          # retry terjadi tepat 1x
    assert sleeps == [3.0]          # jeda dari Retry-After header


def test_429_no_header_defaults_30s(monkeypatch):
    calls, sleeps = [], []
    fetcher = _fetch_fail_429_then_ok(None, ["ok"], calls)
    monkeypatch.setattr(src.asyncio, "sleep", _mk_sleep_tracker(sleeps))
    out = asyncio.run(src._fetch_with_retry(fetcher, "q", 5))
    assert out == ["ok"]
    assert sleeps == [30.0]


def test_429_retry_after_capped_60s(monkeypatch):
    calls, sleeps = [], []
    fetcher = _fetch_fail_429_then_ok("3600", ["ok"], calls)
    monkeypatch.setattr(src.asyncio, "sleep", _mk_sleep_tracker(sleeps))
    out = asyncio.run(src._fetch_with_retry(fetcher, "q", 5))
    assert out == ["ok"]
    assert sleeps == [60.0]         # cap 60s utk dev UX


# ---- 429 persisten setelah retry -> graceful (raise utk caller handler) ----

def test_429_persistent_raises(monkeypatch):
    calls, sleeps = [], []

    async def fetcher(query, limit):
        calls.append(1)
        raise httpx.HTTPStatusError("429", request=httpx.Request("GET", "https://x.test"),
                                    response=_r429("1"))
    monkeypatch.setattr(src.asyncio, "sleep", _mk_sleep_tracker(sleeps))
    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(src._fetch_with_retry(fetcher, "q", 5))
    assert len(calls) == 2


# ---- negative cache singkat utk 429 ----
# oa/cr balas [] supaya TIDAK ada hasil positif yang di-cache (TTL 15m) —
# satu-satunya hal yang bisa menahan burst kedua adalah negative cache 429.

def test_429_sets_negative_cache_per_source(monkeypatch):
    src._cache.clear()
    _neg = src._neg_cache
    src._neg_cache.clear()
    calls, sleeps = [], []

    async def ss_429(query, limit):
        calls.append(1)
        raise httpx.HTTPStatusError("429", request=httpx.Request("GET", "https://x.test"),
                                    response=_r429("1"))

    async def empty_oa(query, limit, language=None):
        return []

    async def empty_cr(query, limit):
        return []

    monkeypatch.setattr(src, "_fetch_semantic_scholar", ss_429)
    monkeypatch.setattr(src, "_fetch_openalex", empty_oa)
    monkeypatch.setattr(src, "_fetch_crossref", empty_cr)
    monkeypatch.setattr(src.asyncio, "sleep", _mk_sleep_tracker(sleeps))
    monkeypatch.delenv("CORE_API_KEY", raising=False)

    try:
        out1 = asyncio.run(src.guided_fetch({"research_topic": "ml", "field": "", "level": ""}, limit=20))
        assert out1["papers"] == []
        err_sources = {e["source"] for e in out1["source_errors"]}
        assert "semantic_scholar" in err_sources
        n_calls_after_first = len(calls)
        assert n_calls_after_first > 0

        # request kedua (burst user) — SS tidak dipukul ulang: negative cache aktif
        out2 = asyncio.run(src.guided_fetch({"research_topic": "ml", "field": "", "level": ""}, limit=20))
        assert len(calls) == n_calls_after_first
        err_sources2 = {e["source"] for e in out2["source_errors"]}
        assert "semantic_scholar" in err_sources2  # tetap dilaporkan graceful
    finally:
        src._cache.clear()
        _neg.clear()
