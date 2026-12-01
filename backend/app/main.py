from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .credibility import score_paper
from .models import (
    CredibilityResult,
    ExportResponse,
    HealthResponse,
    Paper,
    SearchRequest,
    SearchResponse,
)

app = FastAPI(title="Studex API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # ponytail: lock to Vercel domain before demo
    allow_methods=["*"],
    allow_headers=["*"],
)

# Hardcoded sample papers (no external API calls in the skeleton).
SAMPLE_PAPERS: list[Paper] = [
    Paper(
        id="sample-001",
        title="Deep Learning for Education: A Survey",
        authors=["A. Author", "B. Author"],
        year=2020,
        citation_count=850,
        is_retracted=False,
        doi="10.1000/sample-001",
        source_url="https://doi.org/10.1000/sample-001",
        journal="Journal of Educational Technology",
        publisher="Springer",
    ),
    Paper(
        id="sample-002",
        title="Machine Learning in Education: A Retracted Study",
        authors=["C. Author"],
        year=2023,
        citation_count=12,
        is_retracted=True,
        doi="10.1000/sample-002",
        source_url="https://doi.org/10.1000/sample-002",
        journal=None,
        publisher=None,
    ),
    Paper(
        id="sample-003",
        title="Adaptive Learning Systems Review",
        authors=["D. Author", "E. Author", "F. Author"],
        year=2024,
        citation_count=45,
        is_retracted=False,
        doi=None,
        source_url=None,
        journal=None,
        publisher=None,
    ),
]

# Module-level in-memory store for the last search (PRD: in-memory cache OK).
_last_search: SearchResponse | None = None


@app.get("/api/health")
def health() -> HealthResponse:
    return HealthResponse(status="ok")


@app.post("/api/search")
def search(req: SearchRequest) -> SearchResponse:
    global _last_search
    results = []
    for p in SAMPLE_PAPERS:
        scored = p.model_copy(update={"credibility": score_paper(p)})
        results.append(scored)
    resp = SearchResponse(query=req.query, results=results)
    _last_search = resp
    return resp


@app.post("/api/credibility")
def credibility(paper: Paper) -> CredibilityResult:
    return score_paper(paper)


@app.get("/api/export")
def export(format: str = "md") -> ExportResponse:
    if format == "pdf":
        raise HTTPException(status_code=501, detail="PDF export not implemented yet")
    if format != "md":
        raise HTTPException(status_code=400, detail="format must be 'md' or 'pdf'")
    if _last_search is None:
        raise HTTPException(status_code=404, detail="No search results to export")
    lines = [
        "# Studex Research Report",
        "",
        f"Query: {_last_search.query}",
        "",
    ]
    for p in _last_search.results:
        c = p.credibility
        assert c is not None  # search() always fills it
        lines += [
            f"## {p.title}",
            "",
            f"- Authors: {', '.join(p.authors)}",
            f"- Year: {p.year}",
            f"- Citations: {p.citation_count}",
            f"- DOI: {p.doi or 'N/A'}",
            f"- Credibility score: {c.score}/100 — {c.narrative}",
            "",
        ]
    return ExportResponse(filename="studex-report.md", content="\n".join(lines))
