"""W14 F7: synthesis + export — citation formats (APA7/IEEE/Harvard/BibTeX/RIS),
comparison table, thematic review + research-gap (extractive), reference
existence check with Crossref mocked.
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
ABSTRACT2 = (
    "This paper aims to review adaptive learning systems. We analyze 40 prior "
    "studies using a systematic method. Findings demonstrate mixed effects on "
    "retention. Limitations include publication bias."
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
    r = client.post("/api/auth/signup", json={"email": "w14f7@example.com", "password": "password123"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _lib(client, h, title, abstract, url="https://doi.org/10.1/w14f7a"):
    wid = client.post("/api/workspaces", json={"name": "WS"}, headers=h).json()["id"]
    pid = client.post(f"/api/workspaces/{wid}/projects", json={"name": "Ch2"}, headers=h).json()["id"]
    r = client.post(f"/api/projects/{pid}/documents/from-paper", json={
        "title": title, "text": abstract, "authors": "Wendi Gunawan Author, B. Second",
        "year": 2022, "venue": "Journal of Educational Technology", "url": url,
    }, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["file_id"]


def _two_papers(client, h) -> list[str]:
    return [_lib(client, h, "ML Tutoring Study", ABSTRACT),
            _lib(client, h, "Adaptive Learning Review", ABSTRACT2,
                 "https://doi.org/10.1/w14f7b")]


# ---- pure formatters ----

def test_format_apa7():
    from app.db import TopicJournal
    from app.synthesis import format_apa7
    j = TopicJournal(title="Deep Learning Survey", authors=["Wendi Gunawan Author"],
                     year=2021, doi="10.1/ss1", journal="Journal of Educational Technology")
    out = format_apa7(j, 1)
    assert out == ("[1] Author, W. G. (2021). Deep Learning Survey. "
                   "Journal of Educational Technology. https://doi.org/10.1/ss1.")


def test_format_ieee():
    from app.db import TopicJournal
    from app.synthesis import format_ieee
    j = TopicJournal(title="Deep Learning Survey", authors=["Wendi Gunawan Author"],
                     year=2021, doi="10.1/ss1", journal="Journal of Educational Technology")
    out = format_ieee(j, 2)
    assert out == ('[2] W. G. Author, "Deep Learning Survey," '
                   'Journal of Educational Technology, 2021. doi: 10.1/ss1.')


def test_format_harvard():
    from app.db import TopicJournal
    from app.synthesis import format_harvard
    j = TopicJournal(title="Deep Learning Survey", authors=["Wendi Gunawan Author"],
                     year=2021, doi="10.1/ss1", journal="Journal of Educational Technology")
    out = format_harvard(j, 1)
    assert out == ("[1] Author, W.G. (2021) 'Deep Learning Survey', "
                   "Journal of Educational Technology. doi: 10.1/ss1.")


def test_bibtex():
    from app.db import TopicJournal
    from app.synthesis import to_bibtex
    j = TopicJournal(title="Deep Learning Survey", authors=["Wendi Author", "C. Dee"],
                     year=2021, doi="10.1/ss1", journal="JET")
    out = to_bibtex([j])
    assert out[0].startswith("@article{Author20211,")
    assert "author = {{Wendi Author} and {C. Dee}}," in out[0]
    assert "title = {{Deep Learning Survey}}," in out[0]
    assert "doi = {{10.1/ss1}}," in out[0]
    assert out[0].endswith("}")


def test_ris():
    from app.db import TopicJournal
    from app.synthesis import to_ris
    j = TopicJournal(title="Deep Learning Survey", authors=["Wendi Author"],
                     year=2021, doi="10.1/ss1", journal="JET")
    out = to_ris([j])
    lines = out[0].splitlines()
    assert lines[0] == "TY  - JOUR"
    assert "AU  - Wendi Author" in lines
    assert "PY  - 2021" in lines
    assert "DO  - 10.1/ss1" in lines
    assert lines[-1] == "ER  - "


def test_styles_genuinely_different():
    from app.db import TopicJournal
    from app.synthesis import format_apa7, format_harvard, format_ieee
    j = TopicJournal(title="T", authors=["Wendi Author"], year=2021,
                     doi="10.1/x", journal="J")
    assert len({format_apa7(j), format_ieee(j), format_harvard(j)}) == 3


# ---- export endpoint ----

def test_export_endpoint_all_styles(client):
    h = _h(client)
    ids = _two_papers(client, h)
    for style, check in (
        ("apa7", "https://doi.org/10.1/w14f7a."),
        ("ieee", "doi: 10.1/w14f7a."),
        ("harvard", "'ML Tutoring Study'"),
    ):
        r = client.post("/api/library/export", headers=h,
                        json={"file_ids": ids, "style": style})
        assert r.status_code == 200, (style, r.text)
        body = r.json()
        assert body["style"] == style
        assert body["mode"] == "extractive"
        assert len(body["references"]) == 2
        assert check in body["references"][0]
        assert "review before use" in body["disclaimer"]
    r = client.post("/api/library/export", headers=h,
                    json={"file_ids": ids, "style": "bibtex"})
    assert r.json()["references"][0].startswith("@article{")
    r = client.post("/api/library/export", headers=h,
                    json={"file_ids": ids, "style": "ris"})
    assert r.json()["references"][0].startswith("TY  - JOUR")


def test_export_invalid_style_422(client):
    h = _h(client)
    r = client.post("/api/library/export", headers=h,
                    json={"file_ids": ["x"], "style": "mla"})
    assert r.status_code == 422


def test_export_other_users_paper_404(client):
    h = _h(client)
    ids = _two_papers(client, h)
    r2 = client.post("/api/auth/signup", json={"email": "w14f7b@example.com", "password": "password123"})
    h2 = {"Authorization": f"Bearer {r2.json()['token']}"}
    r = client.post("/api/library/export", headers=h2,
                    json={"file_ids": ids, "style": "apa7"})
    assert r.status_code == 404


# ---- comparison table ----

def test_compare_table(client):
    h = _h(client)
    ids = _two_papers(client, h)
    r = client.post("/api/library/compare", headers=h,
                    json={"file_ids": ids, "style": "apa7"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "extractive"
    assert body["columns"] == ["n", "title", "year", "venue", "method",
                               "findings", "citation"]
    assert len(body["rows"]) == 2
    row = body["rows"][0]
    assert row["n"] == 1 and row["title"] == "ML Tutoring Study"
    assert "survey of 120" in row["method"]
    assert "15% improvement" in row["findings"]
    assert "[1]" in row["citation"]


def test_compare_requires_two_papers(client):
    h = _h(client)
    r = client.post("/api/library/compare", headers=h,
                    json={"file_ids": ["x"], "style": "apa7"})
    assert r.status_code == 422


# ---- thematic review + research gap ----

def test_review_extractive_with_gap(client):
    h = _h(client)
    ids = _two_papers(client, h)
    r = client.post("/api/library/review", headers=h,
                    json={"file_ids": ids, "topic": "machine learning tutoring",
                          "style": "apa7"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "extractive"
    assert "AI-assisted draft - review before use" in body["disclaimer"]
    assert "machine learning tutoring" in body["review"]
    assert "[1]" in body["review"] and "[2]" in body["review"]
    assert "References:" in body["review"]
    gap = body["research_gap"]
    assert gap["n_papers"] == 2
    assert len(gap["stated_limitations"]) == 2  # both abstracts state one
    assert "small sample" in gap["stated_limitations"][0]["limitation"]


def test_review_llm_path(client, monkeypatch):
    h = _h(client)
    ids = _two_papers(client, h)
    monkeypatch.setenv("ILMU_API_KEY", "test-key")
    import app.synthesis as syn

    async def fake_chat(messages, max_tokens=600):
        return "Tutoring improves outcomes [1]. Adaptive systems show mixed effects [2]."
    monkeypatch.setattr(syn, "ilmu_chat", fake_chat)
    r = client.post("/api/library/review", headers=h,
                    json={"file_ids": ids, "topic": "tutoring", "style": "apa7"})
    body = r.json()
    assert body["mode"] == "ilmu"
    assert "[1]" in body["review"]


# ---- reference existence check (Crossref mocked) ----

def _mock_crossref(monkeypatch, exists_map: dict):
    import app.synthesis as syn

    async def fake_check(doi: str) -> dict:
        doi = (doi or "").lower()
        if doi in exists_map:
            return {"doi": doi, "exists": True, "status": "verified",
                    "title": exists_map[doi]}
        return {"doi": doi, "exists": False, "status": "missing", "title": None}
    monkeypatch.setattr(syn, "check_doi", fake_check)


def test_ref_check_verified_and_missing(client, monkeypatch):
    h = _h(client)
    _mock_crossref(monkeypatch, {"10.1/exists": "A Real Title"})
    r = client.post("/api/library/references/check", headers=h,
                    json={"dois": ["10.1/exists", "10.1/missing"]})
    assert r.status_code == 200, r.text
    res = {x["doi"]: x for x in r.json()["results"]}
    assert res["10.1/exists"]["status"] == "verified"
    assert res["10.1/exists"]["exists"] is True
    assert res["10.1/exists"]["title"] == "A Real Title"
    assert res["10.1/missing"]["status"] == "missing"
    assert res["10.1/missing"]["exists"] is False


def test_ref_check_fail_graceful_on_network_error(client, monkeypatch):
    import app.synthesis as syn

    async def boom(doi: str) -> dict:
        raise RuntimeError("network down")
    monkeypatch.setattr(syn, "check_doi", boom)
    h = _h(client)
    r = client.post("/api/library/references/check", headers=h,
                    json={"dois": ["10.1/anything"]})
    assert r.status_code == 200, r.text
    body = r.json()["results"][0]
    assert body["status"] == "error"
    assert body["exists"] is False


def test_ref_check_cached_no_duplicate_calls(client, monkeypatch):
    h = _h(client)
    calls = []

    async def fake_check(doi: str) -> dict:
        calls.append(doi)
        return {"doi": doi, "exists": True, "status": "verified", "title": "T"}
    import app.synthesis as syn
    monkeypatch.setattr(syn, "check_doi", fake_check)
    for _ in range(2):
        r = client.post("/api/library/references/check", headers=h,
                        json={"dois": ["10.1/cached"]})
        assert r.status_code == 200
    assert calls == ["10.1/cached"]  # second call served from doi_ref_checks cache


def test_ref_check_unauth_401(client):
    r = client.post("/api/library/references/check", json={"dois": ["10.1/x"]})
    assert r.status_code == 401
