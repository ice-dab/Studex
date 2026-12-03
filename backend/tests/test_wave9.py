# RUN_ID=b06d9d00-43c0-4ff9-bf1b-a803488b8f26
"""W9-B1: dashboard data API per docs/DASHBOARD-SPEC.md §10.

Deterministik (DB sqlite per-test via fixture pattern test_wave7). Kontrak
GET /api/dashboard dikunci — perubahan bentuk wajib koordinasi ke lead.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

MOCK_PASSWORD = "password123"

WS_KEYS = {"id", "name", "type", "project_count", "description",
           "output_language", "citation_style", "level", "field_of_study",
           "last_opened_at", "created_at", "updated_at"}
RP_KEYS = {"id", "workspace_id", "workspace_name", "name", "purpose", "status",
           "created_at", "updated_at", "last_opened_at"}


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


def signup(client, email: str, name: str = "W9 User") -> dict:
    r = client.post("/api/auth/signup", json={"email": email, "password": MOCK_PASSWORD, "name": name})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def make_ws(client, h) -> str:
    # W20: auto-create dihapus — buat eksplisit (nama sama, tetap teruji).
    r = client.post("/api/workspaces", json={"name": "My Workspace"}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def make_proj(client, h, wid: str, name: str) -> str:
    r = client.post(f"/api/workspaces/{wid}/projects", json={"name": name}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def get_dashboard(client, h) -> dict:
    r = client.get("/api/dashboard", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


# ---- schema ----


def test_schema_columns(client):
    from sqlalchemy import inspect as sa_inspect

    import app.db as db_mod

    insp = sa_inspect(db_mod.engine)
    wcols = {c["name"] for c in insp.get_columns("workspaces")}
    pcols = {c["name"] for c in insp.get_columns("projects")}
    assert "type" in wcols
    assert {"purpose", "status", "last_opened_at"} <= pcols


def test_idempotent_alter(client):
    """Simulate DB lama (tanpa kolom baru): init_db harus ADD COLUMN kembali,
    dan pemanggilan kedua tidak error (idempoten)."""
    from sqlalchemy import inspect as sa_inspect

    import app.db as db_mod

    with db_mod.engine.begin() as conn:
        conn.exec_driver_sql("ALTER TABLE workspaces DROP COLUMN type")
        conn.exec_driver_sql("ALTER TABLE projects DROP COLUMN last_opened_at")
    db_mod.init_db()  # harus ALTER TABLE ADD COLUMN kembali
    insp = sa_inspect(db_mod.engine)
    wcols = {c["name"] for c in insp.get_columns("workspaces")}
    pcols = {c["name"] for c in insp.get_columns("projects")}
    assert "type" in wcols
    assert "last_opened_at" in pcols
    db_mod.init_db()  # idempoten: tidak raise duplicate column
    assert "type" in {c["name"] for c in sa_inspect(db_mod.engine).get_columns("workspaces")}


# ---- GET /api/dashboard: bentuk kontrak ----


def test_dashboard_shape_new_user(client):
    h = signup(client, "w9-new@example.com", name="Rani")
    d = get_dashboard(client, h)
    assert list(d) == ["user", "workspaces", "recent_projects"]
    assert set(d["user"]) == {"user_id", "email", "name"}
    assert d["user"]["email"] == "w9-new@example.com"
    assert d["user"]["name"] == "Rani"
    assert d["user"]["user_id"]
    assert d["workspaces"] == []
    assert d["recent_projects"] == []


def test_dashboard_requires_auth(client):
    r = client.get("/api/dashboard")
    assert r.status_code == 401


def test_dashboard_contract(client):
    h = signup(client, "w9-full@example.com", name="Adi Pratama")
    wid = make_ws(client, h)  # "My Workspace" (auto)
    r = client.post("/api/workspaces", json={"name": "Second ws"}, headers=h)
    assert r.status_code == 201, r.text
    pids = [make_proj(client, h, wid, f"P{i}") for i in range(3)]

    # touch dua proyek: P1 lebih dulu, P0 terakhir -> urutan recent: P0, P1, P2
    client.get(f"/api/workspaces/{wid}/projects/{pids[1]}", headers=h)
    client.get(f"/api/workspaces/{wid}/projects/{pids[0]}", headers=h)

    # metadata baru
    r = client.patch(f"/api/workspaces/{wid}", json={"type": "  Thesis  "}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["type"] == "Thesis"
    r = client.patch(
        f"/api/workspaces/{wid}/projects/{pids[0]}",
        json={"purpose": "Check sources", "status": "in_review"}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["purpose"] == "Check sources"
    assert r.json()["status"] == "in_review"
    assert r.json()["name"] == "P0"  # kolom lain tidak berubah

    d = get_dashboard(client, h)

    # workspaces: SEMUA milik user, sort updated_at DESC
    ws = d["workspaces"]
    assert len(ws) == 2
    for w in ws:
        assert set(w) == WS_KEYS
    assert ws[0]["id"] == wid  # baru di-PATCH -> paling baru
    assert ws[0]["type"] == "Thesis"
    assert ws[0]["name"] == "My Workspace"
    assert ws[0]["project_count"] == 3
    assert ws[1]["type"] == "research_paper"  # W11: default type (dulu None)
    assert ws[1]["project_count"] == 0

    # recent_projects: 5 teratas, last_opened_at DESC NULLS LAST
    rp = d["recent_projects"]
    assert len(rp) == 3
    for p in rp:
        assert set(p) == RP_KEYS
    assert [p["id"] for p in rp] == [pids[0], pids[1], pids[2]]
    assert rp[0]["workspace_name"] == "My Workspace"
    assert rp[0]["workspace_id"] == wid
    assert rp[0]["purpose"] == "Check sources"
    assert rp[0]["status"] == "in_review"
    assert rp[0]["last_opened_at"] is not None
    assert rp[2]["last_opened_at"] is None

    # user.name ikut (kolom users.name sudah ada, skema users tidak berubah)
    assert d["user"]["name"] == "Adi Pratama"


def test_dashboard_isolation(client):
    h_a = signup(client, "w9-iso-a@example.com")
    h_b = signup(client, "w9-iso-b@example.com")
    wid = make_ws(client, h_a)
    make_proj(client, h_a, wid, "A proj")
    d_b = get_dashboard(client, h_b)
    assert d_b["workspaces"] == []
    assert d_b["recent_projects"] == []


def test_recent_fallback_updated_at(client):
    """Belum ada last_opened_at sama sekali -> fallback sort updated_at DESC
    supaya daftar tidak kosong (didokumentasikan di docstring endpoint)."""
    h = signup(client, "w9-fallback@example.com")
    wid = make_ws(client, h)
    p0 = make_proj(client, h, wid, "First")
    p1 = make_proj(client, h, wid, "Second")
    # bump updated_at p0 via rename -> p0 paling baru
    r = client.patch(f"/api/workspaces/{wid}/projects/{p0}", json={"name": "First!"}, headers=h)
    assert r.status_code == 200, r.text
    d = get_dashboard(client, h)
    rp = d["recent_projects"]
    assert [p["id"] for p in rp] == [p0, p1]
    assert all(p["last_opened_at"] is None for p in rp)


def test_recent_limit_five(client):
    h = signup(client, "w9-limit@example.com")
    wid = make_ws(client, h)
    pids = [make_proj(client, h, wid, f"P{i}") for i in range(7)]
    for pid in pids:
        client.get(f"/api/workspaces/{wid}/projects/{pid}", headers=h)
    d = get_dashboard(client, h)
    assert len(d["recent_projects"]) == 5
    # dibuka paling akhir = paling atas
    assert d["recent_projects"][0]["id"] == pids[-1]


# ---- PATCH opsional ----


def test_patch_workspace_type(client):
    h = signup(client, "w9-wstype@example.com")
    wid = make_ws(client, h)
    # type saja: name tidak berubah
    r = client.patch(f"/api/workspaces/{wid}", json={"type": "Coursework"}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["type"] == "Coursework"
    assert r.json()["name"] == "My Workspace"
    # name + type bersamaan
    r = client.patch(f"/api/workspaces/{wid}", json={"name": "Renamed", "type": "Review"}, headers=h)
    assert r.json() == {**r.json(), "name": "Renamed", "type": "Review"}
    assert r.json()["name"] == "Renamed" and r.json()["type"] == "Review"
    # trim
    r = client.patch(f"/api/workspaces/{wid}", json={"type": "  Review  "}, headers=h)
    assert r.json()["type"] == "Review"
    # blank -> null
    r = client.patch(f"/api/workspaces/{wid}", json={"type": "   "}, headers=h)
    assert r.json()["type"] is None
    # max 64: 422, terlalu panjang ditolak
    r = client.patch(f"/api/workspaces/{wid}", json={"type": "a" * 80}, headers=h)
    assert r.status_code == 422, r.text
    # body kosong: no-op 200
    r = client.patch(f"/api/workspaces/{wid}", json={}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["name"] == "Renamed"
    # PATCH name lama tetap jalan (kompatibilitas wave7)
    r = client.patch(f"/api/workspaces/{wid}", json={"name": "Again"}, headers=h)
    assert r.status_code == 200 and r.json()["name"] == "Again"


def test_patch_project_purpose_status(client):
    h = signup(client, "w9-pmeta@example.com")
    wid = make_ws(client, h)
    pid = make_proj(client, h, wid, "Ch2")
    r = client.patch(f"/api/workspaces/{wid}/projects/{pid}",
                     json={"purpose": "Check source credibility before drafting"},
                     headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["purpose"] == "Check source credibility before drafting"
    assert r.json()["name"] == "Ch2"
    r = client.patch(f"/api/workspaces/{wid}/projects/{pid}", json={"status": "verified"}, headers=h)
    assert r.json()["status"] == "verified"
    # enum invalid -> 422
    for bad in ("bogus", "Verified", 1):
        r = client.patch(f"/api/workspaces/{wid}/projects/{pid}", json={"status": bad}, headers=h)
        assert r.status_code == 422, r.text
    # purpose max 200: 422, terlalu panjang ditolak
    r = client.patch(f"/api/workspaces/{wid}/projects/{pid}", json={"purpose": "z" * 999}, headers=h)
    assert r.status_code == 422, r.text
    # body kosong: no-op 200
    r = client.patch(f"/api/workspaces/{wid}/projects/{pid}", json={}, headers=h)
    assert r.status_code == 200 and r.json()["name"] == "Ch2"
    # name-only tetap jalan (kompatibilitas wave7)
    r = client.patch(f"/api/workspaces/{wid}/projects/{pid}", json={"name": "Ch2 lit"}, headers=h)
    assert r.status_code == 200 and r.json()["name"] == "Ch2 lit"


def test_patch_404_cross_user(client):
    h_a = signup(client, "w9-x-a@example.com")
    h_b = signup(client, "w9-x-b@example.com")
    wid = make_ws(client, h_a)
    pid = make_proj(client, h_a, wid, "A")
    assert client.patch(f"/api/workspaces/{wid}", json={"type": "Thesis"}, headers=h_b).status_code == 404
    assert client.patch(f"/api/workspaces/{wid}/projects/{pid}",
                        json={"status": "draft"}, headers=h_b).status_code == 404


# ---- touch last_opened_at ----


def test_project_detail_touches_last_opened(client):
    h = signup(client, "w9-touch@example.com")
    wid = make_ws(client, h)
    pid = make_proj(client, h, wid, "T")
    r = client.get(f"/api/workspaces/{wid}/projects/{pid}", headers=h)
    assert r.status_code == 200, r.text
    proj = r.json()["project"]
    assert proj["last_opened_at"] is not None
    d = get_dashboard(client, h)
    assert d["recent_projects"][0]["id"] == pid
    assert d["recent_projects"][0]["last_opened_at"] is not None
    # non-pemilik: 404, tidak menyentuh
    h_b = signup(client, "w9-touch-b@example.com")
    assert client.get(f"/api/workspaces/{wid}/projects/{pid}", headers=h_b).status_code == 404
    d_b = get_dashboard(client, h_b)
    assert d_b["recent_projects"] == []
