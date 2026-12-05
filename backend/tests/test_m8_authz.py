# RUN_ID=38a8f909-0e0c-4323-94f8-f6aa0a93d515
"""M8 security hardening: otorisasi endpoint hapus/baca + cascade hapus akun.

(1) tanpa token = 401; (2) user B vs resource A = 403/404 DAN resource A utuh
di DB; (3) baca resource A oleh B = 403/404; (4) hapus akun/workspace/project:
tidak ada baris tersisa + file fisik hilang; konfirmasi server-side.
"""
from __future__ import annotations

import pytest
from sqlalchemy import func, select

from tests.test_m8_backend import (
    MOCK_PASSWORD, add_doc, create_project, create_ws, signup,
)

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def _count(model, **where) -> int:
    import app.db as db_mod
    db = db_mod.SessionLocal()
    try:
        cls = getattr(db_mod, model)
        q = select(func.count()).select_from(cls)
        for k, v in where.items():
            q = q.where(getattr(cls, k) == v)
        return db.scalar(q)
    finally:
        db.close()


def _all_counts() -> dict[str, int]:
    import app.db as db_mod
    db = db_mod.SessionLocal()
    try:
        return {t.name: db.scalar(select(func.count()).select_from(t))
                for t in db_mod.Base.metadata.sorted_tables}
    finally:
        db.close()


