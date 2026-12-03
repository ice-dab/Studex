# RUN_ID=0889b843-8a63-45a6-96d9-9864ddaf7f75
"""Wave 10 backend round 2: POST /api/projects/{pid}/documents/from-paper.

Konvergensi murah literature -> workspace (audit gap G2). Test menutup kontrak:
happy path 201, ownership 404, 401, 422, 413.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

MOCK_PASSWORD = "password123"
TEXT = """Reading comprehension among first-year students was measured
using a standardized assessment instrument across three cohorts.
"""

PAPER = {
    "title": "Reading comprehension in first-year students",
    "authors": "A. Author; B. Author",
    "year": 2024,
    "venue": "J. Example Stud.",
    "url": "https://example.org/paper/1",
    "text": TEXT,
}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "extractive")
    import importlib

    import app.db as db_mod
    importlib.reload(db_mod)
    import app.deps as deps_mod
    importlib.reload(deps_mod)
    import app.workspace as ws_mod
    importlib.reload(ws_mod)
    import app.pdfstudio as pdf_mod
    importlib.reload(pdf_mod)
    import app.chatpdf as chat_mod
    importlib.reload(chat_mod)
    import app.media as media_mod
    importlib.reload(media_mod)
    import app.matrix as matrix_mod
    importlib.reload(matrix_mod)
    import app.research_assistant as ra_mod
    importlib.reload(ra_mod)
    import app.advisor as adv_mod
    importlib.reload(adv_mod)
    import app.projects as proj_mod
    importlib.reload(proj_mod)
    import app.main as main_mod
    importlib.reload(main_mod)
    with TestClient(main_mod.app) as c:
        yield c


def signup(client, email: str, name: str = "W10 User") -> dict:
    r = client.post("/api/auth/signup",
                    json={"email": email, "password": MOCK_PASSWORD, "name": name})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def make_proj(client, h) -> tuple[str, str]:
    # W20: auto-create "My Workspace" dihapus -> buat workspace eksplisit
    r = client.post("/api/workspaces", json={"name": "W10"}, headers=h)
    assert r.status_code == 201, r.text
    wid = r.json()["id"]
    r = client.post(f"/api/workspaces/{wid}/projects", json={"name": "Thesis"}, headers=h)
    assert r.status_code == 201, r.text
    return wid, r.json()["id"]


def from_paper(client, h, pid: str, body: dict):
    return client.post(f"/api/projects/{pid}/documents/from-paper", json=body, headers=h)


def test_happy_path_201_document_visible_in_project(client):
    h = signup(client, "w10a@example.com")
    wid, pid = make_proj(client, h)
    r = from_paper(client, h, pid, PAPER)
    assert r.status_code == 201, r.text
    out = r.json()
    assert out["file_id"] and out["project_id"] == pid
    assert out["source"] == "search_saved"
    assert out["kind"] == "txt"
    # text di-strip backend sebelum ditulis (trailing newline dibuang)
    assert out["size_bytes"] == len(TEXT.strip().encode("utf-8"))
    assert out["paper"]["title"] == PAPER["title"]
    assert out["paper"]["year"] == 2024

    # dokumen muncul di list documents project (ownership chain nyata)
    r = client.get(f"/api/workspaces/{wid}/projects/{pid}", headers=h)
    assert r.status_code == 200, r.text
    docs = r.json()["documents"]
    assert len(docs) == 1
    assert docs[0]["id"] == out["file_id"]
    assert docs[0]["name"] == PAPER["title"]
    assert docs[0]["source"] == "search_saved"

    # ask project menemukan dokumen paper (konvergensi: literature bisa di-QA)
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask",
                    json={"question": "What was measured among students?"}, headers=h)
    assert r.status_code == 200, r.text
    assert any(out["file_id"] in str(c.get("file_id", "")) for c in r.json()["citations"])


def test_ownership_404_other_user(client):
    h1 = signup(client, "w10b@example.com")
    h2 = signup(client, "w10c@example.com")
    _wid, pid = make_proj(client, h1)
    r = from_paper(client, h2, pid, PAPER)
    assert r.status_code == 404, r.text


def test_401_no_token(client):
    h = signup(client, "w10d@example.com")
    _wid, pid = make_proj(client, h)
    r = client.post(f"/api/projects/{pid}/documents/from-paper", json=PAPER)
    assert r.status_code == 401, r.text


def test_422_text_and_abstract_empty(client):
    h = signup(client, "w10e@example.com")
    _wid, pid = make_proj(client, h)
    body = dict(PAPER, text="   ", abstract="")
    r = from_paper(client, h, pid, body)
    assert r.status_code == 422, r.text


def test_413_text_too_long(client):
    h = signup(client, "w10f@example.com")
    _wid, pid = make_proj(client, h)
    body = dict(PAPER, text="x" * 200_001)
    r = from_paper(client, h, pid, body)
    assert r.status_code == 413, r.text
