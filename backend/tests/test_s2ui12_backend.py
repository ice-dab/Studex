# RUN_ID=s2ui12-20261207-owl
"""s2ui12-BE BUG 1: papers ask dipersist di AskResult.search_results.

Dulu: POST ask intent literature mengembalikan papers, tapi GET
/api/ask/sessions/{sid} hanya [question, answer, mode, citations, created_at]
— search_results len 0; user buka kembali session hanya lihat teks
"Ditemukan N paper...".

Fix: kolom ask_results.search_results (JSON) + persist di _do_ask
(literature + general-no-chunks) + autopilot_sources (jalur /api/projects/{pid}
/ask) + serializer session_detail menambah key search_results + papers
(alias; key lama tidak dihapus).

Test:
1. literature ask (mock >=3 paper) -> GET session detail: setiap result punya
   key papers + search_results, len == jumlah paper POST.
2. row lama tanpa search_results (NULL) -> GET tetap 200 list kosong.
3. jalur /api/projects/{pid}/ask (autopilot_sources) -> session detail
   mengembalikan papers juga.
4. general no-docs ask -> search_results ikut tersimpan.
"""
from __future__ import annotations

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
    r = client.post("/api/auth/signup", json={"email": email, "password": MOCK_PASSWORD})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _mk_project(client, h) -> tuple[str, str]:
    r = client.post("/api/workspaces", headers=h, json={"name": "W"})
    assert r.status_code in (200, 201), r.text
    wid = r.json()["id"]
    r = client.post(f"/api/workspaces/{wid}/projects", headers=h, json={"name": "P"})
    assert r.status_code in (200, 201), r.text
    return wid, r.json()["id"]


def _fake_paper(i: int) -> dict:
    return {"title": f"Paper {i}", "doi": f"10.1/{i}", "year": 2023,
            "authors": ["A"], "venue": "J", "url": None, "abstract": None,
            "citation_count": 5, "source": "fake", "credibility": None,
            "file_id": None, "file_name": None, "relevance": 1.0,
            "credibility_score": 50, "tier": "journal"}


FAKE_PAPERS = [_fake_paper(i) for i in range(1, 4)]  # 3 paper


def test_literature_papers_persisted_in_session_detail(client, monkeypatch):
    """POST literature (3 paper mock) -> GET session detail punya papers +
    search_results len 3 di setiap result."""
    import app.projects as projects_mod

    monkeypatch.setattr(projects_mod, "literature_search",
                        lambda q, limit=5, context="": FAKE_PAPERS)
    h = signup(client, "s2ui12-lit@example.com")
    wid, pid = _mk_project(client, h)
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                    json={"question": "find papers on transformers"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["intent"] == "literature", body
    assert len(body["papers"]) == 3, body
    sid = body["session_id"]

    r2 = client.get(f"/api/ask/sessions/{sid}", headers=h)
    assert r2.status_code == 200, r2.text
    detail = r2.json()
    assert detail["results"], detail
    for item in detail["results"]:
        assert "papers" in item, item
        assert "search_results" in item, item
        assert len(item["papers"]) == 3, item
        assert len(item["search_results"]) == 3, item
        assert item["papers"][0]["title"] == "Paper 1", item
    # key lama tetap ada
    for key in ("question", "answer", "mode", "citations", "created_at"):
        assert key in detail["results"][0], key


def test_old_row_null_search_results_still_200(client):
    """Row lama tanpa search_results (NULL) -> GET 200 list kosong."""
    h = signup(client, "s2ui12-old@example.com")
    wid, pid = _mk_project(client, h)
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                    json={"question": "find papers on transformers"})
    assert r.status_code == 200, r.text
    sid = r.json()["session_id"]
    # simulasikan row lama: set NULL langsung di DB
    import app.db as db_mod
    from sqlalchemy import update
    with db_mod.SessionLocal() as s:
        s.execute(update(db_mod.AskResult)
                  .where(db_mod.AskResult.session_id == sid)
                  .values(search_results=None))
        s.commit()
    r2 = client.get(f"/api/ask/sessions/{sid}", headers=h)
    assert r2.status_code == 200, r2.text
    for item in r2.json()["results"]:
        assert item["papers"] == [], item
        assert item["search_results"] == [], item


def test_project_ask_literature_persisted(client, monkeypatch):
    """Jalur /api/projects/{pid}/ask (autopilot_sources s2ui3) -> session
    detail juga mengembalikan papers."""
    import app.projects as projects_mod

    # autopilot_sources import literature_search function-local dari
    # app.projects — cukup monkeypatch projects_mod.
    monkeypatch.setattr(projects_mod, "literature_search",
                        lambda q, limit=5, context="": FAKE_PAPERS)
    h = signup(client, "s2ui12-ap@example.com")
    wid, pid = _mk_project(client, h)
    r = client.post(f"/api/projects/{pid}/ask", headers=h,
                    json={"question": "cari paper tentang cloud computing"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "literature", body
    assert len(body["papers"]) == 3, body
    sid = body["session_id"]
    r2 = client.get(f"/api/ask/sessions/{sid}", headers=h)
    assert r2.status_code == 200, r2.text
    for item in r2.json()["results"]:
        assert len(item["papers"]) == 3, item
        assert len(item["search_results"]) == 3, item


def test_general_no_docs_search_results_persisted(client, monkeypatch):
    """General no-chunks: literature_search hasil ikut tersimpan ke row."""
    import app.projects as projects_mod

    monkeypatch.setattr(projects_mod, "literature_search",
                        lambda q, limit=5, context="": FAKE_PAPERS)
    h = signup(client, "s2ui12-gen@example.com")
    wid, pid = _mk_project(client, h)
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                    json={"question": "apa itu metodologi penelitian?"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["intent"] in ("chat", "assistant"), body
    assert len(body["search_results"]) == 3, body
    sid = body["session_id"]
    r2 = client.get(f"/api/ask/sessions/{sid}", headers=h)
    assert r2.status_code == 200, r2.text
    items = [i for i in r2.json()["results"] if i["mode"] != "literature"]
    assert items, r2.text
    for item in items:
        assert len(item["search_results"]) == 3, item
        assert len(item["papers"]) == 3, item
