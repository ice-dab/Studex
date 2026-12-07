# RUN_ID=s2uifinal-20261207-owl
"""s2uifinal-BE regression: s2ui13 router summarize-saved + s2ui8 default
5 tahun + s2ui6-BE citation_stats rentang penuh.

s2ui13: "summarize the saved paper(s)" (EN+ID) di scope DENGAN paper
tersimpan -> mode summarize (reuse layanan ringkasan paper_ai — diuji via
jalur extractive). Scope TANPA paper -> clarify + CTA (bukan 400, bukan
literature). "summarize the document" project kosong tetap 200 general
(jalur projects) / 400 detail no-readable-input (jalur autopilot — kontrak
s2ui3 tidak berubah). Frasa cari-paper tidak tertangkap summarize.

s2ui8: literature_search default membatasi 5 tahun terakhir; override
tahun eksplisit ("papers from 2015") dipatuhi (filter tahun = None di
profile, sumber tidak memfilter default).

s2ui6-BE: citation_stats rentang penuh dari data aktual (min..max tahun
hasil), tanpa tahun di luar rentang; tanpa filter -> rentang data asli.
"""
from __future__ import annotations

import asyncio
import importlib

import pytest
from fastapi.testclient import TestClient

MOCK_PASSWORD = "password123"
RELOAD_MODULES = ("deps", "workspace", "research", "research_assistant",
                  "advisor", "projects", "paper_ai", "synthesis", "pdfstudio",
                  "library", "me", "chatpdf", "media", "matrix",
                  "autopilot_sources", "main")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("STUDX_AUTOPILOT_DISABLED", "1")
    monkeypatch.setenv("STUDX_STT_DISABLED", "1")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "extractive")
    monkeypatch.delenv("ILMU_API_KEY", raising=False)
    import app.db as db_mod
    importlib.reload(db_mod)
    db_mod.init_db()
    for m in RELOAD_MODULES:
        importlib.reload(importlib.import_module(f"app.{m}"))
    import app.main as main_mod
    with TestClient(main_mod.app) as c:
        yield c


def signup(client, email: str) -> dict:
    r = client.post("/api/auth/signup", json={"email": email,
                                              "password": MOCK_PASSWORD})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _mk_project(client, h) -> tuple[str, str]:
    r = client.post("/api/workspaces", headers=h, json={"name": "W"})
    assert r.status_code in (200, 201), r.text
    wid = r.json()["id"]
    r = client.post(f"/api/workspaces/{wid}/projects", headers=h,
                    json={"name": "P"})
    assert r.status_code in (200, 201), r.text
    return wid, r.json()["id"]


def _add_source(db, pid: str, title: str, year: int | None, cred: int = 80,
                abstract: str = "We study cloud computing. Results show 30% gains.",
                doaj: bool = True, hidx: int = 10) -> None:
    from app.db import ProjectSource
    db.add(ProjectSource(project_id=pid, origin="manual", title=title,
                         authors=["A. Author"], year=year, doi=None,
                         source_url=None, journal="Journal of Testing",
                         abstract=abstract, language="en",
                         credibility=cred, is_doaj=doaj,
                         venue_h_index=hidx, citation_count=5,
                         relevance=50, score_explain={"signals": []}))
    db.commit()


def _db_session():
    from app.db import SessionLocal
    return SessionLocal()


# ================= s2ui13: router summarize-saved =================

