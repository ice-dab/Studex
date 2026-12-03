# RUN_ID=b395b27e-7536-497c-9506-a26414a5988f
"""W20: workspace entity lengkap + recency + template per tipe + legacy hide.

Deterministik (sqlite per-test, pattern test_wave11). ILMU_API_KEY dihapus
-> template "others" jatuh ke fallback generik (jalur LLM di-mock di satu
test terpisah).
"""
from __future__ import annotations

import importlib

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


def create_ws(client, h, **body) -> dict:
    r = client.post("/api/workspaces", headers=h, json=body)
    assert r.status_code == 201, r.text
    return r.json()


# ---- create: others wajib description ----


def test_create_others_without_description_422(client):
    h = signup(client, "w20-o1@example.com")
    r = client.post("/api/workspaces", headers=h,
                    json={"name": "X", "type": "others"})
    assert r.status_code == 422, r.text
    assert "description" in r.text


def test_create_others_blank_description_422(client):
    h = signup(client, "w20-o2@example.com")
    r = client.post("/api/workspaces", headers=h,
                    json={"name": "X", "type": "others", "description": "   "})
    assert r.status_code == 422, r.text


def test_create_others_with_description_201(client):
    h = signup(client, "w20-o3@example.com")
    ws = create_ws(client, h, name="Grant proposal", type="others",
                   description="Proposal hibah riset 3 bagian")
    assert ws["type"] == "others"
    assert ws["description"] == "Proposal hibah riset 3 bagian"


# ---- create: level + field_of_study ----


def test_create_full_metadata(client):
    h = signup(client, "w20-meta@example.com")
    ws = create_ws(client, h, name="Economics", type="research_paper",
                   description="Thesis ekonomi", output_language="ms",
                   citation_style="ieee", level="phd",
                   field_of_study="Economics")
    assert set(ws) == WS_KEYS
    assert ws["level"] == "phd"
    assert ws["field_of_study"] == "Economics"
    assert ws["last_opened_at"] is None  # belum dibuka


def test_create_level_trim_blank_to_none(client):
    h = signup(client, "w20-trim@example.com")
    ws = create_ws(client, h, name="T", level="   ", field_of_study="  ")
    assert ws["level"] == "" and ws["field_of_study"] == ""


# ---- GET detail + POST open: last_opened_at ----


