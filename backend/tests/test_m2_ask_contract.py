# RUN_ID=fd8a41a4-550d-4865-aa38-a2d85efdbf0a
"""M2 BE: kontrak respons ask — mode/grounded/degraded_reason + literature search
di 0-dokumen.

TDD: file ini ditulis SEBELUM implementasi M2; run pertama harus FAIL
(missing fields mode=general/grounded/degraded_reason, no search_results,
degraded_reason tidak terisi saat ILMU raise/timeout).
"""
from __future__ import annotations

import asyncio
import importlib

import pytest
from fastapi.testclient import TestClient

MOCK_PASSWORD = "password123"
RELOAD_MODULES = ("deps", "workspace", "research", "research_assistant",
                  "advisor", "projects", "paper_ai", "synthesis", "pdfstudio",
                  "library", "me", "chatpdf", "media", "matrix", "main")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "extractive")
    monkeypatch.delenv("ILMU_API_KEY", raising=False)
    import app.db as db_mod
    importlib.reload(db_mod)
    for m in RELOAD_MODULES:
        importlib.reload(importlib.import_module(f"app.{m}"))
    import app.main as main_mod
    with TestClient(main_mod.app) as c:
        yield c


@pytest.fixture()
def client_ilmu(tmp_path, monkeypatch):
    """Client dengan ILMU_API_KEY aktif; ilmu_chat dipatch per-tes setelahnya."""
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("ILMU_API_KEY", "test-key")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "auto")
    import app.db as db_mod
    importlib.reload(db_mod)
    for m in RELOAD_MODULES:
        importlib.reload(importlib.import_module(f"app.{m}"))
    import app.main as main_mod
    with TestClient(main_mod.app) as c:
        yield c


def signup(client, email: str) -> dict:
    r = client.post("/api/auth/signup", json={"email": email, "password": MOCK_PASSWORD})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _mk_project(client, h) -> tuple[str, str]:
    r = client.post("/api/workspaces", headers=h, json={"name": "W"})
    assert r.status_code == 201, r.text
    wid = r.json()["id"]
    r = client.post(f"/api/workspaces/{wid}/projects", headers=h, json={"name": "P"})
    assert r.status_code == 201, r.text
    return wid, r.json()["id"]


def _ask(client, h, wid, pid, question="What is a literature review?"):
    return client.post(f"/api/workspaces/{wid}/projects/{pid}/ask",
                       headers=h, json={"question": question})


# ---- (a) 0 dokumen -> 200 mode=general grounded=false + literature search ----


def test_zero_docs_general_contract(client):
    h = signup(client, "m2-a@example.com")
    wid, pid = _mk_project(client, h)
    r = _ask(client, h, wid, pid)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "general"
    assert body["grounded"] is False
    assert body["degraded_reason"] is None
    assert isinstance(body["answer"], str) and body["answer"].strip()
    # citations tidak mengklaim dokumen (0 dokumen di scope)
    assert body["citations"] == []
    # literature search dipanggil (0 dokumen): field ada, list (bisa kosong
    # bila source eksternal tak terjangkau, tapi field-nya wajib ada).
    assert "search_results" in body
    assert isinstance(body["search_results"], list)
    assert body["session_id"]


def test_zero_docs_search_results_carry_no_document_claims(client, monkeypatch):
    """Bila search mengembalikan paper, sitasi search tidak mengklaim dokumen
    milik project (tanpa file_id/file_name dokumen)."""
    import app.sources as sources_mod
    import app.projects as projects_mod

    class FakePaper:
        pass

    async def fake_fetch(profile, limit=20):
        p = FakePaper()
        p.title = "Machine learning tutoring: a review"
        p.doi = "10.1/m2fake"
        p.year = 2023
        p.authors = ["A. Author"]
        p.venue = "J. Example Stud."
        p.url = "https://doi.org/10.1/m2fake"
        p.citation_count = 10
        p.abstract = "A review of ML tutoring."
        return {"query": "machine learning", "papers": [p],
                "sources_used": ["fake"], "errors": [],
                "duplicates_removed": 0, "progress": ["fake"]}

    monkeypatch.setattr(projects_mod, "guided_fetch", fake_fetch)
    h = signup(client, "m2-search@example.com")
    wid, pid = _mk_project(client, h)
    r = _ask(client, h, wid, pid)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "general"
    assert body["grounded"] is False
    assert body["citations"] == []
    assert len(body["search_results"]) == 1
    sr = body["search_results"][0]
    assert sr["title"] == "Machine learning tutoring: a review"
    assert sr["doi"] == "10.1/m2fake"
    # sitasi search bukan klaim dokumen: tanpa provenance dokumen project
    assert "file_id" not in sr or sr.get("file_id") is None
    assert "file_name" not in sr or sr.get("file_name") is None


# ---- (b) ILMU raise -> degraded_reason="llm_unavailable" (tetap 200) ----


def test_ilmu_raise_degrades_unavailable(client_ilmu, monkeypatch):
    import app.research as research_mod

    async def boom(messages, max_tokens=600):
        raise RuntimeError("ilmu down")

    monkeypatch.setattr(research_mod, "ilmu_chat", boom)
    h = signup(client_ilmu, "m2-b@example.com")
    wid, pid = _mk_project(client_ilmu, h)
    r = _ask(client_ilmu, h, wid, pid)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "general"
    assert body["grounded"] is False
    assert body["degraded_reason"] == "llm_unavailable"
    assert isinstance(body["answer"], str) and body["answer"].strip()


# ---- (c) timeout -> degraded_reason="llm_timeout" ----


def test_ilmu_timeout_degrades_timeout(client_ilmu, monkeypatch):
    import app.research as research_mod

    async def slow(messages, max_tokens=600):
        await asyncio.sleep(30)

    monkeypatch.setattr(research_mod, "ilmu_chat", slow)
    h = signup(client_ilmu, "m2-c@example.com")
    wid, pid = _mk_project(client_ilmu, h)
    r = _ask(client_ilmu, h, wid, pid)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "general"
    assert body["grounded"] is False
    assert body["degraded_reason"] == "llm_timeout"
    assert isinstance(body["answer"], str) and body["answer"].strip()


# ---- (d) body invalid -> 422 ----


@pytest.mark.parametrize("payload", [
    {},
    {"question": ""},
    {"question": "   "},
    {"question": "x" * 2001},
    {"question": 123},
])
def test_ask_invalid_body_422(client, payload):
    h = signup(client, "m2-d@example.com")
    wid, pid = _mk_project(client, h)
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask",
                    headers=h, json=payload)
    assert r.status_code == 422, (r.status_code, r.text)


# ---- kontrak: jalur normal (ada dokumen) tetap memuat field additive ----


def test_with_docs_fields_additive(client):
    h = signup(client, "m2-add@example.com")
    wid, pid = _mk_project(client, h)
    r = client.post(f"/api/projects/{pid}/documents/from-paper", headers=h, json={
        "title": "ML Tutoring Study",
        "text": "We conducted a survey of 120 participants. Results showed a "
                "15% improvement in exam scores.",
        "authors": "A. Author", "year": 2023, "venue": "J. Example Stud.",
        "url": "https://doi.org/10.1/m2add",
    })
    assert r.status_code == 201, r.text
    r = _ask(client, h, wid, pid, "What did the study find about exam scores?")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] in ("ilmu", "extractive")
    assert "grounded" in body and "degraded_reason" in body and "search_results" in body
