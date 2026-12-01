from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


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
    source: str = ""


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


# ---- Wave 2 ----


class SignupRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    name: str = ""


class AuthResponse(BaseModel):
    token: str
    user_id: str
    email: str


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class ProfileRequest(BaseModel):
    field: str = Field(default="", max_length=255)
    department: str = Field(default="", max_length=255)
    research_topic: str = Field(default="", max_length=500)
    level: str = Field(default="", max_length=255)
    study_year: str = Field(default="", max_length=255)
    preferred_language: str = "en"
    extra_answers: dict | None = None

    @field_validator("preferred_language")
    @classmethod
    def _lang(cls, v: str) -> str:
        v = v.lower()
        if v not in ("en", "id"):
            raise ValueError("preferred_language must be 'en' or 'id'")
        return v

    @field_validator("extra_answers")
    @classmethod
    def _extra(cls, v: dict | None) -> dict | None:
        if v is None:
            return v
        if len(v) > 10:
            raise ValueError("extra_answers: at most 10 keys")
        if sum(len(str(k)) + len(str(val)) for k, val in v.items()) > 2000:
            raise ValueError("extra_answers: total size exceeds 2000 chars")
        return v


class ProfileResponse(BaseModel):
    user_id: str
    field: str
    department: str
    research_topic: str
    level: str
    study_year: str
    preferred_language: str
    extra_answers: dict | None = None


class TopicOut(BaseModel):
    id: str
    title: str
    purpose: str
    derived_query: str
    status: str
    created_at: str | None = None


class HistoryResponse(BaseModel):
    items: list[TopicOut]
    total: int
    page: int
    size: int
    pages: int


class JournalOut(BaseModel):
    id: str
    title: str
    authors: list[str]
    year: int | None
    citation_count: int
    is_retracted: bool
    doi: str | None
    source: str
    source_url: str | None
    journal: str | None
    credibility_rubric: dict | None
    prisma_stage: str


class PrismaOut(BaseModel):
    stages: list[dict]


class CitationsOut(BaseModel):
    histogram: dict[str, int]


class TopicDetailResponse(BaseModel):
    topic: TopicOut
    journals: list[JournalOut]
    prisma: list[dict]
    citation_stats: dict[str, int] | None
    draft_id: str | None = None


class StartResearchRequest(BaseModel):
    purpose: str = Field(default="", max_length=64)
    title: str = Field(default="", max_length=300)

    @field_validator("purpose")
    @classmethod
    def _purpose(cls, v: str) -> str:
        v = v.strip().lower()
        if v and v not in (
            "assignment", "literature_review", "thesis_chapter", "presentation",
        ):
            raise ValueError(
                "purpose must be one of assignment|literature_review|thesis_chapter|presentation"
            )
        return v


class StartResearchResponse(BaseModel):
    id: str
    purpose: str
    purpose_options: list[str]


class IntakeResponse(BaseModel):
    derived_query: str
    sources_used: list[str]
    papers: list[Paper]
    errors: list[str] = []


class SummaryResponse(BaseModel):
    topic_id: str
    summary: str | None = None
    reason: str | None = None
    claims: list[dict] = []


class DraftCreateRequest(BaseModel):
    style: str = "ieee"

    @field_validator("style")
    @classmethod
    def _style(cls, v: str) -> str:
        v = v.lower()
        if v not in ("ieee", "apa"):
            raise ValueError("style must be ieee or apa")
        return v


class DraftPatchRequest(BaseModel):
    sections: dict[str, str] | None = None
    style: str | None = None

    @field_validator("style")
    @classmethod
    def _style(cls, v: str | None) -> str | None:
        if v is None:
            return v
        v = v.lower()
        if v not in ("ieee", "apa"):
            raise ValueError("style must be ieee or apa")
        return v


class DraftResponse(BaseModel):
    id: str
    topic_id: str
    style: str
    sections: dict
    citations: list[str]
    created_at: str | None = None
    updated_at: str | None = None
