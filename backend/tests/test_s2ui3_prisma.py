# RUN_ID=s2ui3-20261207-owl
"""S2UI3 item 2 BE regression: DEFINISI RESMI 4 stage PRISMA + test INCLUDED
dari ProjectSource (tabel project_sources).

Kunci: INCLUDED WAJIB hanya membaca paper TERSIMPAN di tabel project_sources.
Bukti root-cause gelombang s2ui: ~/qa-workspace/situdex/evidence/
s2ui-20261207/be-prisma-rootcause.md (endpoint on-read, tanpa cache).
Tanpa perubahan kode produksi (endpoint sudah benar per s2ui).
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


def _seed_source(pid, title, year, credibility, origin="manual"):
    """Seed ProjectSource langsung via DB scope test (modul ter-reload)."""
    from app.db import ProjectSource, SessionLocal
    db = SessionLocal()
    try:
        s = ProjectSource(project_id=pid, origin=origin, title=title,
                          authors=["A"], year=year, credibility=credibility,
                          # s2ui7: venue terindeks supaya aturan cred yang diuji
                          is_doaj=True, venue_h_index=1)
        db.add(s)
        db.commit()
        return s.id
    finally:
        db.close()


def _prisma(client, h, wid, pid) -> dict:
    r = client.get(f"/api/workspaces/{wid}/projects/{pid}/sources/prisma", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def _stages(body) -> dict:
    return {s["stage"]: s["count"] for s in body["stages"]}


# ================= regression S2UI3 item 2 =================

def test_included_increments_exactly_one_on_high_cred_source(client):
    """DEFINISI RESMI Included = ProjectSource credibility >= 75 (projects.py:1778).
    Insert 1 ProjectSource cred 90 -> included bertambah TEPAT 1
    (angka sebelum -> sesudah insert), screening juga bertambah 1."""
    h = signup(client, "s2ui3-included@example.com")
    wid, pid = _mk_project(client, h)
    before = _stages(_prisma(client, h, wid, pid))
    assert before == {"identified": 0, "screened": 0, "included": 0, "excluded": 0}
    _seed_source(pid, "Paper riset cred tinggi", 2023, 90, origin="openalex")
    after = _stages(_prisma(client, h, wid, pid))
    assert after == {"identified": 1, "screened": 1, "included": 1, "excluded": 0}
    assert after["included"] - before["included"] == 1
    assert _prisma(client, h, wid, pid)["per_source"] == {"openalex": 1}


def test_medium_cred_source_screened_not_included(client):
    """DEFINISI RESMI Screening >= 50 < Included < 75: cred 60 -> screened,
    EXCLUDED dari included dengan alasan credibility (exclude_reasons)."""
    h = signup(client, "s2ui3-medium@example.com")
    wid, pid = _mk_project(client, h)
    _seed_source(pid, "Paper medium", 2022, 60, origin="semantic_scholar")
    body = _prisma(client, h, wid, pid)
    assert _stages(body) == {"identified": 1, "screened": 1, "included": 0, "excluded": 1}
    reasons = [s for s in body["stages"] if s["stage"] == "excluded"][0]["exclude_reasons"]
    assert any("credibility 60 < 75" in x for x in reasons)


def test_manual_paper_cred67_excluded(client):
    """Paper manual-save cred 67 (_paper_credibility projects.py:790-801)
    -> screened (>=50) tapi EXCLUDED dari included (<75). Konsisten
    test_s2ui_backend.py s2ui + keputusan lead: semantik tidak diubah."""
    h = signup(client, "s2ui3-cred67@example.com")
    wid, pid = _mk_project(client, h)
    _seed_source(pid, "Paper manual chat", 2024, 67, origin="manual")
    body = _prisma(client, h, wid, pid)
    assert _stages(body) == {"identified": 1, "screened": 1, "included": 0, "excluded": 1}
    reasons = [s for s in body["stages"] if s["stage"] == "excluded"][0]["exclude_reasons"]
    assert any("credibility 67 < 75" in x for x in reasons)
    assert body["per_source"] == {"manual": 1}
