from __future__ import annotations

import re

from pydantic import BaseModel, Field, field_validator

from .no_nul import NoNulModel  # QA-022: semua request model cek NUL


class CredibilityResult(BaseModel):
    score: int = Field(ge=0, le=100)
    citation_band: str  # "low" | "medium" | "high"
    retracted: bool
    predatory_flags: list[str]
    metadata_complete: bool
    reasons: list[str]
    narrative: str
    # M8b B4: tier SATU sumber kebenaran = scoring.tier_of (High>=75,
    # Medium 50-74, Low<50), dihitung server. FE dilarang menderivasi tier
    # dari citation_band (bug '85 (LOW)': band sitasi = "low" bukan tier).
    tier: str = Field(default="Low")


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
    # W13 F2/F3: discovery + explainable-scoring fields (backward compatible).
    doc_type: str | None = None  # article|review|conference|preprint|other
    language: str | None = None
    oa_url: str | None = None
    fwci: float | None = None  # OpenAlex field-weighted citation impact
    has_abstract: bool = False
    is_doaj: bool = False
    venue_h_index: int | None = None
    venue_citedness: float | None = None  # OpenAlex 2yr_mean_citedness
    expression_of_concern: bool = False
    # W13 F3: explainable score v2 (new shape, old CredibilityResult retained).
    score_v2: dict | None = None
    # W14 F5: abstract text (metadata from the source API; never paywall scrape)
    abstract: str | None = None
    # M8b B4: relevansi query-vs-paper (terpisah dari kredibilitas) 0-100.
    relevance: int | None = None
    matched_terms: list[str] = []  # konsep query yang tercakup judul/abstrak
    # M8b B7: terjemahan judul/abstrak paper non-EN (fallback jujur tanpa LLM).
    translated_title: dict | None = None
    translated_abstract: dict | None = None


class ScoreBreakdownComponent(BaseModel):
    name: str
    weight: int
    points: int  # 0-100 component score (pre-weight)
    reasons: list[str]


class CredibilityResultV2(BaseModel):
    score: int = Field(ge=0, le=100)
    tier: str  # High|Medium|Low
    badges: list[str] = []
    hidden: bool = False
    breakdown: list[ScoreBreakdownComponent]
    weights: dict[str, int] = {}


class SearchRequest(NoNulModel):
    query: str = Field(min_length=1, max_length=500)
    # S1 B2-BE: limit hasil (default 25, maks 100) — validasi BE.
    limit: int = Field(default=25, ge=1, le=100)


class SearchResponse(BaseModel):
    query: str
    # S1 B1: teks EN hasil translate (None bila tidak/fallback) + bahasa
    # asli query — FE menampilkan chip "Dicari sebagai".
    translated_query: str | None = None
    detected_language: str | None = None
    results: list[Paper]
    # M8b B4: sumber gagal/terdegradasi — FE menampilkan 'sumber X tidak
    # tersedia', BUKAN fallback sampah.
    source_errors: list[dict[str, str]] = []
    queries: list[str] = []


class CredibilityRequest(Paper):
    # W13 F3: optional user weight sliders + recency preference (validated).
    weights: dict[str, int] | None = None
    recency_preference: str = "neutral"

    @field_validator("weights")
    @classmethod
    def _weights(cls, v: dict | None) -> dict | None:
        if v is None:
            return v
        from .scoring import normalize_weights

        try:
            normalize_weights(v)
        except ValueError as e:
            raise ValueError(str(e))
        return v

    @field_validator("recency_preference")
    @classmethod
    def _recency(cls, v: str) -> str:
        v = (v or "neutral").strip().lower()
        if v not in ("recent", "older", "neutral"):
            raise ValueError("recency_preference must be recent, older or neutral")
        return v


class HealthResponse(BaseModel):
    status: str


class ExportResponse(BaseModel):
    filename: str
    content: str


# ---- Wave 2 ----


