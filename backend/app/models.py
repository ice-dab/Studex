from __future__ import annotations

from pydantic import BaseModel, Field


class CredibilityResult(BaseModel):
    score: int = Field(ge=0, le=100)
    citation_band: str  # "low" | "medium" | "high"
    retracted: bool
    predatory_flags: list[str]
    metadata_complete: bool
    reasons: list[str]
    narrative: str


class Paper(BaseModel):
    id: str
    title: str
    authors: list[str] = []
    year: int | None = None
    citation_count: int = 0
    is_retracted: bool = False
    doi: str | None = None
    source_url: str | None = None
    journal: str | None = None
    publisher: str | None = None
    credibility: CredibilityResult | None = None


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=500)


class SearchResponse(BaseModel):
    query: str
    results: list[Paper]


class CredibilityRequest(Paper):
    pass


class HealthResponse(BaseModel):
    status: str


class ExportResponse(BaseModel):
    filename: str
    content: str
