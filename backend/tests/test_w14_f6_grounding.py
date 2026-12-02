"""W14 F6: advisor grounding — citations [n] to Library papers, no-support
answer + offer-search, DOI verified via Crossref (mocked), AI-assisted label,
UI language (en/ms), extractive fallback without LLM key.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

ABSTRACT = (
    "The objective of this study was to evaluate machine learning tutoring for "
    "undergraduate students. We conducted a survey of 120 participants. "
    "Results showed a 15% improvement in exam scores (p<0.05). Limitations "
    "include the small sample."
)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "extractive")
    monkeypatch.delenv("ILMU_API_KEY", raising=False)
    import importlib

    import app.db as db_mod
    importlib.reload(db_mod)
    import app.deps as deps_mod
    importlib.reload(deps_mod)
    import app.workspace as ws_mod
    importlib.reload(ws_mod)
    import app.research_assistant as ra_mod
    importlib.reload(ra_mod)
    import app.advisor as adv_mod
    importlib.reload(adv_mod)
    import app.projects as proj_mod
    importlib.reload(proj_mod)
    import app.paper_ai as pai_mod
    importlib.reload(pai_mod)
    import app.synthesis as syn_mod
    importlib.reload(syn_mod)
    import app.main as main_mod
    importlib.reload(main_mod)
    with TestClient(main_mod.app) as c:
        yield c


def _h(client) -> dict:
    r = client.post("/api/auth/signup", json={"email": "w14f6@example.com", "password": "password123"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _lib(client, h, title, abstract, url):
    wid = client.post("/api/workspaces", json={"name": "WS"}, headers=h).json()["id"]
    pid = client.post(f"/api/workspaces/{wid}/projects", json={"name": "Ch2"}, headers=h).json()["id"]
    r = client.post(f"/api/projects/{pid}/documents/from-paper", json={
        "title": title, "text": abstract, "authors": "A. Author",
        "year": 2023, "venue": "J. Example Stud.", "url": url,
    }, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["file_id"]


def _mock_crossref(monkeypatch, exists_map: dict):
    """Patch synthesis.check_doi (the single Crossref path used by F6/F7)."""
    import app.synthesis as syn
    import app.advisor as adv

    async def fake_check(doi: str) -> dict:
        doi = (doi or "").lower()
        if doi in exists_map:
            return {"doi": doi, "exists": True, "status": "verified",
                    "title": exists_map[doi]}
        return {"doi": doi, "exists": False, "status": "missing", "title": None}
    monkeypatch.setattr(syn, "check_doi", fake_check)
    # advisor imports check_doi lazily from .synthesis -> patch module attr
    monkeypatch.setattr(adv, "_verify_doi", _wrap(fake_check))


def _wrap(fake_check):
    async def fake_verify(doi: str) -> bool:
        res = await fake_check(doi)
        return bool(res.get("exists"))
    return fake_verify


def _ask(client, h, question, lang="en"):
    return client.post("/api/research/advisor/grounded", headers=h,
                       json={"question": question, "language": lang})


# ---- grounding: supported answer carries real [n] citations ----

def test_grounding_supported_answer_cites_library(client, monkeypatch):
    h = _h(client)
    _lib(client, h, "ML Tutoring Study", ABSTRACT, "https://doi.org/10.1/w14f6")
    _mock_crossref(monkeypatch, {"10.1/w14f6": "ML Tutoring Study"})
    r = _ask(client, h, "What did the machine learning tutoring study find about exam scores?")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "extractive"
    assert body["offer_search"] is False
    assert body["language"] == "en"
    # label
    assert "AI-assisted draft - review before use" in body["disclaimer"]
    # citations are real library papers with DOI verified
    assert len(body["citations"]) >= 1
    c = body["citations"][0]
    assert c["n"] == 1
    assert c["doi"] == "10.1/w14f6"
    assert c["doi_status"] == "verified"
    assert c["title"] == "ML Tutoring Study"
    # answer quotes from the abstract
    assert "15% improvement" in body["answer"]


# ---- no support -> say so + offer search ----

def test_grounding_no_support_says_so_and_offers_search(client, monkeypatch):
    h = _h(client)
    _lib(client, h, "Quantum Chemistry Study",
         "We studied molecular bonds.", None)
    r = _ask(client, h, "What is known about deep sea marine biology populations?")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["offer_search"] is True
    assert "No support" in body["answer"]
    assert body["citations"] == []


def test_grounding_empty_library_offers_search(client):
    h = _h(client)
    r = _ask(client, h, "anything about ML")
    assert r.status_code == 200
    body = r.json()
    assert body["offer_search"] is True
    assert "No support" in body["answer"]


# ---- language: ms ----

def test_grounding_answers_in_ui_language_ms(client, monkeypatch):
    h = _h(client)
    _lib(client, h, "Kajian Tutoring ML", ABSTRACT, "https://doi.org/10.1/w14f6ms")
    _mock_crossref(monkeypatch, {"10.1/w14f6ms": "Kajian Tutoring ML"})
    r = _ask(client, h, "Apakah penemuan kajian tutoring pembelajaran mesin?", lang="ms")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["language"] == "ms"
    assert "sepadan" in body["answer"]  # ms extractive header
    assert "Draf dibantu AI" in body["disclaimer"]


def test_grounding_ms_no_support(client):
    h = _h(client)
    r = _ask(client, h, "soalan rawak", lang="ms")
    body = r.json()
    assert "Tiada sokongan" in body["answer"]


def test_grounding_invalid_language_422(client):
    h = _h(client)
    r = _ask(client, h, "question", lang="fr")
    assert r.status_code == 422


# ---- DOI verification: missing DOI -> unverified, still cited ----

def test_grounding_doi_missing_marked_unverified(client, monkeypatch):
    h = _h(client)
    _lib(client, h, "ML Tutoring Study", ABSTRACT, "https://doi.org/10.9999/fake")
    _mock_crossref(monkeypatch, {})  # nothing exists
    r = _ask(client, h, "machine learning tutoring exam scores?")
    body = r.json()
    assert body["citations"][0]["doi"] == "10.9999/fake"
    assert body["citations"][0]["doi_status"] == "unverified"


def test_grounding_crossref_error_fail_graceful(client, monkeypatch):
    """Network error at Crossref must not break the advisor (fail-graceful)."""
    h = _h(client)
    _lib(client, h, "ML Tutoring Study", ABSTRACT, "https://doi.org/10.1/x9")
    import app.advisor as adv

    async def boom(doi: str) -> bool:
        raise RuntimeError("crossref down")
    monkeypatch.setattr(adv, "_verify_doi", boom)
    r = _ask(client, h, "machine learning tutoring exam scores?")
    assert r.status_code == 200, r.text
    assert "15% improvement" in r.json()["answer"]


# ---- LLM path: markers bound to real rows only ----

def test_grounding_llm_marker_binding(client, monkeypatch):
    h = _h(client)
    fid = _lib(client, h, "ML Tutoring Study", ABSTRACT, "https://doi.org/10.1/w14f6")
    _mock_crossref(monkeypatch, {"10.1/w14f6": "ML Tutoring Study"})
    monkeypatch.setenv("ILMU_API_KEY", "test-key")
    import app.advisor as adv

    async def fake_chat(messages, max_tokens=600):
        return ("Machine tutoring improved scores by 15% [1]. "
                "Unsupported claim here [99].")
    monkeypatch.setattr(adv, "ilmu_chat", fake_chat)
    r = _ask(client, h, "machine learning tutoring exam scores?")
    body = r.json()
    assert body["mode"] == "ilmu"
    # [99] out of range dropped; only [1] bound to the real row
    assert len(body["citations"]) == 1
    assert body["citations"][0]["file_id"] == fid


def test_grounding_llm_down_falls_back_extractive(client, monkeypatch):
    h = _h(client)
    _lib(client, h, "ML Tutoring Study", ABSTRACT, "https://doi.org/10.1/w14f6")
    _mock_crossref(monkeypatch, {"10.1/w14f6": "ML Tutoring Study"})
    monkeypatch.setenv("ILMU_API_KEY", "test-key")
    import app.advisor as adv

    async def boom(messages, max_tokens=600):
        raise RuntimeError("ilmu down")
    monkeypatch.setattr(adv, "ilmu_chat", boom)
    r = _ask(client, h, "machine learning tutoring exam scores?")
    body = r.json()
    assert body["mode"] == "extractive"
    assert "15% improvement" in body["answer"]


# ---- auth ----

def test_grounding_unauth_401(client):
    r = client.post("/api/research/advisor/grounded", json={"question": "x"})
    assert r.status_code == 401


def test_grounding_blank_question_422(client):
    h = _h(client)
    r = client.post("/api/research/advisor/grounded", headers=h, json={"question": ""})
    assert r.status_code == 422