class SignupRequest(NoNulModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    name: str = ""


class AuthResponse(BaseModel):
    token: str
    user_id: str
    email: str


class LoginRequest(NoNulModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class ProfileRequest(NoNulModel):
    field: str = Field(default="", max_length=255)
    department: str = Field(default="", max_length=255)
    research_topic: str = Field(default="", max_length=500)
    level: str = Field(default="", max_length=255)
    study_year: str = Field(default="", max_length=255)
    preferred_language: str = "en"
    extra_answers: dict | None = None
    # S1b #6: nickname kanonik di users; mirror hanya bila dikirim klien.
    nickname: str | None = Field(default=None, max_length=60)
    use_nickname: bool | None = None

    @field_validator("nickname")
    @classmethod
    def _nickname_clean(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = re.sub(r"[\x00-\x1f\x7f]", "", v).strip()
        return v or None

    @field_validator("preferred_language")
    @classmethod
    def _lang(cls, v: str) -> str:
        v = v.lower()
        # s2ui5: demo EN+BM — "id" keluar dari locale produk (hackathon terms 9.3).
        # Data lama "id" tetap aman: kolom string, GET profile read polos tanpa validator.
        if v not in ("en", "ms"):
            raise ValueError("preferred_language must be 'en' or 'ms'")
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
    # S1b #6: dari baris User (use_nickname None -> True di main.get_profile)
    nickname: str | None = None
    use_nickname: bool = True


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
    # W13 F3: explainable score persistence
    score_breakdown: dict | None = None
    score_tier: str | None = None
    hidden: bool = False
    # W13 F2: discovery fields
    doc_type: str | None = None
    language: str | None = None
    oa_url: str | None = None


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


class StartResearchRequest(NoNulModel):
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


class DraftCreateRequest(NoNulModel):
    style: str = "ieee"

    @field_validator("style")
    @classmethod
    def _style(cls, v: str) -> str:
        v = v.lower()
        if v not in ("ieee", "apa"):
            raise ValueError("style must be ieee or apa")
        return v


class DraftPatchRequest(NoNulModel):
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


# ---- Wave 4 (PRD v3 §5.2) ----


class FileOut(BaseModel):
    id: str
    name: str
    kind: str
    size_bytes: int
    source: str
    paper_id: str | None = None
    created_at: str | None = None


class FilesListResponse(BaseModel):
    files: list[FileOut]


class UploadResponse(BaseModel):
    file_id: str
    kind: str


class ToolFileResponse(BaseModel):
    file_id: str
    download_url: str


class CompressResponse(ToolFileResponse):
    before_bytes: int
    after_bytes: int


class ConvertResponse(BaseModel):
    target: str
    file_id: str | None = None
    download_url: str | None = None
    file_ids: list[str] = []  # images -> per-page PNGs


class MergeRequest(NoNulModel):
    file_ids: list[str] = Field(min_length=2, max_length=20)


class SplitRequest(NoNulModel):
    file_id: str
    pages: str = Field(min_length=1, max_length=500)


class CompressRequest(NoNulModel):
    file_id: str
    level: str = "standard"

    @field_validator("level")
    @classmethod
    def _level(cls, v: str) -> str:
        v = v.strip().lower()
        if v not in ("light", "standard", "strong"):
            raise ValueError("level must be light, standard or strong")
        return v


class ConvertRequest(NoNulModel):
    file_id: str
    target: str

    @field_validator("target")
    @classmethod
    def _target(cls, v: str) -> str:
        v = v.strip().lower()
        if v not in ("docx", "txt", "images", "pdf", "md", "html"):
            raise ValueError("target must be docx, txt, images, pdf, md or html")
        return v


class ChatPdfRequest(NoNulModel):
    question: str = Field(min_length=1, max_length=2000)
    action: str | None = None  # "eli5" or None
    page: int | None = Field(default=None, ge=1)

    @field_validator("action")
    @classmethod
    def _action(cls, v: str | None) -> str | None:
        if v is None:
            return v
        v = v.strip().lower()
        if v not in ("eli5",):
            raise ValueError("action must be eli5")
        return v


class Citation(BaseModel):
    page: int
    text: str


class ChatPdfResponse(BaseModel):
    answer: str
    citations: list[Citation]


class TranslateRequest(NoNulModel):
    direction: str
    page: int | None = Field(default=None, ge=1)

    @field_validator("direction")
    @classmethod
    def _dir(cls, v: str) -> str:
        v = v.strip().lower()
        if v not in ("en_id", "id_en"):
            raise ValueError("direction must be en_id or id_en")
        return v


class TranslateResponse(BaseModel):
    translation: str


class TranscribeResponse(BaseModel):
    """202 job-queue contract: transcription runs in background."""
    job_id: str


class SttJobResponse(BaseModel):
    job_id: str
    status: str  # queued|processing|done|failed
    progress: int = 0
    eta_seconds: int | None = None
    transcript_id: str | None = None
    segments: list[dict] | None = None
    error: str | None = None  # not configured|failed|too long


class SummarizeRequest(NoNulModel):
    actions: list[str] = Field(min_length=1, max_length=2)

    @field_validator("actions")
    @classmethod
    def _actions(cls, v: list[str]) -> list[str]:
        bad = {a.strip().lower() for a in v} - {"executive_summary", "key_quotes"}
        if bad:
            raise ValueError(f"unknown actions: {sorted(bad)}")
        return [a.strip().lower() for a in v]


class SummarizeResponse(BaseModel):
    summary: str | None = None
    key_quotes: list[str] = []


class MediaExportRequest(NoNulModel):
    format: str = "docx"

    @field_validator("format")
    @classmethod
    def _format(cls, v: str) -> str:
        v = v.strip().lower()
        if v not in ("docx", "txt"):
            raise ValueError("format must be docx or txt")
        return v


class MatrixRequest(NoNulModel):
    topic_id: str = Field(min_length=1, max_length=64)
    refresh: bool = False


class MatrixRow(BaseModel):
    paper_id: str
    title: str
    authors: list[str] = []
    badge: str
    methodology: str
    sample: str
    key_findings: str
    research_gap: str


class MatrixResponse(BaseModel):
    rows: list[MatrixRow]
    row_source: str


class CleanupResponse(BaseModel):
    deleted: int
    ttl_hours: float


class SavePaperRequest(NoNulModel):
    paper_id: str = Field(min_length=1, max_length=64)


class SavePaperResponse(BaseModel):
    file_id: str
    kind: str
    note: str | None = None


# ---- Wave 5 F4: research assistant ----


class AskRequest(NoNulModel):
    file_id: str = Field(min_length=1, max_length=64)
    question: str = Field(min_length=1, max_length=2000)


class AskResultCitation(BaseModel):
    page: int
    snippet: str
    segment_index: int


class AskSearchResult(BaseModel):
    # M2: hasil literature search di 0-dokumen — sumber publik, BUKAN
    # dokumen milik user (file_id/file_name selalu None di jalur search).
    title: str | None = None
    doi: str | None = None
    year: int | None = None
    authors: list[str] = []
    venue: str | None = None
    url: str | None = None
    abstract: str | None = None
    citation_count: int | None = None
    source: str | None = None
    credibility: dict | None = None
    file_id: str | None = None
    file_name: str | None = None


class AskResponse(BaseModel):
    answer: str
    mode: str  # "ilmu" | "extractive" | "general" (M2 additive)
    citations: list[AskResultCitation]
    # M2 additive — klien lama tidak membaca ini, tetap kompatibel:
    grounded: bool = True  # mode="general" -> selalu false
    degraded_reason: str | None = None  # null | "llm_unavailable" | "llm_timeout"
    search_results: list[AskSearchResult] = []  # hanya jalur 0-dokumen


# ---- Wave 6: rule-based research advisor ----


class AdvisorRequest(NoNulModel):
    file_id: str = Field(min_length=1, max_length=64)


class AdvisorCitation(BaseModel):
    source: str  # corpus chapter filename stem, or "document"
    slide: int


class AdvisorResultCriterion(BaseModel):
    criterion: str
    present: bool
    score: int  # 0 | 1
    quote: str | None = None  # evidence from the user's document
    document_citation: AdvisorCitation | None = None
    corpus_citations: list[AdvisorCitation] = []
    guidance: str


class AdvisorResponse(BaseModel):
    mode: str  # always "rule-based advisor"
    criteria: list[AdvisorResultCriterion]
    total_score: int
