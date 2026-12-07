# RUN_ID=s2ui7-20261207-owl
"""S2UI7 BE: indikator indexing venue (DOAJ / venue_h_index).

Yang diuji (level fungsi + endpoint tipis):
1. Paper venue-terindeks + credibility tinggi tetap INCLUDED.
2. Paper venue-TAK-terindeks (bukan DOAJ, h-index None ATAU 0) EXCLUDED
   dengan reason exact "venue not indexed in major index (DOAJ/OA h-index)"
   WALAU credibility >= 75.
3. _source_out mengembalikan is_doaj + venue_h_index (kontrak API terkunci).
4. Legacy row tanpa data venue (NULL) = tidak terindeks (konservatif).
"""
from __future__ import annotations

import importlib

import pytest
from fastapi.testclient import TestClient

MOCK_PASSWORD = "password123"
RELOAD_MODULES = ("deps", "workspace", "research", "research_assistant",
                  "advisor", "projects", "paper_ai", "synthesis", "pdfstudio",
                  "library", "me", "chatpdf", "media", "matrix", "main")

VENUE_REASON = "venue not indexed in major index (DOAJ/OA h-index)"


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


def _seed_source(pid, title, credibility, is_doaj=None, venue_h_index=None):
    """Seed ProjectSource langsung via DB scope test (modul ter-reload)."""
    from app.db import ProjectSource, SessionLocal
    db = SessionLocal()
    try:
        s = ProjectSource(project_id=pid, origin="manual", title=title,
                          authors=["A"], year=2024, credibility=credibility,
                          is_doaj=is_doaj, venue_h_index=venue_h_index)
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


# ================= 1. venue terindeks + cred tinggi -> included =================

def test_indexed_venue_high_cred_included(client):
    h = signup(client, "v1@s2ui7.test")
    wid, pid = _mk_project(client, h)
    _seed_source(pid, "Indexed paper", 85, is_doaj=True, venue_h_index=None)
    body = _prisma(client, h, wid, pid)
    st = _stages(body)
    assert st["included"] == 1, body
    assert st["excluded"] == 0, body
    assert all(VENUE_REASON not in r
               for r in body["stages"][3]["exclude_reasons"])


def test_h_index_only_counts_as_indexed(client):
    h = signup(client, "v2@s2ui7.test")
    wid, pid = _mk_project(client, h)
    _seed_source(pid, "H-index paper", 80, is_doaj=False, venue_h_index=12)
    body = _prisma(client, h, wid, pid)
    st = _stages(body)
    assert st["included"] == 1, body
    assert st["excluded"] == 0, body


# ================= 2. venue tak terindeks -> excluded walau cred >= 75 =================

@pytest.mark.parametrize("h_index", [None, 0])
def test_unindexed_venue_excluded_even_high_cred(client, h_index):
    h = signup(client, "v3@s2ui7.test")
    wid, pid = _mk_project(client, h)
    _seed_source(pid, "Unindexed paper", 85,
                 is_doaj=False, venue_h_index=h_index)
    body = _prisma(client, h, wid, pid)
    st = _stages(body)
    assert st["included"] == 0, body
    assert st["excluded"] == 1, body
    reasons = body["stages"][3]["exclude_reasons"]
    assert reasons == [VENUE_REASON], body


def test_unindexed_venue_still_screened_at_cred50(client):
    """screened tetap cred >= 50 (venue hanya memengaruhi included)."""
    h = signup(client, "v4@s2ui7.test")
    wid, pid = _mk_project(client, h)
    _seed_source(pid, "Unindexed mid", 60, is_doaj=False, venue_h_index=0)
    body = _prisma(client, h, wid, pid)
    st = _stages(body)
    assert st["screened"] == 1, body
    assert st["included"] == 0, body
    assert st["excluded"] == 1, body


# ================= 3. legacy NULL = tidak terindeks =================

