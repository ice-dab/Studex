from fastapi.testclient import TestClient

from app.db import init_db
from app.main import app

init_db()  # ensure tables exist outside app lifespan (plain TestClient)
client = TestClient(app)


def _auth_header() -> dict[str, str]:
    """Wave-2: /api/* (except health) now requires a bearer token."""
    import uuid

    email = f"smoke-{uuid.uuid4().hex}@example.com"
    r = client.post("/api/auth/signup", json={"email": email, "password": "password123"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


class _LazyAuth(dict):
    """RUN_ID=859b64a3: xdist — token dibuat saat test PERTAMA, bukan import.

    Collection test_smoke jalan sebelum fixture reload-chain file lain di
    worker sama menukar SessionLocal ke tmp DB; signup saat import menulis
    token ke DB lama -> 401 untuk semua test (laten, terlihat saat jumlah
    tes bergeser). Autouse fixture mengisi token saat test pertama berjalan
    (DB aktif saat itu), semua test file ini memakai AUTH yang sama.
    """

    def __getitem__(self, key):
        if key == "Authorization" and "Authorization" not in self:
            self.update(_auth_header())
        return super().__getitem__(key)


AUTH = _LazyAuth()

# Offline mock for guided retrieval (wave-2 /api/search now hits real sources).
import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _fill_auth():
    """RUN_ID=859b64a3: isi token sebelum test pertama (DB aktif saat itu)."""
    if "Authorization" not in AUTH:
        AUTH.update(_auth_header())


@pytest.fixture(autouse=True)
def _mock_sources(monkeypatch):
    import app.sources as src

    async def fake(query, limit, language=None):
        return [
            src.Paper(id="sample-001", title="Deep Learning for Education: A Survey",
                      authors=["A. Author", "B. Author"], year=2020, citation_count=850,
                      doi="10.1000/sample-001", source_url="https://doi.org/10.1000/sample-001",
                      journal="Journal of Educational Technology", publisher="Springer"),
            src.Paper(id="sample-002", title="Machine Learning in Education: A Retracted Study",
                      authors=["C. Author"], year=2023, citation_count=12, is_retracted=True,
                      doi="10.1000/sample-002", source_url="https://doi.org/10.1000/sample-002"),
            src.Paper(id="sample-003", title="Adaptive Learning Systems Review",
                      authors=["D. Author", "E. Author", "F. Author"], year=2024,
                      citation_count=45),
        ]

    async def fake_guided(profile, limit=20):
        papers = await fake("", limit)
        return {"query": "machine learning", "papers": papers,
                "sources_used": ["semantic_scholar"], "errors": [], "duplicates_removed": 0}

    monkeypatch.setattr(src, "_fetch_semantic_scholar", fake)
    monkeypatch.setattr(src, "_fetch_openalex", fake)
    monkeypatch.setattr(src, "_get_cache", lambda key: None)
    monkeypatch.setattr(src, "guided_fetch", fake_guided)


def test_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_search():
    client.post("/api/profile", json={
        "field": "CS", "research_topic": "machine learning", "level": "undergraduate",
    }, headers=AUTH)
    res = client.post("/api/search", json={"query": "machine learning"}, headers=AUTH)
    assert res.status_code == 200
    body = res.json()
    assert body["query"] == "machine learning"
    p = body["results"][0]
    for field in ("id", "title", "authors", "year", "citation_count",
                  "is_retracted", "doi", "source_url", "credibility"):
        assert field in p
    assert "score" in p["credibility"]


def test_search_rejects_empty_query():
    res = client.post("/api/search", json={"query": ""}, headers=AUTH)
    assert res.status_code == 422


def test_credibility_retracted_paper_warns():
    res = client.post("/api/credibility", json={
        "id": "x", "title": "Retracted Paper", "citation_count": 100,
        "is_retracted": True, "year": 2020,
        "doi": "10.1/x", "journal": "J", "publisher": "P", "authors": ["A"],
    }, headers=AUTH)
    assert res.status_code == 200
    body = res.json()
    assert body["retracted"] is True
    assert body["score"] < 75
    assert any("RETRACTED" in r for r in body["reasons"])


def test_credibility_strong_paper_scores_high():
    res = client.post("/api/credibility", json={
        "id": "y", "title": "Strong Paper", "citation_count": 400,
        "is_retracted": False, "year": 2022,
        "doi": "10.1/y", "journal": "Good Journal", "publisher": "Publisher",
        "authors": ["A", "B"],
    }, headers=AUTH)
    assert res.status_code == 200
    body = res.json()
    assert body["score"] >= 75
    assert body["citation_band"] == "high"
    assert body["metadata_complete"] is True
    assert body["predatory_flags"] == []


def test_export_md_after_search():
    # /api/export now exports the latest research topic; create one.
    client.post("/api/profile", json={
        "field": "CS", "research_topic": "education ai", "level": "undergraduate",
    }, headers=AUTH)
    r = client.post("/api/research/start", json={"purpose": "assignment"}, headers=AUTH)
    assert r.status_code == 201, r.text
    tid = r.json()["id"]
    r = client.post(f"/api/research/{tid}/run", headers=AUTH)
    assert r.status_code == 200, r.text
    res = client.get("/api/export", params={"format": "md"}, headers=AUTH)
    assert res.status_code == 200
    body = res.json()
    assert body["filename"] == "studex-report.md"
    assert "Studex Research Report" in body["content"]


def test_export_unsupported_format():
    res = client.get("/api/export", params={"format": "docx"}, headers=AUTH)
    assert res.status_code == 400


def test_export_pdf_stub_501():
    res = client.get("/api/export", params={"format": "pdf"}, headers=AUTH)
    assert res.status_code == 501
