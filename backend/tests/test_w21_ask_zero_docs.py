# RUN_ID=f54a06c3-b37b-4cf1-bb73-3ba5aabd711c
"""BUG 2 (TASK-2026-12-03-BUGSITUDEX): Q&A scoped ask dengan 0 dokumen
harus 200 mode "general" (jawaban umum), bukan 400 "No documents in scope".

TDD: file ini ditulis SEBELUM fix; run pertama harus FAIL (assert 200,
kena 400). Fix minimal di projects.py `_do_ask`.
"""
from __future__ import annotations

import importlib

import pytest
from fastapi.testclient import TestClient

MOCK_PASSWORD = "password123"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "extractive")
    monkeypatch.delenv("ILMU_API_KEY", raising=False)
    import app.db as db_mod
    importlib.reload(db_mod)
    for m in ("deps", "workspace", "research", "research_assistant", "advisor",
              "projects", "paper_ai", "synthesis", "pdfstudio", "library",
              "me", "chatpdf", "media", "matrix", "main"):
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


# ---- RED: 0 dokumen -> 200 mode general (bukan 400) ----


def test_project_ask_zero_docs_returns_200_general(client):
    h = signup(client, "bug2-p0@example.com")
    wid, pid = _mk_project(client, h)
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                    json={"question": "What is a literature review?"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "general"
    assert isinstance(body["answer"], str) and body["answer"].strip()
    assert body["citations"] == []
    assert body["session_id"]


def test_workspace_ask_zero_docs_returns_200_general(client):
    h = signup(client, "bug2-w0@example.com")
    wid, _pid = _mk_project(client, h)
    r = client.post(f"/api/workspaces/{wid}/ask", headers=h,
                    json={"question": "How do I start my thesis?"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "general"
    assert isinstance(body["answer"], str) and body["answer"].strip()
    assert body["citations"] == []
    assert body["session_id"]


def test_project_ask_zero_docs_session_reusable(client):
    """Ask kedua di session yang sama (0 dokumen) tetap 200 general."""
    h = signup(client, "bug2-s0@example.com")
    wid, pid = _mk_project(client, h)
    r1 = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                     json={"question": "Define methodology"})
    assert r1.status_code == 200, r1.text
    sid = r1.json()["session_id"]
    r2 = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                     json={"question": "Define results", "session_id": sid})
    assert r2.status_code == 200, r2.text
    assert r2.json()["mode"] == "general"
    assert r2.json()["session_id"] == sid
