# RUN_ID=a7597e79-9dce-4669-8094-32d5ecdb4879
"""W20 (C): TEST KONTRAK — kunci bentuk respons /api/dashboard.

Kunci ADDITIVITY: field LAMA yang dibaca FE versi ff3e11c
(src/components/dashboard-v2/shared.ts: DashData/DashWorkspace/DashProject,
src/components/dashboard-v2/Sections.tsx: recent_projects rows) TETAP ada
di samping field baru W20 (level, field_of_study, last_opened_at pada
workspace). Field lama tidak boleh dihapus/di-rename.
"""
from __future__ import annotations

import importlib

import pytest
from fastapi.testclient import TestClient

MOCK_PASSWORD = "password123"

# ---- bentuk field LAMA persis kontrak FE ff3e11c (shared.ts) ----
DASH_TOP_KEYS = {"user", "workspaces", "recent_projects"}
DASH_USER_KEYS = {"user_id", "email", "name"}
WS_KEYS_FF3E11C = {"id", "name", "type", "project_count", "description",
                   "output_language", "citation_style", "created_at", "updated_at"}
RP_KEYS_FF3E11C = {"id", "workspace_id", "workspace_name", "name", "purpose",
                   "status", "created_at", "updated_at", "last_opened_at"}
# ---- field BARU W20 (additive) ----
WS_KEYS_W20 = {"level", "field_of_study", "last_opened_at"}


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


def test_dashboard_contract_old_and_new_fields(client):
    h = signup(client, "w20c-contract@example.com")
    ws = client.post("/api/workspaces", headers=h, json={
        "name": "Economics", "type": "research_paper",
        "description": "Thesis ekonomi", "level": "phd",
        "field_of_study": "Economics"}).json()
    pid = client.post(f"/api/workspaces/{ws['id']}/projects", headers=h,
                      json={"name": "BAB 1"}).json()["id"]

    d = client.get("/api/dashboard", headers=h)
    assert d.status_code == 200, d.text
    body = d.json()

    # bentuk top-level persis kontrak lama (tanpa tambahan/hilang)
    assert set(body.keys()) == DASH_TOP_KEYS, body.keys()
    # user: field lama
    assert set(body["user"].keys()) == DASH_USER_KEYS
    # workspaces: field lama + field baru W20 (superset, additive)
    assert len(body["workspaces"]) >= 1
    for w in body["workspaces"]:
        assert WS_KEYS_FF3E11C <= set(w.keys()), w.keys()
        assert WS_KEYS_W20 <= set(w.keys()), w.keys()
        # tipe nilai field lama tetap sesuai kontrak FE
        assert isinstance(w["id"], str) and w["name"] == "Economics"
        assert w["type"] is None or isinstance(w["type"], str)  # ponytail: tipe nilai, bukan enum, supaya legacy 'Thesis' lolos
        assert isinstance(w["project_count"], int)
    # recent_projects: field lama utuh (Sections.tsx baca semuanya)
    rp = [p for p in body["recent_projects"] if p["id"] == pid]
    assert rp, "project baru harus muncul di recent_projects"
    assert set(rp[0].keys()) == RP_KEYS_FF3E11C, rp[0].keys()
    assert rp[0]["workspace_name"] == "Economics"
    assert rp[0]["name"] == "BAB 1"


def test_dashboard_contract_empty_user(client):
    """User tanpa workspace/project: bentuk tetap sama (list kosong, bukan null)."""
    h = signup(client, "w20c-empty@example.com")
    body = client.get("/api/dashboard", headers=h).json()
    assert set(body.keys()) == DASH_TOP_KEYS
    assert body["workspaces"] == []
    assert body["recent_projects"] == []


def test_dashboard_contract_recent_field_types(client):
    """Tipe nilai recent_projects sesuai parser FE (string|null, bukan objek)."""
    h = signup(client, "w20c-types@example.com")
    ws = client.post("/api/workspaces", headers=h,
                     json={"name": "W", "type": "essay"}).json()
    client.post(f"/api/workspaces/{ws['id']}/projects", headers=h,
                json={"name": "P1"})
    body = client.get("/api/dashboard", headers=h).json()
    for p in body["recent_projects"]:
        for k in ("purpose", "status", "created_at", "updated_at", "last_opened_at"):
            assert p[k] is None or isinstance(p[k], str), (k, p[k])
        assert isinstance(p["id"], str) and isinstance(p["workspace_id"], str)
        assert isinstance(p["workspace_name"], str) and isinstance(p["name"], str)
