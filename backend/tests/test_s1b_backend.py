# RUN_ID=s1b-20261207-owl
"""S1b BE: #6 nickname, #5 requirement map, #1 citation_stats, #2 research/run.

TDD: file ini ditulis SEBELUM implementasi; run pertama harus RED.
Pola client/auth ikut test_s1_router.py (fixture reload + signup).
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


def _import_projects():
    return importlib.import_module("app.projects")


def _seed_source(client, wid, pid, title, year, credibility, doi=None):
    """Seed ProjectSource langsung via DB scope test (sama modul ter-reload).
    s2ui7 venue terindeks (pola test_s2ui3_prisma.py): aturan venue s2ui7
    mengecualikan source tanpa data venue — seed lama (tanpa is_doaj/h_index)
    gagal masuk included sejak s2ui7."""
    from app.db import ProjectSource, SessionLocal
    db = SessionLocal()
    try:
        s = ProjectSource(project_id=pid, origin="manual", title=title,
                          authors=["A"], year=year, doi=doi,
                          credibility=credibility,
                          is_doaj=True, venue_h_index=1)
        db.add(s)
        db.commit()
        db.refresh(s)
        return s.id
    finally:
        db.close()


# ================= #6 nickname: /api/profile =================

def test_profile_nickname_defaults_new_user(client):
    """User baru: nickname None, use_nickname True (None di DB = True)."""
    h = signup(client, "s1b-nick-default@example.com")
    # buat ProfileRow dulu via POST profile biasa (GET sebelum POST = 404 existing)
    r = client.post("/api/profile", headers=h, json={"field": "CS"})
    assert r.status_code == 200, r.text
    body = client.get("/api/profile", headers=h).json()
    assert body["nickname"] is None
    assert body["use_nickname"] is True


def test_profile_nickname_trim_and_omitted_not_overwritten(client):
    """POST nickname='  Alip  ' tersimpan trimmed; POST berikutnya tanpa
    field nickname TIDAK menimpa nilai lama (klien lama)."""
    h = signup(client, "s1b-nick-trim@example.com")
    r = client.post("/api/profile", headers=h,
                    json={"field": "CS", "nickname": "  Alip  "})
    assert r.status_code == 200, r.text
    assert r.json()["nickname"] == "Alip"
    body = client.get("/api/profile", headers=h).json()
    assert body["nickname"] == "Alip"
    # POST berikutnya tanpa field nickname (klien lama)
    r = client.post("/api/profile", headers=h, json={"field": "Math"})
    assert r.status_code == 200, r.text
    body = client.get("/api/profile", headers=h).json()
    assert body["nickname"] == "Alip"


def test_profile_nickname_empty_clears(client):
    """POST nickname='' -> None (hapus)."""
    h = signup(client, "s1b-nick-empty@example.com")
    r = client.post("/api/profile", headers=h, json={"nickname": "Alip"})
    assert r.status_code == 200, r.text
    r = client.post("/api/profile", headers=h, json={"nickname": ""})
    assert r.status_code == 200, r.text
    assert r.json()["nickname"] is None
    body = client.get("/api/profile", headers=h).json()
    assert body["nickname"] is None


# ================= #6 nickname: /api/me/profile =================

def test_me_profile_patch_nickname_and_use(client):
    """PATCH /api/me/profile nickname+use_nickname:false terbaca ulang;
    use_nickname:null eksplisit -> False (pola personalize_ai)."""
    h = signup(client, "s1b-me-nick@example.com")
    r = client.patch("/api/me/profile", headers=h,
                     json={"nickname": "Rara", "use_nickname": False})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["nickname"] == "Rara"
    assert body["use_nickname"] is False
    r = client.patch("/api/me/profile", headers=h,
                     json={"use_nickname": True})
    assert r.status_code == 200, r.text
    assert r.json()["use_nickname"] is True
    r = client.patch("/api/me/profile", headers=h,
                     json={"use_nickname": None})
    assert r.status_code == 200, r.text
    assert r.json()["use_nickname"] is False


# ================= #6 nickname: build_personal_context =================

def test_build_personal_context_nickname_independent(client):
    """personalize_ai mati + nickname & use=True -> sapaan memuat nickname;
    use=False -> TIDAK memuat; keduanya mati -> ''."""
    from app.db import User
    from app.me import build_personal_context

    u = User(email="s1b-ctx@example.com", password_hash="x")
    u.personalize_ai = False
    u.nickname = "Alip"
    u.use_nickname = True
    ctx = build_personal_context(u)
    assert "Alip" in ctx  # meski personalize_ai mati

    u.use_nickname = False
    ctx = build_personal_context(u)
    assert "Alip" not in ctx

    u2 = User(email="s1b-ctx2@example.com", password_hash="x")
    u2.personalize_ai = False
    u2.nickname = None
    u2.use_nickname = True
    assert build_personal_context(u2) == ""


# ================= #5 requirement map =================

def test_missing_requirements_map(client):
    p = _import_projects()
    keys = lambda xs: [x["key"] for x in xs]
    assert keys(p._missing_requirements("advisor", has_docs=False)) == ["document"]
    assert p._missing_requirements("advisor", has_docs=True) == []
    assert keys(p._missing_requirements("literature", has_docs=False, question="")) == ["topic"]
    assert keys(p._missing_requirements("clarify", has_docs=False, question="x")) == ["document", "topic"]
    assert p._missing_requirements("chat", has_docs=False, question="halo") == []


def test_advisor_no_docs_clarify_requirements(client):
    """Ask advisor tanpa dokumen -> clarify + requirements document +
    jawaban menyebut 'file proposal'."""
    h = signup(client, "s1b-adv-nodoc@example.com")
    wid, pid = _mk_project(client, h)
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask",
                    headers=h, json={"question": "evaluasi proposal saya"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["intent"] == "clarify", body
    assert "document" in body["missing"]
    assert any(req["key"] == "document" for req in body["requirements"])
    assert "file proposal" in body["answer"]


# ================= #1 citation_stats =================

def test_prisma_citation_stats(client):
    """2 included (cred>=75, 2021 & 2023) + 1 excluded -> {2021:1, 2023:1}."""
    h = signup(client, "s1b-prisma@example.com")
    wid, pid = _mk_project(client, h)
    _seed_source(client, wid, pid, "Paper 2021", 2021, 80)
    _seed_source(client, wid, pid, "Paper 2023", 2023, 90)
    _seed_source(client, wid, pid, "Paper lemah", 2022, 30)
    r = client.get(f"/api/workspaces/{wid}/projects/{pid}/sources/prisma", headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["citation_stats"] == {"2021": 1, "2022": 0, "2023": 1}


# ================= #2 research/run =================

def _fake_papers():
    return [
        {"title": "Fake Paper One", "doi": "10.1/fake-one", "year": 2023,
         "authors": ["A. Author"], "venue": "J. Fake", "url": "https://doi.org/10.1/fake-one",
         "abstract": "Abstract one.", "citation_count": 42, "source": "fake",
         "credibility": None, "file_id": None, "file_name": None,
         "relevance": 90, "credibility_score": 80, "tier": "High"},
        {"title": "Fake Paper Two", "doi": "10.1/fake-two", "year": 2021,
         "authors": ["B. Author"], "venue": "J. Fake", "url": "https://doi.org/10.1/fake-two",
         "abstract": "Abstract two.", "citation_count": 7, "source": "fake",
         "credibility": None, "file_id": None, "file_name": None,
         "relevance": 70, "credibility_score": 60, "tier": "Medium"},
    ]


def test_research_run_saves_and_dedups(client, monkeypatch):
    """POST research/run -> 200 count 2, papers 2, prisma.citation_stats ada;
    ulangi -> count 0 (dedup), papers existing tetap 2."""
    import app.projects as projects_mod
    monkeypatch.setattr(projects_mod, "literature_search",
                        lambda q, limit=25, context="": _fake_papers())
    h = signup(client, "s1b-run@example.com")
    wid, pid = _mk_project(client, h)
    body = {"title": "Pengaruh media sosial", "detail_question": "pada mahasiswa",
            "method": "survei", "type": "full_scope_project"}
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/research/run",
                    headers=h, json=body)
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["count"] == 2, out
    assert len(out["papers"]) == 2
    assert "citation_stats" in out["prisma"]
    assert out["prisma"]["counts"]["total"] == 2
    # ulangi -> dedup, count 0, existing tetap 2
    r2 = client.post(f"/api/workspaces/{wid}/projects/{pid}/research/run",
                     headers=h, json=body)
    assert r2.status_code == 200, r2.text
    out2 = r2.json()
    assert out2["count"] == 0, out2
    assert len(out2["papers"]) == 2


def test_research_run_auth_and_cross_user(client):
    """Tanpa auth -> 401. Project user lain -> 404."""
    h = signup(client, "s1b-run-owner@example.com")
    other = signup(client, "s1b-run-other@example.com")
    wid, pid = _mk_project(client, h)
    body = {"title": "Topik", "type": "full_scope_project"}
    url = f"/api/workspaces/{wid}/projects/{pid}/research/run"
    assert client.post(url, json=body).status_code == 401
    assert client.post(url, headers=other, json=body).status_code == 404
