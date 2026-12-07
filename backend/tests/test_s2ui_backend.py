# RUN_ID=s2ui-20261207-owl
"""S2-UI BE regression: PRISMA endpoint menghitung ProjectSource dengan benar.

Lock temuan round-1: endpoint /api/workspaces/{wid}/projects/{pid}/sources/prisma
(backend/app/projects.py:1759-1804) SUDAH memperhitungkan ProjectSource penuh
(scope projects.py:1002-1007; screening cred>=50, included cred>=75,
projects.py:1773-1779). UI mismatch = stale-state FE (ChatPane.savePaper
tsx:242-267 tidak me-reload hook research), bukan bug BE. File ini hanya
test — tanpa perubahan kode produksi.
"""
from __future__ import annotations

import importlib

import pytest
from fastapi.testclient import TestClient

MOCK_PASSWORD = "password123"
RELOAD_MODULES = ("deps", "workspace", "research", "research_assistant",
                  "advisor", "projects", "paper_ai", "synthesis", "pdfstudio",
                  "library", "me", "chatpdf", "media", "matrix", "main")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "extractive")
    monkeypatch.delenv("ILMU_API_KEY", raising=False)
    import app.db as db_mod
    importlib.reload(db_mod)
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


def _seed_source(pid, title, year, credibility):
    """Seed ProjectSource langsung via DB scope test (modul ter-reload)."""
    from app.db import ProjectSource, SessionLocal
    db = SessionLocal()
    try:
        s = ProjectSource(project_id=pid, origin="manual", title=title,
                          authors=["A"], year=year, credibility=credibility,
                          # s2ui7: venue terindeks supaya aturan cred yang diuji
                          is_doaj=True, venue_h_index=1)
        db.add(s)
        db.commit()
        return s.id
    finally:
        db.close()


def _stages(client, h, wid, pid) -> dict:
    r = client.get(f"/api/workspaces/{wid}/projects/{pid}/sources/prisma", headers=h)
    assert r.status_code == 200, r.text
    return {s["stage"]: s["count"] for s in r.json()["stages"]}


# ================= regression S2-UI =================

def test_prisma_counts_project_sources(client):
    """3 ProjectSource (cred 90/60/40) -> identified 3, screened 2, included 1;
    excluded 2 dengan alasan credibility."""
    h = signup(client, "s2ui-count@example.com")
    wid, pid = _mk_project(client, h)
    _seed_source(pid, "Paper tinggi", 2023, 90)
    _seed_source(pid, "Paper medium", 2022, 60)
    _seed_source(pid, "Paper lemah", 2021, 40)
    r = client.get(f"/api/workspaces/{wid}/projects/{pid}/sources/prisma", headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    stages = {s["stage"]: s["count"] for s in body["stages"]}
    assert stages == {"identified": 3, "screened": 2, "included": 1, "excluded": 2}
    assert body["counts"]["total"] == 3
    reasons = [s for s in body["stages"] if s["stage"] == "excluded"][0]["exclude_reasons"]
    assert len(reasons) == 2
    assert any("credibility 60 < 75" in x for x in reasons)
    assert any("credibility 40 < 75" in x for x in reasons)


def test_prisma_manual_paper_cred67_excluded(client):
    """Paper manual-save cred 67 (Medium, dari _paper_credibility projects.py:790-801)
    -> screened (>=50) tapi excluded dari included (<75). Semantik benar per lead."""
    h = signup(client, "s2ui-cred67@example.com")
    wid, pid = _mk_project(client, h)
    _seed_source(pid, "Paper manual chat", 2024, 67)
    r = client.get(f"/api/workspaces/{wid}/projects/{pid}/sources/prisma", headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    stages = {s["stage"]: s["count"] for s in body["stages"]}
    assert stages == {"identified": 1, "screened": 1, "included": 0, "excluded": 1}
    reasons = [s for s in body["stages"] if s["stage"] == "excluded"][0]["exclude_reasons"]
    assert any("credibility 67 < 75" in x for x in reasons)
    assert body["citation_stats"] == {}


def test_prisma_project_scope_isolation(client):
    """ProjectSource project lain tidak terhitung di scope project ini (contract
    _scope_sources projects.py:1002-1007)."""
    h = signup(client, "s2ui-scope@example.com")
    wid, pid = _mk_project(client, h)
    r = client.post(f"/api/workspaces/{wid}/projects", headers=h, json={"name": "P2"})
    pid2 = r.json()["id"]
    _seed_source(pid, "Milik P1", 2023, 90)
    _seed_source(pid2, "Milik P2", 2023, 90)
    assert _stages(client, h, wid, pid) == {
        "identified": 1, "screened": 1, "included": 1, "excluded": 0}
    assert _stages(client, h, wid, pid2) == {
        "identified": 1, "screened": 1, "included": 1, "excluded": 0}
