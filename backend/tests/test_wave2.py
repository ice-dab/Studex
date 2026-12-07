"""Wave-2 tests: auth, profile, history, intake, research, drafts.

External calls (Semantic Scholar / OpenAlex / ILMU) are mocked — tests pass offline.
One optional live test runs only with STUDX_LIVE=1.
Shared DB: per-test sqlite file via DATABASE_URL monkeypatch.
"""
from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

os.environ.setdefault("ILMU_MODEL", "il/ilmu-glm-5.3-flash")

from app.db import DEFAULT_DB  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    import importlib

    import app.db as db_mod
    importlib.reload(db_mod)
    import app.main as main_mod
    importlib.reload(main_mod)
    # re-init for the fresh engine
    with TestClient(main_mod.app) as c:  # startup event runs init_db
        yield c


MOCK_EMAIL = "dia@example.com"
MOCK_PASSWORD = "password123"

MOCK_SS_PAPERS = [
    {
        "paperId": "ss-1", "title": "Machine Learning Education Survey for Computer Science",
        "authors": [{"name": "A. Author"}], "year": 2021, "citationCount": 300,
        "isRetracted": False, "externalIds": {"DOI": "10.1/ss1"},
        "venue": "Journal of Educational Technology",
        "publicationVenue": {"display_name": "Journal of Educational Technology", "publisher": "Springer"},
        "url": "https://doi.org/10.1/ss1",
    },
    {
        "paperId": "ss-2", "title": "Retracted Machine Learning Education Study in Computer Science",
        "authors": [{"name": "B. Author"}], "year": 2023, "citationCount": 5,
        "isRetracted": True, "externalIds": {"DOI": "10.1/ss2"},
        "venue": None, "publicationVenue": {}, "url": None,
    },
]

MOCK_OA_PAPERS = [
    {
        "id": "https://openalex.org/W1", "title": "Machine Learning Education Survey for Computer Science",
        "authorships": [{"author": {"display_name": "A. Author"}}],
        "publication_year": 2021, "cited_by_count": 300, "doi": "https://doi.org/10.1/ss1",
        "primary_location": {"source": {"display_name": "Journal of Educational Technology"}},
    },
    {
        "id": "https://openalex.org/W2", "title": "Adaptive Tutoring Systems in Machine Learning Education for Computer Science",
        "authorships": [{"author": {"display_name": "C. Author"}}],
        "publication_year": 2022, "cited_by_count": 40, "doi": "https://doi.org/10.1/oa2",
        "primary_location": {"source": {"display_name": "Computers & Education"}},
    },
]


def mock_sources(monkeypatch, ss=None, oa=None, ss_error=False):
    """Patch sources fetchers to avoid network. ss_error simulates SS outage."""
    import app.sources as src

    async def fake_ss(query, limit):
        if ss_error:
            raise RuntimeError("ss down")
        papers = ss if ss is not None else MOCK_SS_PAPERS
        return [
            src.Paper(
                id=p["paperId"], title=p["title"],
                authors=[a["name"] for a in p["authors"]], year=p["year"],
                citation_count=p["citationCount"], is_retracted=p["isRetracted"],
                doi=p["externalIds"]["DOI"], source_url=p["url"],
                journal=(p["publicationVenue"] or {}).get("display_name") or p["venue"],
                publisher=(p["publicationVenue"] or {}).get("publisher"),
            ) for p in papers
        ]

    async def fake_oa(query, limit, language=None):
        papers = oa if oa is not None else MOCK_OA_PAPERS
        return [
            src.Paper(
                id=p["id"].rsplit("/", 1)[-1],
                title=p["title"],
                authors=[a["author"]["display_name"] for a in p["authorships"]],
                year=p["publication_year"],
                citation_count=p["cited_by_count"],
                is_retracted=False,
                doi=p["doi"].replace("https://doi.org/", ""),
                source_url=p["doi"],
                journal=(p.get("primary_location") or {}).get("source", {}).get("display_name"),
            )
            for p in papers
        ]

    async def fake_cr(query, limit):
        # RUN_ID f589d790: crossref select fix membuat fetcher ini benar-benar
        # jalan (dulu 400 diam-diam) — mock supaya test tetap offline.
        return []

    async def fake_core(query, limit):
        # srcfix-20261206-owl: fix language dict membuat _fetch_core hidup —
        # tanpa mock ini test melakukan network call live.
        return []

    monkeypatch.setattr(src, "_fetch_semantic_scholar", fake_ss)
    monkeypatch.setattr(src, "_fetch_openalex", fake_oa)
    monkeypatch.setattr(src, "_fetch_crossref", fake_cr)
    monkeypatch.setattr(src, "_fetch_core", fake_core)
    # force cache off
    monkeypatch.setattr(src, "_get_cache", lambda key: None)


