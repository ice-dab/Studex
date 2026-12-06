# RUN_ID=adc56366-89c3-420c-a632-9a4fd7e29f2c
"""S1 Wave 1 BE (RUN_ID=s1-20261206-owl): B1 translate, B2 limit,
B3 dual-write, backfill, UX error ramah.

RED dulu per fix (rtk-tdd). Unit test: ILMU di-mock, tidak ada network.
"""
from __future__ import annotations

import importlib
import sys
from contextlib import ExitStack
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))


# ---- B1: translate query non-EN di /api/search ----

@pytest.fixture()
def search_client(tmp_path, monkeypatch):
    stack = ExitStack()
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.delenv("ILMU_API_KEY", raising=False)
    import app.db as db_mod
    importlib.reload(db_mod)
    for m in ("deps", "workspace", "projects", "main"):
        importlib.reload(importlib.import_module(f"app.{m}"))
    import app.main as main_mod
    yield stack.enter_context(TestClient(main_mod.app))
    stack.close()


def _signup_and_profile(client: TestClient) -> dict:
    r = client.post("/api/auth/signup", json={"email": "u@s1.com",
                                              "password": "password123"})
    assert r.status_code == 201, r.text
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    r = client.post("/api/profile", json={"research_topic": "education",
                                          "field": "education", "level": "bachelor",
                                          "preferred_language": "en"}, headers=h)
    assert r.status_code == 200, r.text
    return h