def _files_on_disk(root) -> list:
    return [p for p in root.rglob("*") if p.is_file()]


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Seperti test_m8_backend.client, tapi reload SEMUA modul app.* (termasuk
    autopilot_sources yang meng-capture SessionLocal saat import)."""
    import importlib
    import sys

    from fastapi.testclient import TestClient
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "extractive")
    monkeypatch.delenv("ILMU_API_KEY", raising=False)
    import app.db as db_mod
    importlib.reload(db_mod)
    for name in [m for m in list(sys.modules) if m.startswith("app.") and m not in
                 ("app.db", "app.main")]:
        importlib.reload(sys.modules[name])
    import app.main as main_mod
    importlib.reload(main_mod)
    with TestClient(main_mod.app) as c:
        yield c


@pytest.fixture()
def world(client):
    """User A punya semua jenis resource; user B kosong."""
    ha = signup(client, "authz-a@example.com")
    hb = signup(client, "authz-b@example.com")
    wid = create_ws(client, ha)["id"]
    pid = create_project(client, ha, wid)["id"]
    fid = add_doc(client, ha, wid, pid)["file_id"]
    r = client.post(f"/api/workspaces/{wid}/papers", headers=ha, json={"file_id": fid})
    assert r.status_code in (200, 201), r.text
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=ha,
                    json={"question": "apa isi dokumen?"})
    assert r.status_code == 200, r.text
    sid = client.get(f"/api/workspaces/{wid}/projects/{pid}/ask/sessions",
                     headers=ha).json()["sessions"][0]["id"]
    r = client.post(f"/api/projects/{pid}/sources", headers=ha, json={"title": "Src A"})
    assert r.status_code == 201, r.text
    return dict(client=client, ha=ha, hb=hb, wid=wid, pid=pid, fid=fid, sid=sid,
                srcid=r.json()["id"])


def _delete_cases(w):
    wid, pid, fid, sid, srcid = w["wid"], w["pid"], w["fid"], w["sid"], w["srcid"]
    return [  # (label, url, resource_still_exists)
        ("workspace", f"/api/workspaces/{wid}", lambda: _count("Workspace", id=wid) == 1),
        ("project", f"/api/workspaces/{wid}/projects/{pid}",
         lambda: _count("Project", id=pid) == 1),
        ("session", f"/api/ask/sessions/{sid}", lambda: _count("AskSession", id=sid) == 1),
        ("library", f"/api/library/{fid}", lambda: _count("WorkspaceFile", id=fid) == 1),
        ("paper", f"/api/workspaces/{wid}/papers/{fid}",
         lambda: _count("WorkspacePaper", file_id=fid, workspace_id=wid) == 1),
        ("document", f"/api/workspaces/{wid}/projects/{pid}/documents/{fid}?purge=true",
         lambda: _count("Document", file_id=fid, project_id=pid) == 1
         and _count("WorkspaceFile", id=fid) == 1),
        ("source", f"/api/projects/{pid}/sources/{srcid}",
         lambda: _count("ProjectSource", id=srcid) == 1),
    ]


def test_delete_no_token_401(world):
    c = world["client"]
    for label, url, exists in _delete_cases(world):
        assert c.delete(url).status_code == 401, label
        assert exists(), label
    r = c.request("DELETE", "/api/account", json={"password": MOCK_PASSWORD, "confirm": True})
    assert r.status_code == 401
    assert _count("User") == 2


def test_delete_cross_user_denied_and_resource_intact(world):
    c, hb = world["client"], world["hb"]
    for label, url, exists in _delete_cases(world):
        r = c.delete(url, headers=hb)
        assert r.status_code in (403, 404), (label, r.status_code, r.text)
        assert exists(), f"{label}: resource A hilang setelah delete oleh B"
    assert _count("AskResult") >= 1


def test_account_delete_by_b_cannot_touch_a(world):
    """DELETE /account hanya menyasar pemanggil; B tak bisa hapus A."""
    c, hb = world["client"], world["hb"]
    r = c.request("DELETE", "/api/account", headers=hb,
                  json={"password": "bukan-password-b", "confirm": True})
    assert r.status_code in (401, 403)
    assert _count("User") == 2 and _count("Workspace", id=world["wid"]) == 1


def test_read_cross_user_denied(world):
    c, hb = world["client"], world["hb"]
    wid, pid, fid, sid = world["wid"], world["pid"], world["fid"], world["sid"]
    urls = (f"/api/workspaces/{wid}",
            f"/api/workspaces/{wid}/projects/{pid}",
            f"/api/workspaces/{wid}/papers",
            f"/api/workspaces/{wid}/ask/sessions",
            f"/api/workspaces/{wid}/projects/{pid}/ask/sessions",
            f"/api/ask/sessions/{sid}",
            f"/api/files/download/{fid}",
            f"/api/projects/{pid}/sources")
    for url in urls:
        r = c.get(url, headers=hb)
        assert r.status_code in (403, 404), (url, r.status_code, r.text[:120])
    assert all(f["id"] != fid for f in c.get("/api/files", headers=hb).json().get("files", []))
    for url in urls:
        assert c.get(url).status_code == 401, url


def _seed_extras(c, ha, pid):
    """Baris yang tak dibuat endpoint biasa: avatar, brief, topic+matrix, pdf job, stt, transcript."""
    import app.db as db_mod
    r = c.post("/api/me/avatar", headers=ha, files={"file": ("a.png", PNG, "image/png")})
    assert r.status_code == 200, r.text
    db = db_mod.SessionLocal()
    try:
        u = db.scalar(select(db_mod.User).where(db_mod.User.email == "authz-a@example.com"))
        uid = u.id
        t = db_mod.ResearchTopic(user_id=uid, title="t")
        db.add(t)
        db.flush()
        db.add(db_mod.LiteratureMatrix(topic_id=t.id, rows=[]))
        db.add(db_mod.PdfToolJob(user_id=uid, operation="merge"))
        f = db.scalar(select(db_mod.WorkspaceFile).where(db_mod.WorkspaceFile.user_id == uid))
        db.add(db_mod.SttJob(user_id=uid, file_id=f.id))
        db.add(db_mod.Transcript(user_id=uid, file_id=f.id, segments=[]))
        db.add(db_mod.ProjectBrief(project_id=pid, topic="x"))
        db.commit()
    finally:
        db.close()
    return uid


def test_delete_account_leaves_no_rows_and_no_files(world, tmp_path):
    c, ha, pid, hb = world["client"], world["ha"], world["pid"], world["hb"]
    uid = _seed_extras(c, ha, pid)
    root = tmp_path / "workspace"
    assert any("_avatars" in str(p) for p in _files_on_disk(root))
    # data B harus selamat
    wb = create_ws(c, hb)["id"]
    add_doc(c, hb, wb, create_project(c, hb, wb)["id"])

    r = c.request("DELETE", "/api/account", headers=ha,
                  json={"password": MOCK_PASSWORD, "confirm": True})
    assert r.status_code == 200, r.text

    counts = _all_counts()
    assert _count("User", id=uid) == 0
    assert counts["users"] == 1 and counts["workspaces"] == 1 and counts["projects"] == 1
    assert counts["workspace_files"] == 1 and counts["documents"] == 1
    for tname in ("research_topics", "literature_matrices", "pdf_tool_jobs", "stt_jobs",
                  "transcripts", "project_sources", "project_briefs", "ask_results",
                  "workspace_papers", "autopilot_runs", "draft_versions", "sessions"):
        # sessions: hanya token B yang tersisa
        assert counts[tname] == (1 if tname == "sessions" else 0), tname
    left = _files_on_disk(root)
    assert not [p for p in left if "_avatars" in str(p)]
    assert not (root / uid).exists()
    assert len(left) == 1  # file B


@pytest.mark.parametrize("body", [
    {"password": MOCK_PASSWORD},
    {"password": MOCK_PASSWORD, "confirm": False},
    {"password": MOCK_PASSWORD, "confirm": "HAPUS"},
    {"confirm": True},
    {"password": "", "confirm": True},
])
def test_delete_account_bad_confirm_422(world, body):
    r = world["client"].request("DELETE", "/api/account", headers=world["ha"], json=body)
    assert r.status_code == 422, (body, r.status_code)
    assert _count("User") == 2


def test_delete_account_wrong_password_403_keeps_everything(world):
    c = world["client"]
    r = c.request("DELETE", "/api/account", headers=world["ha"],
                  json={"password": "salah-total", "confirm": True})
    assert r.status_code == 403
    assert _count("User") == 2 and _count("Workspace", id=world["wid"]) == 1
    assert c.get(f"/api/workspaces/{world['wid']}", headers=world["ha"]).status_code == 200


def test_delete_project_cascades_project_scoped_rows(world):
    c, ha, wid, pid = world["client"], world["ha"], world["wid"], world["pid"]
    _seed_extras(c, ha, pid)
    r = c.delete(f"/api/workspaces/{wid}/projects/{pid}", headers=ha)
    assert r.status_code == 200, r.text
    for m in ("Project", "ProjectBrief", "ProjectSource", "Document", "DraftVersion",
              "AutopilotRun"):
        assert _count(m) == 0, m
    assert _count("WorkspaceFile", id=world["fid"]) == 1  # file kembali ke library


def test_delete_workspace_cascades_rows_keeps_library_files(world, tmp_path):
    c, ha, wid, pid = world["client"], world["ha"], world["wid"], world["pid"]
    _seed_extras(c, ha, pid)
    r = c.delete(f"/api/workspaces/{wid}", headers=ha)
    assert r.status_code == 200, r.text
    for m in ("Workspace", "Project", "ProjectBrief", "ProjectSource", "Document",
              "WorkspacePaper", "AskResult"):
        assert _count(m) == 0, m
    # keputusan: hanya sesi 'General'-nya yang hilang; sesi workspace lain tidak ada
    assert _count("AskSession", scope_id=wid) == 0
    # keputusan: file library user-level TIDAK ikut terhapus (DB + disk)
    assert _count("WorkspaceFile", id=world["fid"]) == 1
    assert any(world["fid"] in str(p) for p in _files_on_disk(tmp_path / "workspace"))