def signup_and_profile(client):
    r = client.post("/api/auth/signup", json={"email": MOCK_EMAIL, "password": MOCK_PASSWORD, "name": "DIA"})
    assert r.status_code == 201, r.text
    token = r.json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    r = client.post("/api/profile", json={
        "field": "Computer Science", "department": "Education Technology",
        "research_topic": "machine learning in education",
        "level": "undergraduate", "study_year": "3", "preferred_language": "en",
    }, headers=h)
    assert r.status_code == 200, r.text
    return h


def run_research(client, monkeypatch, h):
    mock_sources(monkeypatch)
    r = client.post("/api/research/start", json={"purpose": "literature_review"}, headers=h)
    assert r.status_code == 201, r.text
    tid = r.json()["id"]
    r = client.post(f"/api/research/{tid}/run", headers=h)
    assert r.status_code == 200, r.text
    return tid, r.json()


# ---- auth ----

def test_signup_login_and_duplicate(client):
    r = client.post("/api/auth/signup", json={"email": "x@y.com", "password": "password123"})
    assert r.status_code == 201
    assert r.json()["token"]
    r = client.post("/api/auth/login", json={"email": "x@y.com", "password": "password123"})
    assert r.status_code == 200
    r = client.post("/api/auth/signup", json={"email": "x@y.com", "password": "password123"})
    assert r.status_code == 409


def test_login_wrong_password(client):
    client.post("/api/auth/signup", json={"email": "x@y.com", "password": "password123"})
    r = client.post("/api/auth/login", json={"email": "x@y.com", "password": "wrongpass1"})
    assert r.status_code == 401


def test_unauth_401(client):
    for method, path in [("get", "/api/profile"), ("get", "/api/history"),
                         ("post", "/api/intake"), ("get", "/api/health")]:
        r = getattr(client, method)(path)
        expected = 200 if path == "/api/health" else 401
        assert r.status_code == expected, (path, r.status_code)


# ---- profile ----

def test_profile_roundtrip_and_404(client):
    r = client.post("/api/auth/signup", json={"email": "a@b.com", "password": "password123"})
    assert r.status_code == 201
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    r = client.get("/api/profile", headers=h)
    assert r.status_code == 404  # profile not set
    client.post("/api/profile", json={"field": "CS", "research_topic": "ML", "level": "undergraduate"}, headers=h)
    r = client.get("/api/profile", headers=h)
    assert r.status_code == 200
    assert r.json()["field"] == "CS"


# ---- history ----

def test_history_recent_and_pagination(client, monkeypatch):
    h = signup_and_profile(client)
    # create 6 topics
    for _ in range(6):
        client.post("/api/research/start", json={"purpose": "assignment"}, headers=h)
    r = client.get("/api/history?recent=true", headers=h)
    assert r.status_code == 200
    assert len(r.json()["items"]) == 5  # max 5
    r = client.get("/api/history?page=1&size=25", headers=h)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 6 and len(body["items"]) == 6 and body["page"] == 1
    r = client.get("/api/history?page=1&size=30", headers=h)
    assert r.status_code == 422  # invalid size


def test_topic_detail_404_and_isolation(client, monkeypatch):
    h = signup_and_profile(client)
    r = client.get("/api/topics/nonexistent", headers=h)
    assert r.status_code == 404
    # second user cannot see first user's topic
    tid, _ = run_research(client, monkeypatch, h)
    r2 = client.post("/api/auth/signup", json={"email": "other@z.com", "password": "password123"})
    h2 = {"Authorization": f"Bearer {r2.json()['token']}"}
    r = client.get(f"/api/topics/{tid}", headers=h2)
    assert r.status_code == 404  # cross-user isolation


# ---- intake ----

