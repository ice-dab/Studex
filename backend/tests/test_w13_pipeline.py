"""W13: F3 endpoint compat + persistence; F2 discovery pipeline.

RED first. Uses same fixture pattern as test_wave2.py.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    import importlib

    import app.db as db_mod
    importlib.reload(db_mod)
    import app.main as main_mod
    importlib.reload(main_mod)
    with TestClient(main_mod.app) as c:
        yield c


STRONG = {
    "id": "y", "title": "Strong Paper", "citation_count": 400,
    "is_retracted": False, "year": 2022, "doi": "10.1/y",
    "journal": "Good Journal", "publisher": "Publisher",
    "authors": ["A", "B"],
    "doc_type": "article", "fwci": 3.2, "is_doaj": True,
    "has_abstract": True, "venue_h_index": 120,
}


def _h(client) -> dict:
    r = client.post("/api/auth/signup", json={"email": "w13@example.com", "password": "password123"})
    assert r.status_code == 201, r.text
    client.post("/api/profile", json={
        "field": "CS", "research_topic": "machine learning in education",
        "level": "undergraduate", "preferred_language": "en",
    }, headers={"Authorization": f"Bearer {r.json()['token']}"})
    return {"Authorization": f"Bearer {r.json()['token']}"}


# ---- F3: endpoint compat ----

def test_credibility_endpoint_old_fields_retained(client):
    h = _h(client)
    r = client.post("/api/credibility", json=STRONG, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    # old shape intact
    for field in ("score", "citation_band", "retracted", "predatory_flags",
                  "metadata_complete", "reasons", "narrative"):
        assert field in body, f"missing old field {field}"
    # new fields
    assert "score_v2" in body
    v2 = body["score_v2"]
    assert set(v2) >= {"score", "tier", "badges", "hidden", "breakdown", "weights"}
    assert 0 <= v2["score"] <= 100
    assert len(v2["breakdown"]) == 6
    assert v2["tier"] in ("High", "Medium", "Low")


def test_credibility_endpoint_retracted_hidden(client):
    h = _h(client)
    r = client.post("/api/credibility", json={**STRONG, "is_retracted": True}, headers=h)
    assert r.status_code == 200
    v2 = r.json()["score_v2"]
    assert v2["score"] == 0
    assert v2["hidden"] is True
    assert "Retracted" in v2["badges"]


def test_credibility_endpoint_weights_slider(client):
    h = _h(client)
    # weights passed alongside paper fields
    r = client.post("/api/credibility", json={
        **STRONG, "weights": {"citation_impact": 100, "venue": 0, "doc_type": 0,
                              "author": 0, "recency": 0, "integrity": 0},
    }, headers=h)
    assert r.status_code == 200, r.text
    v2 = r.json()["score_v2"]
    assert v2["weights"]["citation_impact"] == 100
    assert v2["weights"]["venue"] == 0
    # low-citation-weighted paper scores lower than default-weighted
    weak = {**STRONG, "fwci": 0.05, "citation_count": 0}
    r2 = client.post("/api/credibility", json={
        **weak, "weights": {"citation_impact": 100, "venue": 0, "doc_type": 0,
                            "author": 0, "recency": 0, "integrity": 0},
    }, headers=h)
    assert r2.json()["score_v2"]["score"] < r.json()["score_v2"]["score"]


def test_credibility_endpoint_invalid_weights_422(client):
    h = _h(client)
    r = client.post("/api/credibility", json={**STRONG, "weights": {"bogus": 10}}, headers=h)
    assert r.status_code == 422
    r = client.post("/api/credibility", json={**STRONG, "weights": {"venue": -5}}, headers=h)
    assert r.status_code == 422


def test_credibility_endpoint_recency_preference(client):
    h = _h(client)
    r = client.post("/api/credibility", json={
        **STRONG, "year": 2010, "recency_preference": "recent"}, headers=h)
    assert r.status_code == 200
    r2 = client.post("/api/credibility", json={
        **STRONG, "year": 2010, "recency_preference": "older"}, headers=h)
    assert r2.json()["score_v2"]["score"] > r.json()["score_v2"]["score"]


# ---- F3: persistence in research run ----

MOCK_SS = [{
    "paperId": "ss-1", "title": "Deep Learning for Education Survey",
    "authors": [{"name": "A. Author"}], "year": 2021, "citationCount": 300,
    "isRetracted": False, "externalIds": {"DOI": "10.1/ss1"},
    "venue": "Journal of Educational Technology",
    "publicationVenue": {"display_name": "Journal of Educational Technology", "publisher": "Springer"},
    "url": "https://doi.org/10.1/ss1",
}]


def _mock_sources(monkeypatch, oa=None):
    import app.sources as src

    async def fake_ss(query, limit):
        return [src.Paper(
            id="ss-1", title="Deep Learning for Education Survey",
            authors=["A. Author"], year=2021, citation_count=300,
            doi="10.1/ss1", journal="Journal of Educational Technology",
            publisher="Springer", doc_type="article",
        )]

    async def fake_oa(query, limit, language=None):
        return oa or []

    monkeypatch.setattr(src, "_fetch_semantic_scholar", fake_ss)
    monkeypatch.setattr(src, "_fetch_openalex", fake_oa)
    monkeypatch.setattr(src, "_get_cache", lambda key: None)


def test_research_run_persists_score_breakdown(client, monkeypatch):
    h = _h(client)
    _mock_sources(monkeypatch)
    r = client.post("/api/research/start", json={"purpose": "literature_review"}, headers=h)
    tid = r.json()["id"]
    r = client.post(f"/api/research/{tid}/run", headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    j = body["journals"][0]
    # v2 breakdown persisted + serialized in topic detail/run
    assert "score_breakdown" in j
    assert "score_tier" in j
    assert j["score_tier"] in ("High", "Medium", "Low")
    bd = j["score_breakdown"]
    assert isinstance(bd, dict) or isinstance(bd, list)
    # topic detail also returns it
    r2 = client.get(f"/api/topics/{tid}", headers=h)
    j2 = r2.json()["journals"][0]
    assert "score_breakdown" in j2 and "score_tier" in j2


# ---- F2: query understanding ----

def test_expand_keywords_heuristic_no_llm():
    from app.discovery import expand_keywords

    out = expand_keywords("pembelajaran mesin dalam pendidikan")
    assert "machine learning" in out or any("machine" in k for k in out)
    assert isinstance(out, list) and len(out) >= 2
    # EN passthrough + synonym expansion
    out2 = expand_keywords("machine learning education")
    assert len(out2) >= 2


def test_expand_keywords_llm_used_when_available(monkeypatch):
    import app.discovery as disc

    async def fake_chat(messages, max_tokens=600):
        return '["machine learning education", "ML pedagogy", "pembelajaran mesin"]'

    monkeypatch.setattr(disc, "ilmu_chat", fake_chat)
    monkeypatch.setenv("ILMU_API_KEY", "test-key")
    out = disc.expand_keywords("ml education")
    assert "machine learning education" in out


def test_expand_keywords_llm_failure_falls_back(monkeypatch):
    import app.discovery as disc

    async def boom(messages, max_tokens=600):
        raise RuntimeError("down")

    monkeypatch.setattr(disc, "ilmu_chat", boom)
    out = disc.expand_keywords("machine learning")
    assert isinstance(out, list) and out  # heuristic, no crash


# ---- F2: dedupe fuzzy ----

def test_dedupe_fuzzy_title_year_author():
    from app.models import Paper
    from app.sources import dedup

    a = Paper(id="1", title="Deep Learning for Education: A Survey",
              authors=["A. Author"], year=2021, doi=None)
    b = Paper(id="2", title="Deep Learning for Education:  A Survey",
              authors=["A. Author"], year=2021, doi=None)
    unique, removed = dedup([a, b])
    assert len(unique) == 1 and removed == 1


def test_dedupe_fuzzy_different_year_kept():
    from app.models import Paper
    from app.sources import dedup

    a = Paper(id="1", title="Deep Learning for Education: A Survey",
              authors=["A. Author"], year=2021, doi=None)
    b = Paper(id="2", title="Deep Learning for Education: A Survey",
              authors=["A. Author"], year=2015, doi=None)
    unique, removed = dedup([a, b])
    assert len(unique) == 2 and removed == 0


# ---- F2: sources crossref/core present + fail-graceful ----

def test_guided_fetch_includes_crossref_and_core(monkeypatch):
    import app.sources as src

    async def fake_ss(query, limit):
        return [src.Paper(id="ss1", title="SS Paper", authors=["A"], year=2020,
                          doi="10.1/ss", citation_count=10)]

    async def fake_oa(query, limit, language=None):
        return [src.Paper(id="oa1", title="OA Paper", authors=["A"], year=2020,
                          doi="10.1/oa", citation_count=10)]

    async def fake_cr(query, limit):
        return [src.Paper(id="cr1", title="CR Paper", authors=["A"], year=2020,
                          doi="10.1/cr", citation_count=10)]

    async def fake_core(query, limit):
        return [src.Paper(id="co1", title="CORE Paper", authors=["A"], year=2020,
                          doi="10.1/co", citation_count=10)]

    monkeypatch.setattr(src, "_fetch_semantic_scholar", fake_ss)
    monkeypatch.setattr(src, "_fetch_openalex", fake_oa)
    monkeypatch.setattr(src, "_fetch_crossref", fake_cr)
    monkeypatch.setattr(src, "_fetch_core", fake_core)
    monkeypatch.setattr(src, "_get_cache", lambda key: None)
    monkeypatch.setenv("CORE_API_KEY", "test-key")

    import asyncio
    out = asyncio.run(src.guided_fetch({"research_topic": "ml", "field": "", "level": ""}, limit=20))
    assert set(out["sources_used"]) >= {"semantic_scholar", "openalex", "crossref", "core"}
    assert len(out["papers"]) == 4
    assert out["errors"] == []


def test_guided_fetch_core_skipped_without_key(monkeypatch):
    import app.sources as src

    async def fake_ss(query, limit):
        return []

    async def fake_oa(query, limit, language=None):
        return [src.Paper(id="oa1", title="OA Paper", authors=["A"], year=2020,
                          doi="10.1/oa")]

    async def fake_cr(query, limit):
        return []

    monkeypatch.setattr(src, "_fetch_semantic_scholar", fake_ss)
    monkeypatch.setattr(src, "_fetch_openalex", fake_oa)
    monkeypatch.setattr(src, "_fetch_crossref", fake_cr)
    monkeypatch.setattr(src, "_get_cache", lambda key: None)
    monkeypatch.delenv("CORE_API_KEY", raising=False)
    monkeypatch.setattr(src, "CORE_API_URL", "https://core.invalid")  # unreachable

    import asyncio
    out = asyncio.run(src.guided_fetch({"research_topic": "ml", "field": "", "level": ""}, limit=20))
    assert "core" not in out["sources_used"]
    assert "openalex" in out["sources_used"]


def test_guided_fetch_all_dead_returns_empty():
    import app.sources as src
    import asyncio
    import os

    # ensure core task is created so all four can fail
    orig_key = os.environ.get("CORE_API_KEY")
    os.environ["CORE_API_KEY"] = "x"
    orig = {}
    for name in ("_fetch_semantic_scholar", "_fetch_openalex", "_fetch_crossref", "_fetch_core"):
        orig[name] = getattr(src, name)

        async def boom(query, limit, _n=name):
            raise RuntimeError("down")

        setattr(src, name, boom)
    try:
        src._cache.clear()
        out = asyncio.run(src.guided_fetch({"research_topic": "ml", "field": "", "level": ""}, limit=20))
        assert out["papers"] == []
        assert out["sources_used"] == []
    finally:
        src._cache.clear()
        for k, v in orig.items():
            setattr(src, k, v)
        if orig_key is None:
            os.environ.pop("CORE_API_KEY", None)
        else:
            os.environ["CORE_API_KEY"] = orig_key
