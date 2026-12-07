# RUN_ID=71672d6c-74a0-414a-a789-f6d3248fdfb0
"""M8 backend: delete cascade + convert targets + General session + numbering.

Deterministik (sqlite per-test, pattern test_w20_workspace_flow).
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
              "me", "chatpdf", "media", "matrix", "account", "main"):
        importlib.reload(importlib.import_module(f"app.{m}"))
    import app.main as main_mod
    with TestClient(main_mod.app) as c:
        yield c


def signup(client, email: str) -> dict:
    r = client.post("/api/auth/signup",
                    json={"email": email, "password": MOCK_PASSWORD})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def create_ws(client, h, name="WS") -> dict:
    r = client.post("/api/workspaces", headers=h, json={"name": name})
    assert r.status_code == 201, r.text
    return r.json()


def create_project(client, h, wid, name="P") -> dict:
    r = client.post(f"/api/workspaces/{wid}/projects",
                    headers=h, json={"name": name})
    assert r.status_code == 201, r.text
    return r.json()


def add_doc(client, h, wid, pid, text="dokumen isi") -> dict:
    r = client.post(
        f"/api/workspaces/{wid}/projects/{pid}/upload",
        headers=h, files={"file": ("note.txt", text.encode(), "text/plain")})
    assert r.status_code == 201, r.text
    return r.json()


def _rows(client, table):
    import app.db as db_mod
    from sqlalchemy import select
    db = db_mod.SessionLocal()
    try:
        cls = getattr(db_mod, table)
        return db.scalars(select(cls)).all()
    finally:
        db.close()


# ---- 1) convert targets ----


def test_convert_targets_blocks_same_ext(client):
    h = signup(client, "m8-conv@example.com")
    r = client.get("/api/convert/targets?ext=pdf", headers=h)
    assert r.status_code == 200, r.text
    data = r.json()
    kinds = [t["ext"] for t in data["targets"]]
    assert "pdf" not in kinds
    assert "txt" in kinds and "md" in kinds and "docx" in kinds
    for t in data["targets"]:
        assert t.get("description") and t.get("description_bm")
        assert set(t.keys()) >= {"ext", "label", "description", "description_bm"}


def test_convert_targets_bad_ext_422(client):
    h = signup(client, "m8-conv2@example.com")
    r = client.get("/api/convert/targets?ext=exe", headers=h)
    assert r.status_code == 422, r.text


def test_transcribe_targets(client):
    h = signup(client, "m8-tr@example.com")
    r = client.get("/api/transcribe/targets?ext=mp3", headers=h)
    assert r.status_code == 200, r.text
    data = r.json()
    exts = [t["ext"] for t in data["targets"]]
    assert "mp3" not in exts
    assert "txt" in exts and "docx" in exts
    for t in data["targets"]:
        assert t.get("description") and t.get("description_bm")


# ---- 2) General session auto-create ----


def test_workspace_create_makes_general_session(client):
    h = signup(client, "m8-gen@example.com")
    ws = create_ws(client, h)
    r = client.get(f"/api/workspaces/{ws['id']}/ask/sessions", headers=h)
    assert r.status_code == 200, r.text
    sessions = r.json()["sessions"]
    general = [s for s in sessions if s.get("title") == "General"]
    assert len(general) == 1, sessions
    assert general[0].get("position") == 1


def test_general_session_reused_not_duplicated(client):
    h = signup(client, "m8-gen2@example.com")
    ws = create_ws(client, h)
    wid = ws["id"]
    r = client.get(f"/api/workspaces/{wid}/ask/sessions", headers=h)
    r2 = client.post(f"/api/workspaces/{wid}/open", headers=h)
    assert r2.status_code == 200
    r3 = client.get(f"/api/workspaces/{wid}/ask/sessions", headers=h)
    titles = [s["title"] for s in r3.json()["sessions"]]
    assert titles.count("General") == 1


# ---- 3) project session numbering ----


def test_project_sessions_numbered_from_1(client):
    h = signup(client, "m8-num@example.com")
    ws = create_ws(client, h)
    p1 = create_project(client, h, ws["id"])
    p2 = create_project(client, h, ws["id"], name="P2")
    for pid in (p1["id"], p2["id"]):
        r = client.get(f"/api/workspaces/{ws['id']}/projects/{pid}/ask/sessions",
                       headers=h)
        assert r.status_code == 200, r.text
        positions = [s.get("position") for s in r.json()["sessions"]]
        # proyek baru: 0 sesi (numbering berlaku saat sesi dibuat)
        assert positions == []
    r = client.post(f"/api/workspaces/{ws['id']}/projects/{p1['id']}/ask",
                    headers=h, json={"question": "halo"})
    assert r.status_code == 200, r.text
    r = client.get(f"/api/workspaces/{ws['id']}/projects/{p1['id']}/ask/sessions",
                   headers=h)
    sessions = r.json()["sessions"]
    assert len(sessions) == 1
    assert sessions[0]["position"] == 1


# ---- 4) DELETE /api/workspaces/{id} cascade ----


def test_delete_workspace_cascades(client):
    h = signup(client, "m8-delws@example.com")
    other = signup(client, "m8-delws-other@example.com")
    ws = create_ws(client, h)
    wid = ws["id"]
    p = create_project(client, h, wid)
    add_doc(client, h, wid, p["id"])

    r = client.delete(f"/api/workspaces/{wid}", headers=h)
    assert r.status_code == 200, r.text
    assert r.json() == {"ok": True, "deleted": True, "undoable": False}

    assert _rows(client, "Workspace") == []
    assert _rows(client, "Project") == []
    assert _rows(client, "Document") == []
    sess = [s for s in _rows(client, "AskSession")]
    for s in sess:
        assert s.scope_id != wid
    # IDOR: 404, bukan 403
    r = client.delete(f"/api/workspaces/{wid}", headers=other)
    assert r.status_code == 404
    r = client.get(f"/api/workspaces/{wid}", headers=h)
    assert r.status_code == 404


# ---- 5) DELETE /api/library/{id} (journal item hard delete) ----


def test_delete_library_item(client):
    h = signup(client, "m8-dellib@example.com")
    # buat paper via from-paper (workspace_file source=search_saved)
    ws = create_ws(client, h)
    p = create_project(client, h, ws["id"])
    r = client.post(f"/api/projects/{p['id']}/documents/from-paper",
                    json={"title": "Paper X", "text": "abstrak"},
                    headers=h)
    assert r.status_code == 201, r.text
    fid = r.json()["file_id"]
    r = client.delete(f"/api/library/{fid}", headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["ok"] is True
    rows = [f for f in _rows(client, "WorkspaceFile") if f.id == fid]
    assert rows == []
    # delete kedua kali -> 404
    r = client.delete(f"/api/library/{fid}", headers=h)
    assert r.status_code == 404
    # IDOR: file milik orang lain
    h2 = signup(client, "m8-dellib2@example.com")
    ws2 = create_ws(client, h2)
    p2 = create_project(client, h2, ws2["id"])
    r = client.post(f"/api/projects/{p2['id']}/documents/from-paper",
                    json={"title": "P2", "text": "x"}, headers=h2)
    fid2 = r.json()["file_id"]
    r = client.delete(f"/api/library/{fid2}", headers=h)  # user pertama
    assert r.status_code == 404


# ---- 6) DELETE /api/account ----


def test_delete_account(client):
    h = signup(client, "m8-delacct@example.com")
    ws = create_ws(client, h)
    p = create_project(client, h, ws["id"])
    add_doc(client, h, ws["id"], p["id"])

    r = client.request("DELETE", "/api/account", headers=h,
                       json={"password": MOCK_PASSWORD, "confirm": True})
    assert r.status_code == 200, r.text
    assert r.json()["ok"] is True

    assert _rows(client, "User") == []
    assert _rows(client, "Workspace") == []
    assert _rows(client, "Project") == []
    assert _rows(client, "WorkspaceFile") == []
    assert _rows(client, "Session") == []
    # token tidak valid lagi
    r = client.get("/api/profile", headers=h)
    assert r.status_code == 401


def test_delete_account_requires_confirm(client):
    h = signup(client, "m8-delacct2@example.com")
    r = client.request("DELETE", "/api/account", headers=h,
                       json={"password": MOCK_PASSWORD})
    assert r.status_code == 422, r.text
    r = client.request("DELETE", "/api/account", headers=h,
                       json={"password": MOCK_PASSWORD, "confirm": False})
    assert r.status_code == 422, r.text
    # password salah -> 401/403
    r = client.request("DELETE", "/api/account", headers=h,
                       json={"password": "salah", "confirm": True})
    assert r.status_code in (401, 403)
    assert _rows(client, "User") != []


def test_delete_project_position_renumber(client):
    h = signup(client, "m8-renum@example.com")
    ws = create_ws(client, h)
    p = create_project(client, h, ws["id"])
    # 2 sesi
    for q in ("q1", "q2"):
        r = client.post(f"/api/workspaces/{ws['id']}/projects/{p['id']}/ask",
                        headers=h, json={"question": q})
        assert r.status_code == 200, r.text
    r = client.get(f"/api/workspaces/{ws['id']}/projects/{p['id']}/ask/sessions",
                   headers=h)
    positions = sorted(s["position"] for s in r.json()["sessions"])
    assert positions == [1, 2]
    # hapus sesi pertama -> sisanya direnumber jadi 1
    sid = r.json()["sessions"][0]["id"]
    r = client.delete(f"/api/ask/sessions/{sid}", headers=h)
    assert r.status_code == 200, r.text
    r = client.get(f"/api/workspaces/{ws['id']}/projects/{p['id']}/ask/sessions",
                   headers=h)
    positions = [s["position"] for s in r.json()["sessions"]]
    assert positions == [1]
