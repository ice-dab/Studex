"""Wave 7: workspace -> project hierarchy + persisted ask.

Deterministic: RESEARCH_LLM_PROVIDER=extractive (offline). Pattern fixture
mengikuti test_wave5_f4 / test_wave6 (DB sqlite terpisah per test).
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

MOCK_EMAIL = "wave7@example.com"
MOCK_PASSWORD = "password123"

ALPHA = """The telescope aperture is 3.5 meters wide.
The mirror is made of fused silica.
"""

BETA = """The survey collected 500 responses from students.
Descriptive statistics summarise the survey data.
"""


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


def signup(client, email=MOCK_EMAIL) -> dict:
    r = client.post("/api/auth/signup", json={"email": email, "password": MOCK_PASSWORD, "name": "W7"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def upload(client, h, data: bytes, name: str) -> str:
    r = client.post("/api/files/upload", files={"file": (name, data, "application/octet-stream")}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["file_id"]


def make_ws(client, h) -> str:
    # W20: auto-create "My Workspace" dihapus — buat eksplisit lewat POST.
    r = client.post("/api/workspaces", json={"name": "My Workspace"}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def make_proj(client, h, wid: str, name: str = "Thesis") -> str:
    r = client.post(f"/api/workspaces/{wid}/projects", json={"name": name}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["id"]


# ---- W7-1: workspaces CRUD (W20: auto-create dihapus) ----


def test_workspaces_no_autocreate_empty_list(client):
    """W20: user baru -> list kosong, TIDAK ada row "My Workspace" dibuat."""
    h = signup(client)
    r1 = client.get("/api/workspaces", headers=h)
    assert r1.status_code == 200, r1.text
    assert r1.json()["workspaces"] == []
    r2 = client.get("/api/workspaces", headers=h)
    assert r2.json()["workspaces"] == []  # tetap kosong (tidak ada side-effect)


def test_workspace_create_and_rename(client):
    h = signup(client)
    r = client.post("/api/workspaces", json={"name": "Side"}, headers=h)
    assert r.status_code == 201, r.text
    wid = r.json()["id"]
    r2 = client.patch(f"/api/workspaces/{wid}", json={"name": "Side 2"}, headers=h)
    assert r2.status_code == 200
    assert r2.json()["name"] == "Side 2"


def test_workspace_of_other_user_404(client):
    h1 = signup(client, email="w7a@example.com")
    wid = make_ws(client, h1)
    h2 = signup(client, email="w7b@example.com")
    assert client.get(f"/api/workspaces/{wid}/projects", headers=h2).status_code == 404
    assert client.get("/api/workspaces", headers=h2).status_code == 200  # own auto-create


def test_workspace_name_validation(client):
    h = signup(client)
    assert client.post("/api/workspaces", json={"name": ""}, headers=h).status_code == 422


def test_workspaces_unauth_401(client):
    assert client.get("/api/workspaces").status_code == 401


# ---- W7-2: projects CRUD + counts ----


def test_project_lifecycle(client):
    h = signup(client)
    wid = make_ws(client, h)
    pid = make_proj(client, h, wid, "Thesis")
    fid = upload(client, h, ALPHA.encode(), "alpha.txt")
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/documents", json={"file_id": fid}, headers=h)
    assert r.status_code == 201, r.text
    r = client.get(f"/api/workspaces/{wid}/projects", headers=h)
    proj = next(p for p in r.json()["projects"] if p["id"] == pid)
    assert proj["document_count"] == 1
    assert proj["ask_session_count"] == 0
    r = client.patch(f"/api/workspaces/{wid}/projects/{pid}", json={"name": "Thesis 2"}, headers=h)
    assert r.json()["name"] == "Thesis 2"


def test_project_delete_keeps_file(client):
    h = signup(client)
    wid = make_ws(client, h)
    pid = make_proj(client, h, wid)
    fid = upload(client, h, ALPHA.encode(), "alpha.txt")
    client.post(f"/api/workspaces/{wid}/projects/{pid}/documents", json={"file_id": fid}, headers=h)
    client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", json={"question": "What is the aperture width?"}, headers=h)
    r = client.delete(f"/api/workspaces/{wid}/projects/{pid}", headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["ok"] is True
    # project gone
    assert client.get(f"/api/workspaces/{wid}/projects/{pid}", headers=h).status_code == 404
    # file still in library
    files = client.get("/api/files", headers=h).json()["files"]
    assert any(f["id"] == fid for f in files)


def test_project_of_other_workspace_user_404(client):
    h1 = signup(client, email="w7c@example.com")
    wid1 = make_ws(client, h1)
    pid1 = make_proj(client, h1, wid1)
    h2 = signup(client, email="w7d@example.com")
    wid2 = make_ws(client, h2)
    assert client.get(f"/api/workspaces/{wid2}/projects/{pid1}", headers=h2).status_code == 404
    assert client.post(f"/api/workspaces/{wid2}/projects/{pid1}/documents", json={"file_id": "x"}, headers=h2).status_code == 404


# ---- W7-3: documents attach/detach/purge ----


def test_attach_same_file_twice_409(client):
    h = signup(client)
    wid = make_ws(client, h)
    pid = make_proj(client, h, wid)
    fid = upload(client, h, ALPHA.encode(), "alpha.txt")
    r1 = client.post(f"/api/workspaces/{wid}/projects/{pid}/documents", json={"file_id": fid}, headers=h)
    r2 = client.post(f"/api/workspaces/{wid}/projects/{pid}/documents", json={"file_id": fid}, headers=h)
    assert r1.status_code == 201
    assert r2.status_code == 409


def test_attach_other_users_file_404(client):
    h1 = signup(client, email="w7e@example.com")
    fid = upload(client, h1, ALPHA.encode(), "alpha.txt")
    h2 = signup(client, email="w7f@example.com")
    wid = make_ws(client, h2)
    pid = make_proj(client, h2, wid)
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/documents", json={"file_id": fid}, headers=h2)
    assert r.status_code == 404


def test_one_file_in_two_projects(client):
    h = signup(client)
    wid = make_ws(client, h)
    p1 = make_proj(client, h, wid, "One")
    p2 = make_proj(client, h, wid, "Two")
    fid = upload(client, h, ALPHA.encode(), "alpha.txt")
    for p in (p1, p2):
        r = client.post(f"/api/workspaces/{wid}/projects/{p}/documents", json={"file_id": fid}, headers=h)
        assert r.status_code == 201
    # detach from p1: file still in p2
    r = client.delete(f"/api/workspaces/{wid}/projects/{p1}/documents/{fid}", headers=h)
    assert r.status_code == 200 and r.json()["purged"] is False
    d2 = client.get(f"/api/workspaces/{wid}/projects/{p2}", headers=h).json()["documents"]
    assert any(d["id"] == fid for d in d2)
    d1 = client.get(f"/api/workspaces/{wid}/projects/{p1}", headers=h).json()["documents"]
    assert not any(d["id"] == fid for d in d1)


def test_detach_purge_removes_file_everywhere(client):
    h = signup(client)
    wid = make_ws(client, h)
    p1 = make_proj(client, h, wid, "One")
    p2 = make_proj(client, h, wid, "Two")
    fid = upload(client, h, ALPHA.encode(), "alpha.txt")
    for p in (p1, p2):
        client.post(f"/api/workspaces/{wid}/projects/{p}/documents", json={"file_id": fid}, headers=h)
    r = client.delete(f"/api/workspaces/{wid}/projects/{p1}/documents/{fid}?purge=true", headers=h)
    assert r.status_code == 200 and r.json()["purged"] is True
    files = client.get("/api/files", headers=h).json()["files"]
    assert not any(f["id"] == fid for f in files)
    d2 = client.get(f"/api/workspaces/{wid}/projects/{p2}", headers=h).json()["documents"]
    assert not any(d["id"] == fid for d in d2)


def test_detach_not_attached_404(client):
    h = signup(client)
    wid = make_ws(client, h)
    pid = make_proj(client, h, wid)
    fid = upload(client, h, ALPHA.encode(), "alpha.txt")
    r = client.delete(f"/api/workspaces/{wid}/projects/{pid}/documents/{fid}", headers=h)
    assert r.status_code == 404


def test_project_upload_attaches(client):
    h = signup(client)
    wid = make_ws(client, h)
    pid = make_proj(client, h, wid)
    r = client.post(
        f"/api/workspaces/{wid}/projects/{pid}/upload",
        files={"file": ("beta.txt", BETA.encode(), "text/plain")}, headers=h)
    assert r.status_code == 201, r.text
    fid = r.json()["file_id"]
    docs = client.get(f"/api/workspaces/{wid}/projects/{pid}", headers=h).json()["documents"]
    assert any(d["id"] == fid for d in docs)
    assert docs[0]["kind"] == "txt"


def test_project_upload_bad_ext_400(client):
    h = signup(client)
    wid = make_ws(client, h)
    pid = make_proj(client, h, wid)
    r = client.post(
        f"/api/workspaces/{wid}/projects/{pid}/upload",
        files={"file": ("x.exe", b"mz", "application/octet-stream")}, headers=h)
    assert r.status_code == 400


# ---- W7-4: ask project mode + persistence ----


def test_ask_project_mode_persists(client):
    h = signup(client)
    wid = make_ws(client, h)
    pid = make_proj(client, h, wid, "Thesis")
    fid = upload(client, h, ALPHA.encode(), "alpha.txt")
    client.post(f"/api/workspaces/{wid}/projects/{pid}/documents", json={"file_id": fid}, headers=h)
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask",
                    json={"question": "What is the aperture width?"}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    sid = body["session_id"]
    assert body["mode"] == "extractive"
    assert "3.5" in body["answer"] or "aperture" in body["answer"].lower()
    assert body["citations"]
    cit = body["citations"][0]
    assert cit["page"] >= 1
    assert cit["project_id"] == pid
    assert cit["project_name"] == "Thesis"
    assert cit["file_id"] == fid
    assert cit["file_name"] == "alpha.txt"
    # second ask reuses session
    r2 = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask",
                     json={"question": "What is the mirror made of?", "session_id": sid}, headers=h)
    assert r2.status_code == 200 and r2.json()["session_id"] == sid
    # session history
    rs = client.get(f"/api/workspaces/{wid}/projects/{pid}/ask/sessions", headers=h)
    assert rs.status_code == 200, rs.text
    sess = rs.json()["sessions"]
    assert len(sess) == 1
    assert sess[0]["result_count"] == 2
    assert sess[0]["title"].startswith("What is the aperture")
    # full session detail
    rd = client.get(f"/api/ask/sessions/{sid}", headers=h)
    assert rd.status_code == 200
    det = rd.json()
    assert len(det["results"]) == 2
    assert det["results"][0]["question"] == "What is the aperture width?"
    assert det["results"][1]["citations"][0]["project_name"] == "Thesis"


def test_ask_workspace_mode_cross_project(client):
    h = signup(client)
    wid = make_ws(client, h)
    p1 = make_proj(client, h, wid, "One")
    p2 = make_proj(client, h, wid, "Two")
    f1 = upload(client, h, ALPHA.encode(), "alpha.txt")
    f2 = upload(client, h, BETA.encode(), "beta.txt")
    client.post(f"/api/workspaces/{wid}/projects/{p1}/documents", json={"file_id": f1}, headers=h)
    client.post(f"/api/workspaces/{wid}/projects/{p2}/documents", json={"file_id": f2}, headers=h)
    r = client.post(f"/api/workspaces/{wid}/ask",
                    json={"question": "What summarises the survey data?"}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    cit = body["citations"][0]
    assert cit["project_id"] in (p1, p2)
    assert cit["project_name"] in ("One", "Two")
    assert cit["file_id"] in (f1, f2)
    # provenance must match the actually-cited doc: beta holds the survey text
    assert cit["file_id"] == f2 and cit["project_id"] == p2, cit
    assert "survey" in cit["snippet"].lower()
    # workspace sessions endpoint
    rs = client.get(f"/api/workspaces/{wid}/ask/sessions", headers=h)
    assert len(rs.json()["sessions"]) == 1


def test_ask_no_documents_200_general(client):
    """BUG 2 (TASK-2026-12-03-BUGSITUDEX): 0 dokumen -> 200 mode general."""
    h = signup(client)
    wid = make_ws(client, h)
    pid = make_proj(client, h, wid)
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask",
                    json={"question": "anything"}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["mode"] == "general"
    r2 = client.post(f"/api/workspaces/{wid}/ask", json={"question": "anything"}, headers=h)
    assert r2.status_code == 200, r2.text
    assert r2.json()["mode"] == "general"


def test_ask_session_scope_mismatch_404(client):
    h = signup(client)
    wid = make_ws(client, h)
    p1 = make_proj(client, h, wid, "One")
    p2 = make_proj(client, h, wid, "Two")
    fid = upload(client, h, ALPHA.encode(), "alpha.txt")
    client.post(f"/api/workspaces/{wid}/projects/{p1}/documents", json={"file_id": fid}, headers=h)
    r = client.post(f"/api/workspaces/{wid}/projects/{p1}/ask",
                    json={"question": "q one?"}, headers=h)
    sid = r.json()["session_id"]
    # project session cannot be reused in another project
    r2 = client.post(f"/api/workspaces/{wid}/projects/{p2}/ask",
                     json={"question": "q two?", "session_id": sid}, headers=h)
    assert r2.status_code == 404
    # nor in workspace mode
    r3 = client.post(f"/api/workspaces/{wid}/ask",
                     json={"question": "q three?", "session_id": sid}, headers=h)
    assert r3.status_code == 404


def test_ask_session_other_user_404(client):
    h1 = signup(client, email="w7g@example.com")
    wid = make_ws(client, h1)
    pid = make_proj(client, h1, wid)
    fid = upload(client, h1, ALPHA.encode(), "alpha.txt")
    client.post(f"/api/workspaces/{wid}/projects/{pid}/documents", json={"file_id": fid}, headers=h1)
    sid = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask",
                      json={"question": "q?"}, headers=h1).json()["session_id"]
    h2 = signup(client, email="w7h@example.com")
    assert client.get(f"/api/ask/sessions/{sid}", headers=h2).status_code == 404


def test_ask_unsupported_kind_skipped(client):
    h = signup(client)
    wid = make_ws(client, h)
    pid = make_proj(client, h, wid)
    # png is an allowed upload but not retrievable -> skipped -> 0 chunks
    # BUG 2: 0 chunks -> jawaban umum (200 mode general), bukan 400
    png = bytes.fromhex(
        "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4"
        "890000000a49444154789c6300010000050001"
        "0d0a2db40000000049454e44ae426082")
    fid = upload(client, h, png, "px.png")
    client.post(f"/api/workspaces/{wid}/projects/{pid}/documents", json={"file_id": fid}, headers=h)
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask",
                    json={"question": "anything"}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["mode"] == "general"


# ---- W7-7: F-1 whitespace-only name -> 422 ----


def test_project_create_whitespace_name_422(client):
    h = signup(client)
    wid = make_ws(client, h)
    r = client.post(f"/api/workspaces/{wid}/projects", json={"name": "   "}, headers=h)
    assert r.status_code == 422, r.text


def test_project_rename_whitespace_name_422(client):
    h = signup(client)
    wid = make_ws(client, h)
    pid = make_proj(client, h, wid, "Thesis")
    r = client.patch(f"/api/workspaces/{wid}/projects/{pid}", json={"name": "   "}, headers=h)
    assert r.status_code == 422, r.text
    # nama asli tidak berubah
    assert client.get(f"/api/workspaces/{wid}/projects/{pid}", headers=h).json()["project"]["name"] == "Thesis"


def test_workspace_create_whitespace_name_422(client):
    h = signup(client)
    r = client.post("/api/workspaces", json={"name": "   "}, headers=h)
    assert r.status_code == 422, r.text


# ---- W7-5: TTL skips project files ----


def test_cleanup_skips_project_files(client):
    h = signup(client)
    wid = make_ws(client, h)
    pid = make_proj(client, h, wid)
    f_proj = upload(client, h, ALPHA.encode(), "keep.txt")
    f_free = upload(client, h, BETA.encode(), "ephemeral.txt")
    client.post(f"/api/workspaces/{wid}/projects/{pid}/documents", json={"file_id": f_proj}, headers=h)
    from app.db import Document, SessionLocal, WorkspaceFile
    from datetime import datetime, timedelta, timezone
    db = SessionLocal()
    try:
        old = datetime.now(timezone.utc) - timedelta(hours=48)
        for fid in (f_proj, f_free):
            row = db.get(WorkspaceFile, fid)
            row.created_at = old
        db.commit()
    finally:
        db.close()
    from app.pdfstudio import cleanup_expired_files
    n = cleanup_expired_files(ttl_hours=1)
    assert n == 1
    files = client.get("/api/files", headers=h).json()["files"]
    ids = {f["id"] for f in files}
    assert f_proj in ids
    assert f_free not in ids


# ---- W7-6: back-compat ----


def test_old_research_ask_still_works(client):
    h = signup(client)
    fid = upload(client, h, ALPHA.encode(), "alpha.txt")
    r = client.post("/api/research/ask", json={"file_id": fid, "question": "aperture?"}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert set(body) >= {"answer", "mode", "citations"}
    assert "session_id" not in body