def test_detail_touches_last_opened_at(client):
    import time

    h = signup(client, "w20-det@example.com")
    ws = create_ws(client, h, name="Economics")
    assert ws["last_opened_at"] is None
    r = client.get(f"/api/workspaces/{ws['id']}", headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["name"] == "Economics"
    assert body["last_opened_at"] is not None
    time.sleep(0.02)
    r2 = client.post(f"/api/workspaces/{ws['id']}/open", headers=h)
    assert r2.status_code == 200, r2.text
    assert r2.json()["last_opened_at"] > body["last_opened_at"]


def test_detail_other_user_404(client):
    h1 = signup(client, "w20-a@example.com")
    h2 = signup(client, "w20-b@example.com")
    ws = create_ws(client, h1, name="Milik A")
    assert client.get(f"/api/workspaces/{ws['id']}", headers=h2).status_code == 404
    assert client.post(f"/api/workspaces/{ws['id']}/open", headers=h2).status_code == 404
    assert client.get(f"/api/workspaces/{ws['id']}/templates", headers=h2).status_code == 404


def test_detail_unknown_404(client):
    h = signup(client, "w20-unk@example.com")
    assert client.get("/api/workspaces/doesnotexist", headers=h).status_code == 404


# ---- templates per tipe ----


def test_templates_research_paper(client):
    h = signup(client, "w20-t1@example.com")
    ws = create_ws(client, h, name="RP", type="research_paper")
    r = client.get(f"/api/workspaces/{ws['id']}/templates", headers=h)
    assert r.status_code == 200, r.text
    names = [t["name"] for t in r.json()["templates"]]
    assert names == ["Introduction", "Literature Review", "Methodology",
                     "Results", "Discussion", "Conclusion"]


def test_templates_assignment_single(client):
    h = signup(client, "w20-t2@example.com")
    ws = create_ws(client, h, name="AS", type="assignment")
    names = [t["name"] for t in
             client.get(f"/api/workspaces/{ws['id']}/templates", headers=h).json()["templates"]]
    assert names == ["Answer"]


def test_templates_journal_dated_entries(client):
    h = signup(client, "w20-t3@example.com")
    ws = create_ws(client, h, name="JN", type="journal")
    names = [t["name"] for t in
             client.get(f"/api/workspaces/{ws['id']}/templates", headers=h).json()["templates"]]
    assert names == ["Entry 1", "Entry 2", "Entry 3"]


def test_templates_essay(client):
    h = signup(client, "w20-t4@example.com")
    ws = create_ws(client, h, name="ES", type="essay")
    names = [t["name"] for t in
             client.get(f"/api/workspaces/{ws['id']}/templates", headers=h).json()["templates"]]
    assert "Thesis" not in names
    assert names[0] == "Introduction" and names[-1] == "Conclusion"


def test_templates_types_differ(client):
    h = signup(client, "w20-t5@example.com")
    by_type = {}
    for t in ("research_paper", "assignment", "journal", "essay"):
        ws = create_ws(client, h, name=f"W-{t}", type=t)
        by_type[t] = tuple(x["name"] for x in
                           client.get(f"/api/workspaces/{ws['id']}/templates", headers=h)
                           .json()["templates"])
    assert len(set(by_type.values())) == 4  # semua beda


def test_templates_others_fallback_generic(client):
    """Tanpa ILMU_API_KEY: fallback generik (bukan kosong)."""
    h = signup(client, "w20-t6@example.com")
    ws = create_ws(client, h, name="OT", type="others", description="Laporan lab kimia")
    r = client.get(f"/api/workspaces/{ws['id']}/templates", headers=h)
    assert r.status_code == 200, r.text
    names = [t["name"] for t in r.json()["templates"]]
    assert len(names) >= 2 and names  # fallback generik, bukan []


def test_templates_others_ilmu_proposal(monkeypatch, tmp_path):
    """ILMU key ada: struktur usulan dari description dipakai (mock ilmu_chat)."""
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test2.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "ws2"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("ILMU_API_KEY", "test-key")

    import app.db as db_mod
    importlib.reload(db_mod)
    for m in ("deps", "workspace", "research", "research_assistant", "advisor",
              "projects", "paper_ai", "synthesis", "pdfstudio", "library",
              "me", "chatpdf", "media", "matrix", "main"):
        importlib.reload(importlib.import_module(f"app.{m}"))

    async def fake_ilmu_chat(messages, max_tokens=600):
        return '["Reagents","Procedure","Observations","Conclusion"]'

    # patch SETELAH reload research (reload menghapus patch), SEBELUM reload
    # projects supaya _others_templates memakai mock (import lokal per panggil).
    import app.research as research_mod
    monkeypatch.setattr(research_mod, "ilmu_chat", fake_ilmu_chat)
    importlib.reload(importlib.import_module("app.projects"))
    import app.main as main_mod
    importlib.reload(main_mod)
    with TestClient(main_mod.app) as c:
        h = signup(c, "w20-t7@example.com")
        r = c.post("/api/workspaces", headers=h,
                   json={"name": "OT2", "type": "others", "description": "Laporan lab kimia"})
        assert r.status_code == 201, r.text
        wid = r.json()["id"]
        rr = c.get(f"/api/workspaces/{wid}/templates", headers=h)
        assert rr.status_code == 200, rr.text
        names = [t["name"] for t in rr.json()["templates"]]
        assert names == ["Reagents", "Procedure", "Observations", "Conclusion"]


def test_templates_legacy_free_text_type_falls_back(client):
    """type string bebas (legacy "Thesis") -> template research_paper."""
    h = signup(client, "w20-t8@example.com")
    ws = create_ws(client, h, name="LG")
    # PATCH type jadi teks bebas (kontrak PATCH lama: string bebas)
    r = client.patch(f"/api/workspaces/{ws['id']}", json={"type": "Thesis"}, headers=h)
    assert r.status_code == 200, r.text
    rr = client.get(f"/api/workspaces/{ws['id']}/templates", headers=h)
    names = [t["name"] for t in rr.json()["templates"]]
    assert names == ["Introduction", "Literature Review", "Methodology",
                     "Results", "Discussion", "Conclusion"]


# ---- legacy "My Workspace" hide ----


def test_legacy_my_workspace_hidden_when_empty(client):
    from sqlalchemy import inspect as sa_inspect

    h = signup(client, "w20-lg1@example.com")
    # buat row legacy persis seperti auto-create lama (tanpa type)
    import app.db as db_mod
    from app.db import SessionLocal, Workspace
    with SessionLocal() as db:
        db.add(Workspace(user_id=ws_user_id(client, h), name="My Workspace"))
        db.commit()
    r = client.get("/api/workspaces", headers=h)
    assert r.status_code == 200
    assert r.json()["workspaces"] == []  # kosong -> disembunyikan, row tetap ada
    with SessionLocal() as db:
        row = db.query(Workspace).filter_by(name="My Workspace").one_or_none()
        assert row is not None  # data legacy TIDAK dihapus


def ws_user_id(client, h) -> str:
    """Decode user id dari token (sesi disimpan sha256; pakai /api/dashboard)."""
    d = client.get("/api/dashboard", headers=h).json()
    return d["user"]["user_id"]


def test_legacy_my_workspace_visible_when_has_project(client):
    h = signup(client, "w20-lg2@example.com")
    uid = ws_user_id(client, h)
    from app.db import SessionLocal, Workspace
    with SessionLocal() as db:
        ws = Workspace(user_id=uid, name="My Workspace")
        db.add(ws)
        db.commit()
        db.refresh(ws)
        wid = ws.id
    r = client.post(f"/api/workspaces/{wid}/projects", json={"name": "BAB 1"}, headers=h)
    assert r.status_code == 201, r.text
    lst = client.get("/api/workspaces", headers=h).json()["workspaces"]
    names = [w["name"] for w in lst]
    assert "My Workspace" in names  # berisi project -> tetap tampil


# ---- dashboard: recent = 5 terakhir DIBUKA ----


def test_dashboard_recent_order_by_open(client):
    import time

    h = signup(client, "w20-rec@example.com")
    w1 = create_ws(client, h, name="Economics")
    w2 = create_ws(client, h, name="Sociology")
    pids = []
    for w, nm in ((w1, "P-old"), (w1, "P-mid"), (w2, "P-new")):
        r = client.post(f"/api/workspaces/{w['id']}/projects", json={"name": nm}, headers=h)
        assert r.status_code == 201, r.text
        pids.append(r.json()["id"])

    d0 = client.get("/api/dashboard", headers=h).json()
    # belum ada yang dibuka -> fallback updated_at: semua tampil
    assert [p["id"] for p in d0["recent_projects"]].count(pids[0]) == 1

    # buka P-mid lalu P-new: urutan teratas P-new, P-mid
    client.get(f"/api/workspaces/{w1['id']}/projects/{pids[1]}", headers=h)
    time.sleep(0.02)
    client.get(f"/api/workspaces/{w2['id']}/projects/{pids[2]}", headers=h)

    d1 = client.get("/api/dashboard", headers=h).json()
    rp = [p["id"] for p in d1["recent_projects"]]
    assert rp.index(pids[2]) < rp.index(pids[1]) < rp.index(pids[0])

    # buka workspace detail juga naikkan ws.last_opened_at
    time.sleep(0.02)
    client.get(f"/api/workspaces/{w1['id']}", headers=h)
    d2 = client.get("/api/dashboard", headers=h).json()
    w_out = [w for w in d2["workspaces"] if w["id"] == w1["id"]][0]
    assert w_out["last_opened_at"] is not None


def test_dashboard_recent_limit_5(client):
    h = signup(client, "w20-lim@example.com")
    ws = create_ws(client, h, name="W")
    pids = []
    for i in range(7):
        r = client.post(f"/api/workspaces/{ws['id']}/projects", json={"name": f"P{i}"}, headers=h)
        pids.append(r.json()["id"])
    for pid in pids:
        client.get(f"/api/workspaces/{ws['id']}/projects/{pid}", headers=h)
    d = client.get("/api/dashboard", headers=h).json()
    assert len(d["recent_projects"]) == 5
    assert [p["id"] for p in d["recent_projects"]] == list(reversed(pids))[:5]


# ---- IDOR project detail + open ----


def test_project_open_of_other_user_404(client):
    h1 = signup(client, "w20-pa@example.com")
    h2 = signup(client, "w20-pb@example.com")
    ws = create_ws(client, h1, name="A")
    r = client.post(f"/api/workspaces/{ws['id']}/projects", json={"name": "secret"}, headers=h1)
    pid = r.json()["id"]
    # h2 tidak tahu wid punya h1 — akses langsung 404
    assert client.get(f"/api/workspaces/{ws['id']}/projects/{pid}", headers=h2).status_code == 404
    assert client.get(f"/api/workspaces/{ws['id']}/projects", headers=h2).status_code == 404
