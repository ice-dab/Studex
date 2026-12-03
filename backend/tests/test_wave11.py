# RUN_ID=e01a9337-c756-4ecb-8559-67193795949d
"""W11: POST /api/workspaces menerima field modal "New workspace".

Deterministik (sqlite per-test via fixture pattern test_wave9). Kontrak
response 201 _ws_out diperluas dengan description/output_language/citation_style
— field lama tidak berubah; backward compat request {"name"} tetap 201.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

MOCK_PASSWORD = "password123"

WS_KEYS = {"id", "name", "type", "project_count", "description",
           "output_language", "citation_style", "level", "field_of_study",
           "last_opened_at", "created_at", "updated_at"}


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


def signup(client, email: str, name: str = "W11 User") -> dict:
    r = client.post("/api/auth/signup", json={"email": email, "password": MOCK_PASSWORD, "name": name})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


# ---- schema ----


def test_schema_columns(client):
    from sqlalchemy import inspect as sa_inspect

    import app.db as db_mod

    insp = sa_inspect(db_mod.engine)
    wcols = {c["name"] for c in insp.get_columns("workspaces")}
    assert {"description", "output_language", "citation_style"} <= wcols


def test_idempotent_alter(client):
    """DB lama (tanpa kolom W11): init_db harus ADD COLUMN kembali, dan
    pemanggilan kedua tidak error (idempoten)."""
    from sqlalchemy import inspect as sa_inspect

    import app.db as db_mod

    with db_mod.engine.begin() as conn:
        conn.exec_driver_sql("ALTER TABLE workspaces DROP COLUMN description")
    db_mod.init_db()  # harus ALTER TABLE ADD COLUMN kembali
    insp = sa_inspect(db_mod.engine)
    assert "description" in {c["name"] for c in insp.get_columns("workspaces")}
    db_mod.init_db()  # idempoten: tidak raise duplicate column
    assert "description" in {c["name"] for c in sa_inspect(db_mod.engine).get_columns("workspaces")}


# ---- POST /api/workspaces ----


def test_create_full(client):
    h = signup(client, "w11-full@example.com")
    r = client.post("/api/workspaces", headers=h, json={
        "name": "Research Methods",
        "type": "research_paper",
        "description": "Kelas riset dasar",
        "output_language": "ms",
        "citation_style": "ieee",
    })
    assert r.status_code == 201, r.text
    body = r.json()
    assert set(body) == WS_KEYS
    assert body["name"] == "Research Methods"
    assert body["type"] == "research_paper"
    assert body["project_count"] == 0
    assert body["description"] == "Kelas riset dasar"
    assert body["output_language"] == "ms"
    assert body["citation_style"] == "ieee"
    assert body["created_at"] and body["updated_at"]


def test_create_minimal_name_only_backcompat(client):
    """Request lama hanya {"name"}: 201, type default "research_paper" (bukan 422)."""
    h = signup(client, "w11-minimal@example.com")
    r = client.post("/api/workspaces", headers=h, json={"name": "Thesis AI"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert set(body) == WS_KEYS
    assert body["type"] == "research_paper"
    assert body["description"] == ""
    assert body["output_language"] == "en"
    assert body["citation_style"] == "apa7"


def test_create_type_invalid_422(client):
    h = signup(client, "w11-type@example.com")
    r = client.post("/api/workspaces", headers=h, json={"name": "X", "type": "bogus"})
    assert r.status_code == 422, r.text


def test_create_description_too_long_422(client):
    h = signup(client, "w11-desc@example.com")
    r = client.post("/api/workspaces", headers=h,
                    json={"name": "X", "type": "essay", "description": "z" * 401})
    assert r.status_code == 422, r.text


def test_create_name_blank_422(client):
    h = signup(client, "w11-blank@example.com")
    r = client.post("/api/workspaces", headers=h, json={"name": "   "})
    assert r.status_code == 422, r.text


def test_create_name_200_ok(client):
    """name 1..200 — 200 char diterima (frontend clamp 80, backend longgar)."""
    h = signup(client, "w11-namelong@example.com")
    r = client.post("/api/workspaces", headers=h, json={"name": "n" * 200})
    assert r.status_code == 201, r.text
    assert r.json()["name"] == "n" * 200


def test_create_optional_enums_invalid_422(client):
    h = signup(client, "w11-enum@example.com")
    assert client.post("/api/workspaces", headers=h,
                       json={"name": "X", "output_language": "fr"}).status_code == 422
    assert client.post("/api/workspaces", headers=h,
                       json={"name": "X", "citation_style": "apa6"}).status_code == 422


def test_create_requires_auth(client):
    r = client.post("/api/workspaces", json={"name": "Nope"})
    assert r.status_code == 401


# ---- GET /api/workspaces memuat field baru ----


def test_get_list_has_new_fields(client):
    h = signup(client, "w11-list@example.com")
    r = client.post("/api/workspaces", headers=h, json={
        "name": "Coursework WS", "type": "assignment", "description": "desc"})
    assert r.status_code == 201, r.text
    r = client.get("/api/workspaces", headers=h)
    assert r.status_code == 200, r.text
    items = r.json()["workspaces"]
    match = [w for w in items if w["name"] == "Coursework WS"]
    assert len(match) == 1
    for w in items:
        assert WS_KEYS <= set(w)
    assert match[0]["type"] == "assignment"
    assert match[0]["description"] == "desc"
    assert match[0]["output_language"] == "en"
    assert match[0]["citation_style"] == "apa7"


# ---- PATCH lama tetap jalan (tidak diubah) ----


def test_patch_still_works(client):
    h = signup(client, "w11-patch@example.com")
    r = client.post("/api/workspaces", headers=h, json={"name": "W", "type": "journal"})
    wid = r.json()["id"]
    r = client.patch(f"/api/workspaces/{wid}", json={"type": "  Free text  "}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["type"] == "Free text"
    assert r.json()["name"] == "W"
    # field W11 tidak terganggu oleh PATCH lama
    assert r.json()["description"] == ""
    r = client.patch(f"/api/workspaces/{wid}", json={"name": "Renamed"}, headers=h)
    assert r.status_code == 200 and r.json()["name"] == "Renamed"
