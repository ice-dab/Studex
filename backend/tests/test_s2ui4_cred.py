# RUN_ID=s2ui4-20261207-owl
# RUN_ID=s2ui4-be
"""S2UI4 BE regression: paper manual via POST /api/projects/{pid}/documents/
from-paper harus bisa masuk PRISMA Included.

Bug root-cause (s2ui4-prod-baseline.txt item a3): _paper_credibility
(backend/app/projects.py) membangun Paper dengan authors=[] hardcoded,
mengabaikan req.authors -> score_paper -10 metadata authors kosong ->
skor 67 < 75 untuk paper lengkap sekalipun (credibility 87 di-request
tetap tersimpan 67).

Fix minimal (pola sama jalur lain projects.py:_paper_dict_credibility):
- authors diambil dari req.authors (split koma, strip).
- bila request punya field credibility_score (defensif; skema saat ini
  BELUM punya -> tidak mengubah API shape), pakai nilai 0<=x<=100.
- citation_count tetap 0 (tidak ada di request). Gagal skor -> 40.
"""
from __future__ import annotations

import importlib

import pytest
from fastapi.testclient import TestClient

MOCK_PASSWORD = "password123"
RELOAD_MODULES = ("deps", "workspace", "research", "research_assistant",
                  "advisor", "projects", "paper_ai", "synthesis", "pdfstudio",
                  "library", "me", "chatpdf", "media", "matrix",
                  "autopilot_sources", "main")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("STUDX_AUTOPILOT_DISABLED", "1")
    monkeypatch.setenv("STUDX_STT_DISABLED", "1")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "extractive")
    monkeypatch.delenv("ILMU_API_KEY", raising=False)
    import app.db as db_mod
    importlib.reload(db_mod)
    db_mod.init_db()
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


_PAPER_FULL = {
    "title": "Pengaruh Media Sosial Terhadap Prestasi Belajar",
    "text": "Abstrak tentang media sosial dan prestasi belajar mahasiswa.",
    "authors": "Ali, Budi", "year": 2023, "venue": "Jurnal Pendidikan",
    "url": "https://doi.org/10.1234/s2ui4.test",
    # s2ui7: venue terindeks — aturan credibility yang diuji, bukan venue
    "is_doaj": True, "venue_h_index": 25,
}


def _stages(body) -> dict:
    return {s["stage"]: s["count"] for s in body["stages"]}


def _prisma(client, h, wid, pid) -> dict:
    r = client.get(f"/api/workspaces/{wid}/projects/{pid}/sources/prisma", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def _saved_credibility(pid) -> int:
    import app.db as db_mod
    db = db_mod.SessionLocal()
    try:
        ps = db.query(db_mod.ProjectSource).filter(
            db_mod.ProjectSource.project_id == pid).one()
        return ps.credibility
    finally:
        db.close()


# ---- (1) paper manual lengkap (authors>=1) -> credibility >= 75 -> Included +1 ----

def test_full_manual_paper_credibility_75_and_included(client):
    h = signup(client, "s2ui4-full@example.com")
    wid, pid = _mk_project(client, h)
    before = _stages(_prisma(client, h, wid, pid))
    assert before == {"identified": 0, "screened": 0, "included": 0, "excluded": 0}
    r = client.post(f"/api/projects/{pid}/documents/from-paper",
                    json=_PAPER_FULL, headers=h)
    assert r.status_code == 201, r.text
    cred = _saved_credibility(pid)
    assert cred >= 75, f"credibility {cred} < 75 — authors tidak dipakai _paper_credibility"
    after = _stages(_prisma(client, h, wid, pid))
    assert after == {"identified": 1, "screened": 1, "included": 1, "excluded": 0}
    assert after["included"] - before["included"] == 1


# ---- (2) paper tanpa authors -> tetap jalan, skor < 75, tidak crash ----

def test_paper_without_authors_still_saved_below_75(client):
    h = signup(client, "s2ui4-noauthor@example.com")
    wid, pid = _mk_project(client, h)
    paper = dict(_PAPER_FULL, title=_PAPER_FULL["title"] + " (no author)",
                 authors=None, url=None)
    r = client.post(f"/api/projects/{pid}/documents/from-paper",
                    json=paper, headers=h)
    assert r.status_code == 201, r.text
    cred = _saved_credibility(pid)
    assert 0 <= cred < 75, cred
    body = _prisma(client, h, wid, pid)
    assert _stages(body) == {"identified": 1, "screened": 1, "included": 0, "excluded": 1}


# ---- (3) bila field credibility_score ada di request: nilai itu dipakai ----

def test_paper_credibility_helper_uses_request_score_when_present():
    """Skema PaperDocumentRequest saat ini TIDAK punya credibility_score
    (jangan ubah API shape) — uji defensif via subclass test-only:
    bila field itu ditambahkan nanti, nilainya dipakai apa adanya."""
    import app.projects as proj_mod
    from pydantic import BaseModel

    class _ReqWithScore(proj_mod.PaperDocumentRequest):
        credibility_score: float | None = None

    req = _ReqWithScore(**_PAPER_FULL, credibility_score=87)
    assert proj_mod._paper_credibility(req) == 87

    # out-of-range -> diabaikan, jatuh ke score_paper (authors terisi)
    req_bad = _ReqWithScore(**_PAPER_FULL, credibility_score=187)
    got = proj_mod._paper_credibility(req_bad)
    assert 0 <= got <= 100 and got != 187

    # field tidak ada -> jalur score_paper biasa
    assert isinstance(BaseModel, type)  # sanity import pydantic
    req_plain = proj_mod.PaperDocumentRequest(**_PAPER_FULL)
    got_plain = proj_mod._paper_credibility(req_plain)
    assert 0 <= got_plain <= 100 and got_plain >= 75