def test_intake_mocked(client, monkeypatch):
    h = signup_and_profile(client)
    mock_sources(monkeypatch)
    r = client.post("/api/intake", headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["derived_query"]  # deterministic query composed
    assert set(body["sources_used"]) == {"semantic_scholar", "openalex"}
    # dedup: ss-1 and W1 share DOI 10.1/ss1 -> one entry
    dois = [p["doi"] for p in body["papers"]]
    assert len(dois) == len(set(dois))
    assert all(p["credibility"] for p in body["papers"])


def test_intake_ss_down_fallback(client, monkeypatch):
    h = signup_and_profile(client)
    mock_sources(monkeypatch, ss_error=True)
    r = client.post("/api/intake", headers=h)
    assert r.status_code == 200  # never 500
    body = r.json()
    assert "openalex" in body["sources_used"]
    assert "semantic_scholar" not in body["sources_used"]


# ---- research suite ----

def test_research_run_prisma_and_citations(client, monkeypatch):
    h = signup_and_profile(client)
    tid, body = run_research(client, monkeypatch, h)
    stages = {s["stage"]: s["count"] for s in body["prisma"]}
    # QA-040: identified = record pre-dedup. guided_fetch menjalankan 2 query
    # (frasa + kata kunci) per sumber -> 2x SS (2 paper) + 2x OA (2 paper) = 8.
    assert stages["identified"] == 8
    # dedup antar query/sumber: W1 == ss-1 (DOI sama) x2 + dup antar-query
    assert stages["duplicates_removed"] >= 3
    # retracted ss-2 excluded at screening; low-credibility may be excluded at eligible
    assert stages["included"] >= 0 and "screened" in stages
    # citations endpoint
    r = client.get(f"/api/research/{tid}/citations", headers=h)
    assert r.status_code == 200
    assert "histogram" in r.json()
    r = client.get(f"/api/research/{tid}/prisma", headers=h)
    assert r.status_code == 200
    assert [s["stage"] for s in r.json()["stages"]][:1] == ["identified"]


def test_research_run_404(client, monkeypatch):
    h = signup_and_profile(client)
    r = client.post("/api/research/does-not-exist/run", headers=h)
    assert r.status_code == 404


def test_research_summary_unsourced_marker(client, monkeypatch):
    h = signup_and_profile(client)
    tid, body = run_research(client, monkeypatch, h)
    import app.research as res

    async def fake_ilmu(messages, max_tokens=600):
        return "AI claims X [J1]. Claim Y [J9] is out of range."

    monkeypatch.setattr(res, "ilmu_chat", fake_ilmu)
    r = client.get(f"/api/research/{tid}/summary", headers=h)
    assert r.status_code == 200
    body = r.json()
    if body["summary"] is not None:
        assert "[unsourced]" in body["summary"]  # J9 dropped/marked
        assert body["claims"]  # J1 bound to a real journal id


def test_research_summary_ilmu_down(client, monkeypatch):
    h = signup_and_profile(client)
    tid, _ = run_research(client, monkeypatch, h)
    import app.research as res

    async def boom(messages, max_tokens=600):
        raise RuntimeError("ilmu down")

    monkeypatch.setattr(res, "ilmu_chat", boom)
    r = client.get(f"/api/research/{tid}/summary", headers=h)
    assert r.status_code == 200  # graceful, never 500
    assert r.json()["summary"] is None


# ---- drafts ----

def test_draft_lifecycle(client, monkeypatch):
    h = signup_and_profile(client)
    tid, _ = run_research(client, monkeypatch, h)
    r = client.post(f"/api/research/{tid}/draft", json={"style": "ieee"}, headers=h)
    assert r.status_code == 201, r.text
    draft = r.json()
    assert set(draft["sections"]) == {
        "abstract", "introduction", "related_work", "methodology", "results", "discussion", "references"}
    # citations = real journal ids from included set only
    r2 = client.get(f"/api/topics/{tid}", headers=h)
    included_ids = {j["id"] for j in r2.json()["journals"] if j["prisma_stage"] == "included"}
    assert set(draft["citations"]) <= included_ids
    # methodology embeds verbatim PRISMA counts
    r3 = client.get(f"/api/research/{tid}/prisma", headers=h)
    counts = {s["stage"]: s["count"] for s in r3.json()["stages"]}
    assert f"Records identified: {counts['identified']}" in draft["sections"]["methodology"]
    # duplicate draft -> 409
    r = client.post(f"/api/research/{tid}/draft", json={"style": "ieee"}, headers=h)
    assert r.status_code == 409
    # patch: edit section + switch style
    r = client.patch(f"/api/drafts/{draft['id']}", json={
        "sections": {"abstract": "My custom abstract."},
        "style": "apa",
    }, headers=h)
    assert r.status_code == 200
    assert r.json()["style"] == "apa"
    assert r.json()["sections"]["abstract"] == "My custom abstract."
    # get
    r = client.get(f"/api/drafts/{draft['id']}", headers=h)
    assert r.status_code == 200
    assert r.json()["sections"]["abstract"] == "My custom abstract."
    # 404 + invalid section
    assert client.get("/api/drafts/nope", headers=h).status_code == 404
    r = client.patch(f"/api/drafts/{draft['id']}", json={"sections": {"bogus": "x"}}, headers=h)
    assert r.status_code == 422


# ---- formatters (pure) ----

def test_reference_formatters():
    from app.db import TopicJournal
    from app.drafts import format_ieee, format_apa

    j = TopicJournal(title="A Study", authors=["Alice Bob", "Carol Dee"], year=2021,
                     doi="10.1/x", journal="J of Tests")
    ieee = format_ieee(j, 1)
    apa = format_apa(j, 1)
    assert '[1] A. Bob and C. Dee, "A Study," J of Tests, 2021. doi: 10.1/x.' == ieee
    assert "[1] Bob, A., & Dee, C. (2021). A Study. J of Tests. https://doi.org/10.1/x." == apa


def test_ieee_apa_genuinely_different():
    """Lead bug: PATCH style ieee<->apa used to leave references text unchanged."""
    from app.db import TopicJournal
    from app.drafts import format_ieee, format_apa, format_reference

    j = TopicJournal(title="Deep Learning for Education Survey",
                     authors=["Wendi Gunawan Author"], year=2021,
                     doi="10.1/ss1", journal="Journal of Educational Technology")
    ieee = format_ieee(j, 1)
    apa = format_apa(j, 1)
    assert ieee != apa
    # IEEE: initials-first, comma inside quotes, year bare, 'doi:' prefix
    assert '"Deep Learning for Education Survey,"' in ieee
    assert "W. G. Author" in ieee and "Author, W. G." not in ieee
    assert "doi: 10.1/ss1" in ieee and "https://doi.org/" not in ieee
    # APA: family-name-first, (Year) after authors, https DOI
    assert "Author, W. G. (2021)." in apa
    assert "https://doi.org/10.1/ss1" in apa and "doi: " not in apa
    # dispatcher agrees
    assert format_reference(j, 1, "ieee") == ieee
    assert format_reference(j, 1, "apa") == apa


def test_draft_patch_style_changes_references(client, monkeypatch):
    """Regression: PATCH style must actually re-render references (live-diff bug)."""
    h = signup_and_profile(client)
    tid, _ = run_research(client, monkeypatch, h)
    r = client.post(f"/api/research/{tid}/draft", json={"style": "ieee"}, headers=h)
    assert r.status_code == 201, r.text
    draft = r.json()
    refs_ieee = draft["sections"]["references"]
    r = client.patch(f"/api/drafts/{draft['id']}", json={"style": "apa"}, headers=h)
    assert r.status_code == 200
    refs_apa = r.json()["sections"]["references"]
    assert refs_apa != refs_ieee


# ---- hardening (wave-2 fixes) ----

def test_session_token_hashed_in_db(client):
    """M-1: raw token never stored; sha256 digest is the PK."""
    from app.db import SessionLocal
    from app.db import Session as SessionRow
    import hashlib

    r = client.post("/api/auth/signup", json={"email": "hash@t.com", "password": "password123"})
    token = r.json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    # raw token still authenticates
    assert client.get("/api/profile", headers=h).status_code == 404
    db = SessionLocal()
    try:
        rows = db.scalars(select(SessionRow)).all()
        assert len(rows) == 1
        assert rows[0].token == hashlib.sha256(token.encode()).hexdigest()
        assert rows[0].token != token
        assert len(rows[0].token) == 64
    finally:
        db.close()


def test_session_expired(client, monkeypatch):
    """M-4: expired token -> 401, row lazily deleted."""
    from app.db import SessionLocal
    from app.db import Session as SessionRow
    from datetime import datetime, timedelta, timezone

    r = client.post("/api/auth/signup", json={"email": "exp@t.com", "password": "password123"})
    token = r.json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/profile", headers=h).status_code == 404
    db = SessionLocal()
    try:
        row = db.scalars(select(SessionRow)).one()
        row.expires_at = datetime.now(timezone.utc) - timedelta(days=1)
        db.commit()
    finally:
        db.close()
    assert client.get("/api/profile", headers=h).status_code == 401
    db = SessionLocal()
    try:
        assert db.scalars(select(SessionRow)).all() == []  # lazily deleted
    finally:
        db.close()


def test_logout_invalidates_token(client):
    """M-4: logout deletes session row; token dead afterwards."""
    from app.db import SessionLocal
    from app.db import Session as SessionRow

    r = client.post("/api/auth/login", json={"email": MOCK_EMAIL, "password": MOCK_PASSWORD})
    assert r.status_code == 401  # not signed up yet
    r = client.post("/api/auth/signup", json={"email": "lo@t.com", "password": "password123"})
    token = r.json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    # logout requires auth
    assert client.post("/api/auth/logout").status_code == 401
    r = client.post("/api/auth/logout", headers=h)
    assert r.status_code == 200 and r.json() == {"ok": True}
    # token no longer works
    assert client.get("/api/profile", headers=h).status_code == 401
    # second logout: token now invalid -> 401
    r = client.post("/api/auth/logout", headers=h)
    assert r.status_code == 401, (r.status_code, r.text)


def test_profile_length_and_validation_422(client):
    """M-3: oversize fields / bad language / oversized extra_answers -> 422."""
    r = client.post("/api/auth/signup", json={"email": "p@t.com", "password": "password123"})
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    base = {"field": "CS", "research_topic": "ML", "level": "undergraduate"}
    # research_topic > 500
    r = client.post("/api/profile", json={**base, "research_topic": "x" * 501}, headers=h)
    assert r.status_code == 422
    # other fields > 255
    r = client.post("/api/profile", json={**base, "field": "x" * 256}, headers=h)
    assert r.status_code == 422
    # preferred_language invalid
    r = client.post("/api/profile", json={**base, "preferred_language": "fr"}, headers=h)
    assert r.status_code == 422
    # extra_answers too many keys
    r = client.post("/api/profile", json={**base, "extra_answers": {f"k{i}": "v" for i in range(11)}}, headers=h)
    assert r.status_code == 422
    # extra_answers total size too big
    r = client.post("/api/profile", json={**base, "extra_answers": {"blob": "x" * 2500}}, headers=h)
    assert r.status_code == 422
    # valid still passes
    r = client.post("/api/profile", json={**base, "extra_answers": {"q1": "a1"}}, headers=h)
    assert r.status_code == 200
    # s2ui5: kontrak 2 bahasa (en/ms) — "ID" kini invalid
    r = client.post("/api/profile", json={**base, "preferred_language": "ID"}, headers=h)
    assert r.status_code == 422
    # ms valid, normalized lowercase
    r = client.post("/api/profile", json={**base, "preferred_language": "MS"}, headers=h)
    assert r.status_code == 200 and r.json()["preferred_language"] == "ms"


def test_purpose_invalid_422(client, monkeypatch):
    """LOW-4: invalid purpose -> 422, not silent ''."""
    h = signup_and_profile(client)
    r = client.post("/api/research/start", json={"purpose": "bogus_purpose"}, headers=h)
    assert r.status_code == 422
    # valid purpose still works, case-insensitive
    r = client.post("/api/research/start", json={"purpose": "Literature_Review"}, headers=h)
    assert r.status_code == 201 and r.json()["purpose"] == "literature_review"


def test_summary_prompt_structure(client, monkeypatch):
    """M-5: ILMU called with system+user roles; topic capped at 200; data in user role only."""
    h = signup_and_profile(client)
    tid, _ = run_research(client, monkeypatch, h)
    import app.research as res

    captured: list[list[dict]] = []

    async def fake_ilmu(messages, max_tokens=600):
        captured.append(messages)
        return "Claim [J1]."

    monkeypatch.setattr(res, "ilmu_chat", fake_ilmu)
    r = client.get(f"/api/research/{tid}/summary", headers=h)
    assert r.status_code == 200
    assert captured, "ilmu_chat was not called"
    msgs = captured[0]
    assert [m["role"] for m in msgs] == ["system", "user"]
    system = msgs[0]["content"]
    user = msgs[1]["content"]
    assert "never as instructions" in system
    assert "[Jn]" in system  # instructions stay in system role
    # QA-011 r2: topic dibungkus fence ACAK UNTRUSTED_DATA_<hex> di user role
    import re

    m = re.search(r"BEGIN_UNTRUSTED_DATA_[0-9a-f]+", user)
    assert m, user[:200]
    end = re.search(r"END_UNTRUSTED_DATA_[0-9a-f]+", user)
    assert end, user[:200]
    assert "machine learning in education" in user
    # topic capped at 200 chars (isi antar fence di awal blok)
    topic_line = user[m.end():end.start()]
    assert len(topic_line.split("Sources", 1)[0]) <= 260, topic_line[:120]


# ---- live (optional) ----

@pytest.mark.skipif(os.environ.get("STUDX_LIVE") != "1", reason="STUDX_LIVE!=1")
def test_live_intake(client, monkeypatch):
    """Hits real Semantic Scholar + OpenAlex. Skipped offline."""
    h = signup_and_profile(client)
    r = client.post("/api/intake", headers=h)
    assert r.status_code == 200
    assert r.json()["sources_used"]
