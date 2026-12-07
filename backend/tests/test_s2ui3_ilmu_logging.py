# RUN_ID=s2ui3-20261207-owl
"""S2UI3 item 3 (appsec): logging structured ilmu_chat + translate_fallback.

Test murah, OFFLINE penuh (mock httpx via monkeypatch — pola suite existing).
Assert: WARNING terbit saat 429; ratelimit header ter-capture; teks user
TIDAK pernah muncul di record log (hanya text_len); kontrak return tetap.
"""
from __future__ import annotations

import asyncio
import ast
import logging

import httpx
import pytest

import app.langdetect as langdetect
import app.research as research

USER_TEXT = "SECRETPII-never-log-me-1234567890"


def _parse_event(record: logging.LogRecord) -> dict:
    msg = record.getMessage()
    # format: "<prefix> {dict-python-literal}" — ambil literal dan eval aman
    return ast.literal_eval(msg.split(" ", 1)[1])


class _FakeResponse:
    def __init__(self, status_code: int, headers: dict | None = None, json_body=None):
        self.status_code = status_code
        self.headers = httpx.Headers(headers or {})
        self._json = json_body if json_body is not None else {}

    def json(self):
        return self._json

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError(
                "err", request=httpx.Request("POST", "http://x"),
                response=httpx.Response(self.status_code))


class _FakeClient:
    def __init__(self, response):
        self._r = response

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def post(self, *a, **kw):
        return self._r


@pytest.fixture()
def ilmu_env(monkeypatch):
    monkeypatch.setenv("ILMU_API_KEY", "dummy-key-not-real")
    monkeypatch.setenv("ILMU_BASE_URL", "http://ilmu.test/v1")
    monkeypatch.setenv("ILMU_MODEL", "test-model")


def test_ilmu_chat_429_logs_warning_with_ratelimit(
    ilmu_env, monkeypatch, caplog
):
    r = _FakeResponse(429, headers={
        "X-RateLimit-Limit": "100",
        "X-RateLimit-Remaining": "0",
        "x-ratelimit-reset-after": "30",   # case-insensitive
        "X-Quota-Remaining": "5",
    })
    monkeypatch.setattr(
        research.httpx, "AsyncClient", lambda *a, **kw: _FakeClient(r))

    with caplog.at_level(logging.WARNING, logger="app.research"):
        with pytest.raises(Exception):
            asyncio.run(research.ilmu_chat(
                [{"role": "user", "content": USER_TEXT}]))

    warns = [rec for rec in caplog.records
             if rec.levelno >= logging.WARNING and "ilmu_chat" in rec.getMessage()]
    assert warns, "WARNING ilmu_chat tidak terbit saat 429"
    ev = _parse_event(warns[0])
    assert ev["event"] == "ilmu_chat"
    assert ev["status"] == 429
    assert ev["model"] == "test-model"
    assert "latency_ms" in ev
    assert ev["ratelimit"] == {
        "x-ratelimit-limit": "100", "x-ratelimit-remaining": "0",
        "x-ratelimit-reset-after": "30", "x-quota-remaining": "5"}
    # key/teks user tidak boleh bocor ke log
    assert "SECRETPII" not in warns[0].getMessage()
    assert "dummy-key-not-real" not in warns[0].getMessage()


def test_ilmu_chat_200_logs_info_no_ratelimit(ilmu_env, monkeypatch, caplog):
    r = _FakeResponse(200, json_body={
        "choices": [{"message": {"content": "ok"}}]})
    monkeypatch.setattr(
        research.httpx, "AsyncClient", lambda *a, **kw: _FakeClient(r))

    with caplog.at_level(logging.INFO, logger="app.research"):
        out = asyncio.run(research.ilmu_chat(
            [{"role": "user", "content": USER_TEXT}]))
    assert out == "ok"  # kontrak return str tetap
    infos = [rec for rec in caplog.records if "ilmu_chat" in rec.getMessage()]
    assert infos and infos[0].levelno == logging.INFO
    ev = _parse_event(infos[0])
    assert ev["status"] == 200 and ev["ratelimit"] is None


def test_translate_fallback_llm_failure_logs_warning(
    ilmu_env, monkeypatch, caplog
):
    async def boom(*a, **kw):
        raise RuntimeError("llm down")

    monkeypatch.setattr(langdetect, "_ilmu_translate", boom)
    non_en = "pengaruh media sosial terhadap prestasi belajar"

    with caplog.at_level(logging.WARNING, logger="app.langdetect"):
        res = langdetect.translate_text(non_en, target="en")

    assert res["mode"] == "fallback" and res["text"] == non_en  # kontrak tetap
    warns = [rec for rec in caplog.records
             if "translate_fallback" in rec.getMessage()]
    assert warns, "WARNING translate_fallback tidak terbit"
    ev = _parse_event(warns[0])
    assert ev["event"] == "translate_fallback"
    assert ev["reason"] == "llm_unavailable"
    assert ev["text_len"] == len(non_en)
    assert "media sosial" not in warns[0].getMessage()  # PII tidak masuk log


def test_translate_fallback_timeout_logs_warning(ilmu_env, monkeypatch, caplog):
    async def slow(*a, **kw):
        await asyncio.sleep(10)

    monkeypatch.setattr(langdetect, "_ilmu_translate", slow)
    monkeypatch.setenv("M8B_TRANSLATE_TIMEOUT_S", "0.1")
    non_en = "kajian pengaruh media sosial terhadap pelajar"

    with caplog.at_level(logging.WARNING, logger="app.langdetect"):
        res = langdetect.translate_text(non_en, target="en")

    assert res["mode"] == "fallback"
    warns = [rec for rec in caplog.records
             if "translate_fallback" in rec.getMessage()]
    assert warns
    ev = _parse_event(warns[0])
    assert ev["reason"] == "llm_timeout"
    assert ev["text_len"] == len(non_en)
    assert "media sosial" not in warns[0].getMessage()