def test_legacy_null_venue_treated_unindexed(client):
    """Baris lama tanpa data (NULL, pra-s2ui7) -> konservatif tidak terindeks."""
    h = signup(client, "v5@s2ui7.test")
    wid, pid = _mk_project(client, h)
    _seed_source(pid, "Legacy paper", 85)  # is_doaj/venue_h_index None
    body = _prisma(client, h, wid, pid)
    st = _stages(body)
    assert st["included"] == 0, body
    assert st["excluded"] == 1, body
    assert body["stages"][3]["exclude_reasons"] == [VENUE_REASON], body


# ================= 4. _source_out kontrak API =================

def test_source_out_has_venue_fields(client):
    h = signup(client, "v6@s2ui7.test")
    wid, pid = _mk_project(client, h)
    sid = _seed_source(pid, "Contract paper", 85,
                       is_doaj=True, venue_h_index=47)
    r = client.get(f"/api/workspaces/{wid}/projects/{pid}/sources", headers=h)
    assert r.status_code == 200, r.text
    srcs = r.json()["sources"]
    hit = [s for s in srcs if s["id"] == sid]
    assert hit, srcs
    s = hit[0]
    assert s["is_doaj"] is True, s
    assert s["venue_h_index"] == 47, s


def test_source_out_venue_fields_types(client):
    """is_doaj bool (False utk NULL legacy), venue_h_index int|None."""
    h = signup(client, "v7@s2ui7.test")
    wid, pid = _mk_project(client, h)
    sid = _seed_source(pid, "Legacy out", 50)  # NULL/None legacy
    r = client.get(f"/api/workspaces/{wid}/projects/{pid}/sources", headers=h)
    assert r.status_code == 200, r.text
    s = [x for x in r.json()["sources"] if x["id"] == sid][0]
    assert isinstance(s["is_doaj"], bool) and s["is_doaj"] is False, s
    assert s["venue_h_index"] is None, s


# ================= 5. _prisma_summary (site kedua) sama rule =================

def test_prisma_summary_venue_rule(client, monkeypatch):
    """research/run memakai _prisma_summary — venue rule harus konsisten.
    Simulasi langsung fungsi (tanpa network search)."""
    import app.projects as proj
    from app.db import ProjectSource

    def mk(title, cred, is_doaj, h_index):
        return ProjectSource(project_id="p", origin="manual", title=title,
                             authors=["A"], year=2024, credibility=cred,
                             is_doaj=is_doaj, venue_h_index=h_index)

    srcs = [mk("A indexed", 85, True, None),
            mk("B unindexed high cred", 85, False, None),
            mk("C unindexed h0", 90, False, 0)]
    out = proj._prisma_summary(srcs)
    st = {s["stage"]: s["count"] for s in out["stages"]}
    assert st["included"] == 1, out
    assert st["excluded"] == 2, out
    reasons = out["stages"][3]["exclude_reasons"]
    assert reasons == [VENUE_REASON, VENUE_REASON], out


# ================= 6. save paper manual -> unindexed konservatif =================

def test_manual_save_paper_defaults_unindexed(client):
    """Jalur add-paper (manual save) tidak punya data venue -> is_doaj False."""
    h = signup(client, "v8@s2ui7.test")
    wid, pid = _mk_project(client, h)
    r = client.post(f"/api/projects/{pid}/documents/from-paper",
                    headers=h,
                    json={"title": "Manual paper",
                          "abstract": "Some abstract text for the paper.",
                          "authors": "Ali, Abu", "year": 2024})
    # 201 jalur baru, 409 bila dedup; terima keduanya, sumber tetap tersimpan
    assert r.status_code in (201, 409), r.text
    r = client.get(f"/api/workspaces/{wid}/projects/{pid}/sources", headers=h)
    assert r.status_code == 200, r.text
    srcs = r.json()["sources"]
    assert srcs, "manual save paper harus menulis ProjectSource (S1 B3)"
    m = [s for s in srcs if s["title"] == "Manual paper"][0]
    assert m["is_doaj"] is False, m
    assert m["venue_h_index"] is None, m