def test_summarize_saved_with_papers_mode_summarize(client):
    """(a) "summarize the saved paper(s)" scope project PUNYA paper ->
    mode summarize, BUKAN literature."""
    h = signup(client, "s2uifinal-sum@example.com")
    wid, pid = _mk_project(client, h)
    db = _db_session()
    try:
        _add_source(db, pid, "Cloud Paper One", 2023)
        _add_source(db, pid, "Cloud Paper Two", 2024)
    finally:
        db.close()
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                    json={"question": "summarize the saved paper(s)"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "summarize", body
    assert body["intent"] == "summarize", body
    assert "Ringkasan 2 paper tersimpan" in body["answer"], body
    assert len(body["papers"]) == 2, body
    assert body["papers"][0]["source_id"], body


def test_summarize_saved_no_papers_clarify_cta(client):
    """(b) tanpa paper tersimpan -> clarify + CTA cari paper, bukan 400,
    bukan literature."""
    h = signup(client, "s2uifinal-empty@example.com")
    wid, pid = _mk_project(client, h)
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                    json={"question": "summarize the saved paper(s)"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "clarify", body
    assert body["intent"] == "summarize", body
    assert "cari paper" in body["answer"].lower(), body
    assert "literature" in (body.get("clarify_options") or []), body
    assert body["papers"] == [], body


def test_summarize_saved_id_phrase(client):
    """ID: "ringkas paper yang tersimpan" -> summarize (bukan literature)."""
    h = signup(client, "s2uifinal-id@example.com")
    wid, pid = _mk_project(client, h)
    db = _db_session()
    try:
        _add_source(db, pid, "Paper Bahasa", 2022)
    finally:
        db.close()
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                    json={"question": "ringkas paper yang tersimpan"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "summarize", body


def test_summarize_saved_ap_jalur_autopilot(client):
    """Jalur kedua /api/projects/{pid}/ask (autopilot_sources) konsisten:
    dgn paper -> summarize; tanpa paper -> clarify (bukan 400)."""
    h = signup(client, "s2uifinal-ap@example.com")
    wid, pid = _mk_project(client, h)
    r = client.post(f"/api/projects/{pid}/ask", headers=h,
                    json={"question": "summarize the saved paper(s)"})
    assert r.status_code == 200, r.text  # tanpa paper: clarify, BUKAN 400
    body = r.json()
    assert body["mode"] == "clarify", body
    assert body["intent"] == "summarize", body

    db = _db_session()
    try:
        _add_source(db, pid, "AP Paper", 2021)
    finally:
        db.close()
    r2 = client.post(f"/api/projects/{pid}/ask", headers=h,
                    json={"question": "summarize the saved papers"})
    assert r2.status_code == 200, r2.text
    body2 = r2.json()
    assert body2["mode"] == "summarize", body2
    assert "Ringkasan 1 paper tersimpan" in body2["answer"], body2


def test_doc_qa_empty_project_still_general_not_400(client):
    """(c) tiket lama tetap: "summarize the document" project kosong ->
    200 jalur general (projects.py), BUKAN 400."""
    h = signup(client, "s2uifinal-doc@example.com")
    wid, pid = _mk_project(client, h)
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                    json={"question": "summarize the document"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["grounded"] is False, body
    assert body["mode"] not in ("summarize",), body


def test_doc_qa_ap_empty_project_still_400_detail(client):
    """Jalur autopilot: kontrak s2ui3 tetap — 400 detail message
    'no readable input for this project' (FE deteksi khusus)."""
    h = signup(client, "s2uifinal-docap@example.com")
    wid, pid = _mk_project(client, h)
    r = client.post(f"/api/projects/{pid}/ask", headers=h,
                    json={"question": "summarize the document"})
    assert r.status_code == 400, r.text
    assert r.json()["detail"]["message"] == "no readable input for this project"


def test_find_paper_not_captured_as_summarize(client):
    """(d) frasa cari-paper TIDAK tertangkap summarize -> literature."""
    h = signup(client, "s2uifinal-lit@example.com")
    wid, pid = _mk_project(client, h)
    db = _db_session()
    try:
        _add_source(db, pid, "Existing Paper", 2023)
    finally:
        db.close()
    import app.projects as projects_mod
    orig = projects_mod.literature_search

    def fake_ls(question, limit=5, context="", year_min=None):
        return [{"title": "Found Paper", "doi": "10.1/x", "year": 2024}]
    projects_mod.literature_search = fake_ls
    try:
        r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask",
                        headers=h,
                        json={"question": "find papers on transformers"})
    finally:
        projects_mod.literature_search = orig
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "literature", body
    assert body["intent"] == "literature", body


# ================= s2ui8: default 5 tahun =================

def test_literature_search_default_5_years(client, monkeypatch):
    """Default -> guided_fetch menerima year_min = cutoff 5 tahun."""
    import app.projects as projects_mod
    seen: dict = {}

    async def fake_fetch(profile, limit=20):
        seen.update(profile)
        return {"papers": [], "sources_used": [], "errors": []}
    monkeypatch.setattr(projects_mod, "guided_fetch", fake_fetch)
    from app.sources import recent_years_cutoff
    projects_mod.literature_search("quantum computing", limit=5)
    assert seen.get("year_min") == recent_years_cutoff(), seen


def test_literature_search_override_year_respected(client, monkeypatch):
    """Override eksplisit "papers from 2015" -> TIDAK ada default 5 tahun
    (year_min None: sumber tidak memfilter default)."""
    import app.projects as projects_mod
    seen: dict = {}

    async def fake_fetch(profile, limit=20):
        seen.update(profile)
        return {"papers": [], "sources_used": [], "errors": []}
    monkeypatch.setattr(projects_mod, "guided_fetch", fake_fetch)
    projects_mod.literature_search("papers from 2015", limit=5)
    assert "year_min" in seen and seen["year_min"] is None, seen


def test_parse_year_range():
    from app.sources import parse_year_range
    assert parse_year_range("papers from 2015") == (2015, None)
    assert parse_year_range("studies 2015-2020") == (2015, 2020)
    assert parse_year_range("jurnal sejak 2018") == (2018, None)
    assert parse_year_range("cloud computing") == (None, None)


# ================= s2ui6-BE: citation_stats rentang penuh =================

def test_citation_stats_range_from_data_2022_2026(client):
    """Filter tahun 2022-2026 (simulasi data hasil) -> citation_stats tahun
    min 2022 max 2026, tidak ada tahun di luar rentang."""
    h = signup(client, "s2uifinal-cit@example.com")
    wid, pid = _mk_project(client, h)
    db = _db_session()
    try:
        _add_source(db, pid, "P2022", 2022)
        _add_source(db, pid, "P2024", 2024)
        _add_source(db, pid, "P2026", 2026)
        # excluded (cred rendah) supaya tidak masuk histogram
        _add_source(db, pid, "P2001-excluded", 2001, cred=10)
    finally:
        db.close()
    r = client.get(f"/api/workspaces/{wid}/projects/{pid}/sources/prisma",
                   headers=h)
    assert r.status_code == 200, r.text
    stats = r.json()["citation_stats"]
    years = [int(y) for y in stats]
    assert years, stats
    assert min(years) == 2022, stats
    assert max(years) == 2026, stats
    assert all(2022 <= y <= 2026 for y in years), stats
    assert 1993 not in years, stats


def test_citation_stats_no_filter_original_range(client):
    """Tanpa filter -> rentang data asli (1990 diterima bila itu data)."""
    h = signup(client, "s2uifinal-cit2@example.com")
    wid, pid = _mk_project(client, h)
    db = _db_session()
    try:
        _add_source(db, pid, "Old Paper", 1990)
        _add_source(db, pid, "New Paper", 1992)
    finally:
        db.close()
    r = client.get(f"/api/workspaces/{wid}/projects/{pid}/sources/prisma",
                   headers=h)
    assert r.status_code == 200, r.text
    stats = r.json()["citation_stats"]
    years = [int(y) for y in stats]
    assert min(years) == 1990 and max(years) == 1992, stats
    # rentang penuh: tahun tanpa paper (1991) tetap muncul dengan 0
    assert stats == {"1990": 1, "1991": 0, "1992": 1}, stats


def test_citation_stats_empty_no_years(client):
    """Tidak ada included berumur tahun -> {} (bukan 1993 default)."""
    h = signup(client, "s2uifinal-cit3@example.com")
    wid, pid = _mk_project(client, h)
    db = _db_session()
    try:
        _add_source(db, pid, "NoYear", None)
    finally:
        db.close()
    r = client.get(f"/api/workspaces/{wid}/projects/{pid}/sources/prisma",
                   headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["citation_stats"] == {}, r.text
