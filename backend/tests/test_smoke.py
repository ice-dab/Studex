from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_search():
    res = client.post("/api/search", json={"query": "machine learning"})
    assert res.status_code == 200
    body = res.json()
    assert body["query"] == "machine learning"
    assert len(body["results"]) == 3
    p = body["results"][0]
    for field in ("id", "title", "authors", "year", "citation_count",
                  "is_retracted", "doi", "source_url", "credibility"):
        assert field in p
    assert "score" in p["credibility"]


def test_search_rejects_empty_query():
    res = client.post("/api/search", json={"query": ""})
    assert res.status_code == 422


def test_credibility_retracted_paper_warns():
    res = client.post("/api/credibility", json={
        "id": "x", "title": "Retracted Paper", "citation_count": 100,
        "is_retracted": True, "year": 2020,
        "doi": "10.1/x", "journal": "J", "publisher": "P", "authors": ["A"],
    })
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
    })
    assert res.status_code == 200
    body = res.json()
    assert body["score"] >= 75
    assert body["citation_band"] == "high"
    assert body["metadata_complete"] is True
    assert body["predatory_flags"] == []


def test_export_md_after_search():
    client.post("/api/search", json={"query": "education ai"})
    res = client.get("/api/export", params={"format": "md"})
    assert res.status_code == 200
    body = res.json()
    assert body["filename"] == "studex-report.md"
    assert "Studex Research Report" in body["content"]
    assert "education ai" in body["content"]


def test_export_unsupported_format():
    client.post("/api/search", json={"query": "x"})
    res = client.get("/api/export", params={"format": "docx"})
    assert res.status_code == 400


def test_export_pdf_stub_501():
    client.post("/api/search", json={"query": "x"})
    res = client.get("/api/export", params={"format": "pdf"})
    assert res.status_code == 501
