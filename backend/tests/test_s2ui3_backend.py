# RUN_ID=s2ui3-20261207-owl
"""S2UI3 item 1a BE regression: project kosong x intent cari-paper TIDAK 400.

Endpoint /api/projects/{pid}/ask (autopilot_sources._do_ask_project) dulu
menolak SEMUA intent dengan 400 "no readable input" saat project kosong.
Fix: reuse router intent projects._route_intent_llm —
- intent literature di project kosong -> 200 mode "literature" + papers
  (shape kontrak FE _do_ask: intent/router/papers/search_results/sources_link).
- tanya-dokumen di project kosong -> 400 detail.message tetap
  "no readable input for this project" (FE s2ui2 sudah tahu deteksinya).
- chat umum di project kosong -> 200 jalur general, bukan 400.
- project DENGAN dokumen -> jalur grounded lama tidak berubah.
Jalur /api/workspaces/{wid}/projects/{pid}/ask (projects._do_ask) sudah benar
sejak S1 — test di sini sebagai regresi kunci kontrak.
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


def _upload_doc(client, h, wid: str, pid: str) -> None:
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/upload", headers=h,
                    files={"file": ("doc.txt", b"Cloud computing adalah model "
                                    b"komputasi berbasis jaringan.", "text/plain")})
    assert r.status_code in (200, 201), r.text


# ---- project KOSONG x /api/projects/{pid}/ask (jalur bug) ----

def test_empty_project_paper_search_not_400(client):
    h = signup(client, "s2ui3-lit@example.com")
    wid, pid = _mk_project(client, h)
    r = client.post(f"/api/projects/{pid}/ask", headers=h,
                    json={"question": "cari paper tentang cloud computing"})
    assert r.status_code != 400, r.text
    assert 200 <= r.status_code < 300, r.text
    body = r.json()
    assert body.get("mode") == "literature", body
    assert body.get("intent") == "literature", body
    assert isinstance(body.get("papers"), list), body
    assert "router" in body, body


def test_empty_project_doc_qa_still_400(client):
    h = signup(client, "s2ui3-doc@example.com")
    wid, pid = _mk_project(client, h)
    r = client.post(f"/api/projects/{pid}/ask", headers=h,
                    json={"question": "ringkas dokumen saya"})
    assert r.status_code == 400, r.text
    detail = r.json()["detail"]
    assert detail["message"] == "no readable input for this project", detail
    assert detail.get("reason"), detail


def test_empty_project_general_chat_not_400(client):
    h = signup(client, "s2ui3-chat@example.com")
    wid, pid = _mk_project(client, h)
    r = client.post(f"/api/projects/{pid}/ask", headers=h,
                    json={"question": "halo"})
    assert r.status_code != 400, r.text
    assert 200 <= r.status_code < 300, r.text
    body = r.json()
    assert body.get("mode") in ("general", "clarify"), body
    assert body.get("grounded") is False, body


# ---- project DENGAN dokumen: jalur grounded lama tidak berubah ----

def test_project_with_doc_grounded_unchanged(client):
    h = signup(client, "s2ui3-gnd@example.com")
    wid, pid = _mk_project(client, h)
    _upload_doc(client, h, wid, pid)
    r = client.post(f"/api/projects/{pid}/ask", headers=h,
                    json={"question": "ringkas dokumen ini"})
    assert r.status_code == 200, r.text
    body = r.json()
    # kontrak lama _do_ask_project: session_id/answer/mode/citations (tanpa
    # field router/intent) — citations terisi = grounded dari dokumen project.
    assert body.get("mode") not in ("literature", "general", "clarify"), body
    assert body.get("citations"), body
    assert body.get("intent") is None, body  # jalur lama tidak berubah


# ---- jalur /api/workspaces/{wid}/projects/{pid}/ask tetap benar ----

def test_scoped_ask_paper_search_not_400(client):
    h = signup(client, "s2ui3-scoped@example.com")
    wid, pid = _mk_project(client, h)
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                    json={"question": "cari paper tentang cloud computing"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body.get("mode") == "literature", body
    assert body.get("intent") == "literature", body
    assert isinstance(body.get("papers"), list), body


def test_scoped_ask_doc_qa_still_400_for_empty(client):
    """Scoped ask: tanya-dokumen di project kosong jatuh jalur general
    (router intent chat/assistant -> ask_general 0-doc). Kontrak lama
    (BUG 2 M2: 0 dokumen bukan error) — hanya /api/projects/{pid}/ask
    yang wajib 400 detail "no readable input"."""
    h = signup(client, "s2ui3-scoped2@example.com")
    wid, pid = _mk_project(client, h)
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                    json={"question": "ringkas dokumen saya"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body.get("grounded") is False, body