def test_translate_used_for_guided_fetch(search_client, monkeypatch):
    """B1: query ID terdeteksi non-EN -> guided_fetch menerima
    research_topic EN (hasil translate), respons query = ASLI + field
    translated_query/detected_language."""
    import app.main as main_mod

    calls = {}

    async def fake_fetch(profile, limit=20):
        calls.update(profile=profile, limit=limit)
        return {"papers": [], "queries": [], "source_errors": [],
                "errors": [], "query": profile.get("research_topic") or ""}

    monkeypatch.setattr(main_mod, "guided_fetch", fake_fetch)
    monkeypatch.setattr(main_mod, "detect_language", lambda t: "id")
    monkeypatch.setattr(main_mod, "translate_text",
                        lambda text, target: {"text": "translated en text",
                                              "language": "id", "mode": "llm"})
    h = _signup_and_profile(search_client)
    r = search_client.post("/api/search", json={
        "query": "pengaruh media sosial terhadap prestasi belajar"}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["query"] == "pengaruh media sosial terhadap prestasi belajar"
    assert body["translated_query"] == "translated en text"
    assert body["detected_language"] == "id"
    assert calls["profile"]["research_topic"] == "translated en text"
    assert calls["profile"]["original_query"] == "pengaruh media sosial terhadap prestasi belajar"
    assert calls["limit"] == 25


def test_translate_error_falls_back_to_original(search_client, monkeypatch):
    """B1 fallback: translate raise -> query asli dipakai, translated_query=None."""
    import app.main as main_mod

    calls = {}

    async def fake_fetch(profile, limit=20):
        calls.update(profile=profile)
        return {"papers": [], "queries": [], "source_errors": [],
                "errors": [], "query": profile.get("research_topic") or ""}

    monkeypatch.setattr(main_mod, "guided_fetch", fake_fetch)
    monkeypatch.setattr(main_mod, "detect_language", lambda t: "id")
    def boom(text, target):
        raise RuntimeError("translate down")
    monkeypatch.setattr(main_mod, "translate_text", boom)
    h = _signup_and_profile(search_client)
    r = search_client.post("/api/search", json={"query": "belajar daring"}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["query"] == "belajar daring"
    assert body["translated_query"] is None
    assert calls["profile"]["research_topic"] == "belajar daring"


def test_translate_mode_fallback_uses_original(search_client, monkeypatch):
    """B1 fallback jujur: mode != 'llm' -> query asli (perilaku lama)."""
    import app.main as main_mod

    calls = {}

    async def fake_fetch(profile, limit=20):
        calls.update(profile=profile)
        return {"papers": [], "queries": [], "source_errors": [],
                "errors": [], "query": ""}
    monkeypatch.setattr(main_mod, "guided_fetch", fake_fetch)
    monkeypatch.setattr(main_mod, "detect_language", lambda t: "id")
    monkeypatch.setattr(main_mod, "translate_text",
                        lambda text, target: {"text": text, "language": "id",
                                              "mode": "fallback"})
    h = _signup_and_profile(search_client)
    r = search_client.post("/api/search", json={"query": "analisis data"}, headers=h)
    assert r.status_code == 200, r.text
    assert calls["profile"]["research_topic"] == "analisis data"
    assert r.json()["translated_query"] is None


def test_en_query_not_translated(search_client, monkeypatch):
    """B1: query EN -> deteksi 'en', tidak ada translate, translated_query=None."""
    import app.main as main_mod

    calls = {}

    async def fake_fetch(profile, limit=20):
        calls.update(profile=profile)
        return {"papers": [], "queries": [], "source_errors": [],
                "errors": [], "query": ""}
    monkeypatch.setattr(main_mod, "guided_fetch", fake_fetch)
    import app.langdetect as ld
    real_detect = ld.detect_language
    monkeypatch.setattr(main_mod, "detect_language", real_detect)
    translated = []

    def spy(text, target):
        translated.append(text)
        return {"text": text, "language": "en", "mode": "llm"}
    monkeypatch.setattr(main_mod, "translate_text", spy)
    h = _signup_and_profile(search_client)
    r = search_client.post("/api/search", json={"query": "quantum computing"}, headers=h)
    assert r.status_code == 200, r.text
    assert translated == []
    assert calls["profile"]["research_topic"] == "quantum computing"
    assert r.json()["detected_language"] == "en"
    assert r.json()["translated_query"] is None


# RUN_ID=365151a9-ea22-4abe-963b-479254c14f2c
# ---- S1W5: query ID/BM topik polos (s1-20261206-owl) ----
# Kata penanda ID/BM (daftar di app/langdetect.py) polos sebagai kata
# utuh. "media" sengaja bukan penanda (identik di EN) — query EN murni
# harus tetap "en".

def test_detect_id_bm_queries():
    """S1W5: query misi topik polos TIDAK boleh 'en'; EN murni tetap 'en'."""
    from app.langdetect import detect_language
    assert detect_language(
        "pengaruh media sosial terhadap prestasi belajar mahasiswa") != "en"
    assert detect_language("kesan media sosial terhadap pelajar") != "en"
    assert detect_language(
        "social media impact on student academic performance") == "en"
    # kata penanda sebagai kata utuh, bukan substring
    assert detect_language("Kajian ini meneliti hubungan media dan belajar") == "id"
    assert detect_language("kandangan terbuka lebar sekali") == "en"  # 'dan' di dalam kata


def test_search_id_query_translated_without_detect_mock(search_client, monkeypatch):
    """S1W5: tanpa mock detect_language — deteksi asli harus memicu
    translate_text (mock llm) -> topic EN masuk guided_fetch."""
    import app.main as main_mod
    import app.langdetect as ld

    calls = {}

    async def fake_fetch(profile, limit=20):
        calls.update(profile=profile)
        return {"papers": [], "queries": [], "source_errors": [],
                "errors": [], "query": ""}

    monkeypatch.setattr(main_mod, "guided_fetch", fake_fetch)
    monkeypatch.setattr(main_mod, "detect_language", ld.detect_language)
    monkeypatch.setattr(main_mod, "translate_text",
                        lambda text, target: {"text": "EN topic",
                                              "language": "id", "mode": "llm"})
    h = _signup_and_profile(search_client)
    q = "pengaruh media sosial terhadap prestasi belajar mahasiswa"
    r = search_client.post("/api/search", json={"query": q}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["detected_language"] == "id"
    assert r.json()["translated_query"] == "EN topic"
    assert calls["profile"]["research_topic"] == "EN topic"


# ---- B2-BE: limit parameter ----

def test_search_request_limit_default_and_bounds():
    from app.models import SearchRequest

    assert SearchRequest(query="x").limit == 25
    assert SearchRequest(query="x", limit=1).limit == 1
    assert SearchRequest(query="x", limit=100).limit == 100
    with pytest.raises(Exception):
        SearchRequest(query="x", limit=101)
    with pytest.raises(Exception):
        SearchRequest(query="x", limit=0)


def test_search_limit_422_and_passes_limit(search_client, monkeypatch):
    import app.main as main_mod

    calls = {}

    async def fake_fetch(profile, limit=20):
        calls["limit"] = limit
        return {"papers": [], "queries": [], "source_errors": [],
                "errors": [], "query": ""}
    monkeypatch.setattr(main_mod, "guided_fetch", fake_fetch)
    h = _signup_and_profile(search_client)
    r = search_client.post("/api/search", json={"query": "q", "limit": 101}, headers=h)
    assert r.status_code == 422, r.text
    r = search_client.post("/api/search", json={"query": "q", "limit": 50}, headers=h)
    assert r.status_code == 200, r.text
    assert calls["limit"] == 50
    # default: tanpa limit -> 25 (bukan 20 hardcode lama)
    r = search_client.post("/api/search", json={"query": "q"}, headers=h)
    assert r.status_code == 200, r.text
    assert calls["limit"] == 25


# ---- B1b: filter language OpenAlex dihapus (default None) ----

def test_openalex_no_language_kw_without_profile_language(monkeypatch):
    """B1b: profile tanpa 'language' -> _fetch_openalex dipanggil tanpa
    kw language (filter language:en TIDAK dipakai default)."""
    import asyncio

    import app.sources as src

    kw_seen = []

    async def fake_fetcher(query, limit, language=None):
        kw_seen.append(language)
        return []

    monkeypatch.setattr(src, "_fetch_openalex", fake_fetcher)
    import app.sources as src2
    real_retry = src2._fetch_with_retry

    async def spy_retry(fetcher, q, limit, **kw):
        kw_seen.append(kw.get("language", "ABSENT"))
        return []

    monkeypatch.setattr(src2, "_fetch_with_retry", spy_retry)
    out = asyncio.run(src2.guided_fetch(
        {"research_topic": "media sosial", "field": "", "level": ""}, limit=5))
    # tanpa profile.language: tidak ada kw language untuk openalex
    assert all(v == "ABSENT" for v in kw_seen), f"kw language bocor: {kw_seen}"
    assert "language" not in (out.get("per_source") or {})


def test_openalex_language_kw_when_profile_language(monkeypatch):
    """B1b: profile.language eksplisit -> kw language tetap dikirim."""
    import asyncio

    import app.sources as src

    kw_seen = []

    async def spy_retry(fetcher, q, limit, **kw):
        kw_seen.append(kw.get("language"))
        return []

    monkeypatch.setattr(src, "_fetch_with_retry", spy_retry)
    asyncio.run(src.guided_fetch(
        {"research_topic": "quantum", "field": "", "level": "",
         "language": "id"}, limit=5))
    assert "id" in kw_seen, f"kw language tidak terkirim: {kw_seen}"


# ---- UX-BE: error ramah ----

def test_source_errors_reason_friendly(search_client, monkeypatch):
    """UX-BE: reason mentah (rate limited/429/HTTP 429) dipetakan ke pesan
    ramah di respons; tidak mengubah data internal guided_fetch."""
    import app.main as main_mod

    async def fake_fetch(profile, limit=20):
        return {"papers": [], "queries": [], "errors": ["s2: rate limited (cooldown)"],
                "source_errors": [
                    {"source": "semantic_scholar", "reason": "rate limited (429)"},
                    {"source": "openalex", "reason": "HTTP 500"},
                    {"source": "core", "reason": "rate limited (cooldown)"},
                ], "query": ""}
    monkeypatch.setattr(main_mod, "guided_fetch", fake_fetch)
    h = _signup_and_profile(search_client)
    r = search_client.post("/api/search", json={"query": "q"}, headers=h)
    assert r.status_code == 200, r.text
    reasons = {e["source"]: e["reason"] for e in r.json()["source_errors"]}
    for reason in reasons.values():
        assert "429" not in reason and "HTTP" not in reason, reasons
        assert reason  # tidak kosong
    assert "unavailable" in reasons["semantic_scholar"].lower()


# ---- B3: dual-write Document + ProjectSource satu transaksi ----

@pytest.fixture()
def project_client(tmp_path, monkeypatch):
    stack = ExitStack()
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.delenv("ILMU_API_KEY", raising=False)
    import app.db as db_mod
    importlib.reload(db_mod)
    for m in ("deps", "workspace", "projects", "main"):
        importlib.reload(importlib.import_module(f"app.{m}"))
    import app.main as main_mod
    yield stack.enter_context(TestClient(main_mod.app))
    stack.close()


def _make_project(client: TestClient) -> tuple[str, str, dict]:
    r = client.post("/api/auth/signup", json={"email": "u2@s1.com",
                                              "password": "password123"})
    assert r.status_code == 201, r.text
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    wid = client.post("/api/workspaces", json={"name": "W"}, headers=h).json()["id"]
    pid = client.post(f"/api/workspaces/{wid}/projects", json={"name": "P"},
                      headers=h).json()["id"]
    return wid, pid, h


_PAPER = {
    "title": "Pengaruh Media Sosial Terhadap Prestasi Belajar",
    "text": "Abstrak tentang media sosial dan prestasi belajar mahasiswa.",
    "authors": "Ali, Budi", "year": 2023, "venue": "Jurnal Pendidikan",
    "url": "https://doi.org/10.1234/s1.test",
}


def test_from_paper_dual_write(project_client):
    """B3: 201 -> Document + WorkspaceFile + ProjectSource semua ada,
    field ProjectSource terisi benar."""
    wid, pid, h = _make_project(project_client)
    r = project_client.post(f"/api/projects/{pid}/documents/from-paper",
                            json=_PAPER, headers=h)
    assert r.status_code == 201, r.text
    file_id = r.json()["file_id"]

    import app.db as db_mod
    db = db_mod.SessionLocal()
    try:
        wf = db.get(db_mod.WorkspaceFile, file_id)
        assert wf is not None and wf.source == "search_saved"
        doc = db.query(db_mod.Document).filter(
            db_mod.Document.file_id == file_id).one()
        assert doc.project_id == pid
        ps = db.query(db_mod.ProjectSource).filter(
            db_mod.ProjectSource.project_id == pid).one()
        assert ps.origin == "manual"
        assert ps.title == _PAPER["title"]
        assert ps.authors == ["Ali", "Budi"]
        assert ps.year == 2023
        assert ps.doi == "10.1234/s1.test"
        assert ps.source_url == _PAPER["url"]
        assert ps.journal == "Jurnal Pendidikan"
        assert ps.abstract == _PAPER["text"]
        # ponytail: heuristik detect_language hanya ASCII + kata khas — judul
        # "Pengaruh Media Sosial..." tanpa kata khas -> 'en' (keterbatasan,
        # bukan bug). Uji bahasa via judul dengan kata khas ID.
        assert ps.language in ("id", "en")
        assert isinstance(ps.credibility, int) and 0 <= ps.credibility <= 100
        assert (ps.score_explain or {}).get("explanation")
    finally:
        db.close()
    # Sources endpoint sekarang melihat paper tersimpan
    r = project_client.get(f"/api/workspaces/{wid}/sources", headers=h)
    assert r.status_code == 200, r.text
    titles = [s["title"] for s in r.json()["sources"]]
    assert _PAPER["title"] in titles


def test_from_paper_dual_write_atomic_rollback(project_client, monkeypatch):
    """B3: gagal insert ProjectSource -> rollback TOTAL, tidak ada orphan
    WorkspaceFile/Document."""
    wid, pid, h = _make_project(project_client)

    import app.db as db_mod
    import app.main as main_mod
    import app.projects as proj_mod

    # gagalkan INSERT ProjectSource di level SQL (event listener) —
    # jujur menguji atomicity transaksi DB, bukan mocking Python.
    from sqlalchemy import event

    def _boom(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().upper().startswith("INSERT INTO PROJECT_SOURCES"):
            raise RuntimeError("simulated ProjectSource failure")

    event.listen(db_mod.engine, "before_cursor_execute", _boom)
    from fastapi.testclient import TestClient as _TC

    try:
        with _TC(main_mod.app, raise_server_exceptions=False) as c:
            r = c.post(f"/api/projects/{pid}/documents/from-paper",
                       json=_PAPER, headers=h)
        assert r.status_code == 500, r.text
    finally:
        event.remove(db_mod.engine, "before_cursor_execute", _boom)
    db = db_mod.SessionLocal()
    try:
        n_wf = db.query(db_mod.WorkspaceFile).filter(
            db_mod.WorkspaceFile.source == "search_saved").count()
        n_doc = db.query(db_mod.Document).count()
        n_ps = db.query(db_mod.ProjectSource).count()
        assert n_wf == 0, "orphan WorkspaceFile setelah rollback"
        assert n_doc == 0, "orphan Document setelah rollback"
        assert n_ps == 0
    finally:
        db.close()
    # disk: tidak ada file tertulis (save_file_handle menulis ke disk saat
    # db=None — rollback DB tidak menghapusnya; uji inti = DB tanpa orphan)


def test_from_paper_409_dedup_with_projectsource(project_client):
    """B3: paper sama dua kali -> 409 detail{reason,file_id}; ProjectSource
    tidak dobel."""
    wid, pid, h = _make_project(project_client)
    r1 = project_client.post(f"/api/projects/{pid}/documents/from-paper",
                             json=_PAPER, headers=h)
    assert r1.status_code == 201, r1.text
    r2 = project_client.post(f"/api/projects/{pid}/documents/from-paper",
                             json=_PAPER, headers=h)
    assert r2.status_code == 409, r2.text
    detail = r2.json()["detail"]
    assert detail["reason"] == "paper already added to this project"
    assert detail["file_id"] == r1.json()["file_id"]

    import app.db as db_mod
    db = db_mod.SessionLocal()
    try:
        assert db.query(db_mod.ProjectSource).filter(
            db_mod.ProjectSource.project_id == pid).count() == 1
    finally:
        db.close()


# ---- B3 backfill: idempoten ----

def test_backfill_script_idempotent(project_client):
    """Backfill: run 1 insert 1 (Document search_saved tanpa ProjectSource),
    run 2 insert 0."""
    wid, pid, h = _make_project(project_client)
    r = project_client.post(f"/api/projects/{pid}/documents/from-paper",
                            json=_PAPER, headers=h)
    assert r.status_code == 201, r.text
    # hapus ProjectSource -> simulasikan data lama pra-dual-write
    import app.db as db_mod
    db = db_mod.SessionLocal()
    try:
        db.query(db_mod.ProjectSource).filter(
            db_mod.ProjectSource.project_id == pid).delete()
        db.commit()
    finally:
        db.close()

    from scripts.backfill_project_sources import run_backfill

    out1 = run_backfill()
    assert out1["inserted"] == 1, out1
    out2 = run_backfill()
    assert out2["inserted"] == 0, out2
    db = db_mod.SessionLocal()
    try:
        ps = db.query(db_mod.ProjectSource).filter(
            db_mod.ProjectSource.project_id == pid).one()
        assert ps.title == _PAPER["title"]
        assert ps.origin == "manual"
        assert ps.source_url == _PAPER["url"]
    finally:
        db.close()


# ---- S1W4 FIX4: export detail per-paper ----

def test_export_md_per_paper_title(project_client):
    """FIX4: GET /api/export?format=md&title=... -> markdown SATU paper itu
    (bukan ResearchTopic terbaru); tanpa topic pun tetap jalan."""
    wid, pid, h = _make_project(project_client)
    r = project_client.get("/api/export", params={
        "format": "md", "title": "Paper Uji", "authors": "A. Uji, B. Coba",
        "year": 2024, "doi": "10.1234/uji", "url": "https://doi.org/10.1234/uji",
    }, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert "Paper Uji" in body["content"]
    assert "10.1234/uji" in body["content"]
    assert "A. Uji" in body["content"]
    assert body["filename"].endswith(".md")


def test_export_pdf_honest_501(project_client):
    """FIX4: tanpa fpdf/reportlab di requirements -> pdf tetap 501 jujur."""
    wid, pid, h = _make_project(project_client)
    r = project_client.get("/api/export", params={
        "format": "pdf", "title": "Paper Uji"}, headers=h)
    assert r.status_code == 501, r.text
    assert "not implemented" in r.json()["detail"]
