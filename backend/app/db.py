"""SQLAlchemy models for Wave 2 (PRD v2 §6).

SQLite for local dev; JSON columns (SQLite JSON1 via SQLAlchemy JSON type).
DATABASE_URL env overrides, defaults to sqlite file backend/studex.db.
"""
from __future__ import annotations

import os
import uuid
from datetime import date, datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    inspect as sa_inspect,
    text as sa_text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

DEFAULT_DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studex.db")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return uuid.uuid4().hex


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), default="")
    password_hash: Mapped[str] = mapped_column(String(512), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    # W17: profil personalisasi (semua nullable; umur dihitung, tidak disimpan)
    display_name: Mapped[str | None] = mapped_column(String(60), nullable=True)
    birth_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    education_level: Mapped[str | None] = mapped_column(String(80), nullable=True)
    field_of_study: Mapped[str | None] = mapped_column(String(80), nullable=True)
    avatar_path: Mapped[str | None] = mapped_column(String(512), nullable=True)  # nama file server uuid.ext
    avatar_mime: Mapped[str | None] = mapped_column(String(32), nullable=True)
    onboarding_done: Mapped[bool | None] = mapped_column(Boolean, nullable=True)  # None = belum
    personalize_ai: Mapped[bool | None] = mapped_column(Boolean, nullable=True)  # opt-in
    # S1b #6: nickname kanonik di users (nullable; use None = True)
    nickname: Mapped[str | None] = mapped_column(String(60), nullable=True)
    use_nickname: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    # W1 Neon Auth: identitas Neon (sub claim); nullable, unik via partial index
    neon_user_id: Mapped[str | None] = mapped_column(String(64), nullable=True)

    profile: Mapped["Profile | None"] = relationship(back_populates="user", uselist=False)
    topics: Mapped[list["ResearchTopic"]] = relationship(back_populates="user")


class Session(Base):
    """Server-side session store: sha256(token) -> user_id (raw token never stored)."""

    __tablename__ = "sessions"

    token: Mapped[str] = mapped_column(String(64), primary_key=True)  # sha256 hex digest
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Profile(Base):
    __tablename__ = "profiles"
    __table_args__ = (UniqueConstraint("user_id", name="uq_profiles_user"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    field: Mapped[str] = mapped_column(String(255), default="")
    department: Mapped[str] = mapped_column(String(255), default="")
    research_topic: Mapped[str] = mapped_column(Text, default="")
    level: Mapped[str] = mapped_column(String(32), default="")
    study_year: Mapped[str] = mapped_column(String(32), default="")
    preferred_language: Mapped[str] = mapped_column(String(8), default="en")
    extra_answers: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    user: Mapped[User] = relationship(back_populates="profile")


class ResearchTopic(Base):
    __tablename__ = "research_topics"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(Text, default="")
    purpose: Mapped[str] = mapped_column(String(64), default="")
    derived_query: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="created")  # created|completed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    user: Mapped[User] = relationship(back_populates="topics")
    journals: Mapped[list["TopicJournal"]] = relationship(back_populates="topic", cascade="all, delete-orphan")
    prisma_stages: Mapped[list["PrismaStage"]] = relationship(back_populates="topic", cascade="all, delete-orphan")
    citation_stats: Mapped["CitationStat | None"] = relationship(back_populates="topic", uselist=False, cascade="all, delete-orphan")
    draft: Mapped["PaperDraft | None"] = relationship(back_populates="topic", uselist=False, cascade="all, delete-orphan")


class TopicJournal(Base):
    __tablename__ = "topic_journals"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    topic_id: Mapped[str] = mapped_column(String(32), ForeignKey("research_topics.id"), index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    authors: Mapped[list] = mapped_column(JSON, default=list)  # text[]
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    citation_count: Mapped[int] = mapped_column(Integer, default=0)
    is_retracted: Mapped[bool] = mapped_column(Boolean, default=False)
    doi: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(32), default="")  # semantic_scholar|openalex
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    journal: Mapped[str | None] = mapped_column(Text, nullable=True)
    publisher: Mapped[str | None] = mapped_column(Text, nullable=True)
    credibility_rubric: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    prisma_stage: Mapped[str] = mapped_column(String(32), default="identified")
    # W13 F3: explainable score v2 persistence (nullable, backward compatible)
    score_breakdown: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    score_tier: Mapped[str | None] = mapped_column(String(16), nullable=True)
    # W13 F2: discovery fields (nullable, no default — old rows stay valid)
    doc_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    language: Mapped[str | None] = mapped_column(String(16), nullable=True)
    oa_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    # W14 F5: abstract text (sources fetch it; never scraped from paywalls)
    abstract: Mapped[str | None] = mapped_column(Text, nullable=True)

    topic: Mapped[ResearchTopic] = relationship(back_populates="journals")


class PrismaStage(Base):
    __tablename__ = "prisma_stages"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    topic_id: Mapped[str] = mapped_column(String(32), ForeignKey("research_topics.id"), index=True)
    stage: Mapped[str] = mapped_column(String(32), nullable=False)  # identified|duplicates_removed|screened|eligible|included
    count: Mapped[int] = mapped_column(Integer, nullable=False)
    exclude_reasons: Mapped[list] = mapped_column(JSON, default=list)

    topic: Mapped[ResearchTopic] = relationship(back_populates="prisma_stages")


class CitationStat(Base):
    __tablename__ = "citation_stats"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    topic_id: Mapped[str] = mapped_column(String(32), ForeignKey("research_topics.id"), index=True)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)  # null = total row
    paper_count: Mapped[int] = mapped_column(Integer, default=0)
    histogram: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # {year: count} for chart

    topic: Mapped[ResearchTopic] = relationship(back_populates="citation_stats")


class PaperDraft(Base):
    __tablename__ = "paper_drafts"
    __table_args__ = (UniqueConstraint("topic_id", name="uq_paper_drafts_topic"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    topic_id: Mapped[str] = mapped_column(String(32), ForeignKey("research_topics.id"), index=True)
    style: Mapped[str] = mapped_column(String(8), default="ieee")  # ieee|apa
    sections: Mapped[dict] = mapped_column(JSON, default=dict)
    citations: Mapped[list] = mapped_column(JSON, default=list)  # topic_journal ids (credibility-passed)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    topic: Mapped[ResearchTopic] = relationship(back_populates="draft")


# ---- Wave 4 (PRD v3 §6) ----


class WorkspaceFile(Base):
    """User workspace file on server disk. kind: pdf|docx|txt|image|media;
    source: upload|generated|search_saved; paper_id links saved papers to topic_journals."""

    __tablename__ = "workspace_files"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(Text, default="")
    kind: Mapped[str] = mapped_column(String(16), default="txt")
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    storage_path: Mapped[str] = mapped_column(Text, default="")
    source: Mapped[str] = mapped_column(String(32), default="upload")
    paper_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    # Wave 10: paper source metadata (konvergensi literature -> workspace).
    paper_title: Mapped[str | None] = mapped_column(Text, nullable=True)
    paper_authors: Mapped[str | None] = mapped_column(Text, nullable=True)
    paper_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    paper_venue: Mapped[str | None] = mapped_column(Text, nullable=True)
    paper_url: Mapped[str | None] = mapped_column(Text, nullable=True)  # metadata only, NEVER fetched (R16)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class PdfToolJob(Base):
    """Audit trail for PDF Studio operations (merge/split/compress/convert)."""

    __tablename__ = "pdf_tool_jobs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    operation: Mapped[str] = mapped_column(String(32), default="")
    input_file_ids: Mapped[list] = mapped_column(JSON, default=list)
    output_file_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    params: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="done")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class Transcript(Base):
    """Media transcript: segments [{start,end,text,speaker}]; summary/key_quotes
    filled by the summarize endpoint."""

    __tablename__ = "transcripts"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    file_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    segments: Mapped[list] = mapped_column(JSON, default=list)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    key_quotes: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class SttJob(Base):
    """BUG3 lanjutan: background STT job. status: queued|processing|done|failed.

    Satu job sekali jalan (dipilih worker dari DB, di-claim atomik via status).
    progress 0..100, eta_seconds sisa estimasi; restart service ->
    'processing' tanpa worker hidup kembali ke 'queued' (atau 'failed' bila
    file asli sudah tidak ada).
    """

    __tablename__ = "stt_jobs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    file_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="queued", index=True)
    progress: Mapped[int] = mapped_column(Integer, default=0)
    eta_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    transcript_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    error: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class LiteratureMatrix(Base):
    """Cached literature matrix rows per topic. row_source: llm|cache|mock."""

    __tablename__ = "literature_matrices"
    __table_args__ = (UniqueConstraint("topic_id", name="uq_literature_matrices_topic"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    topic_id: Mapped[str] = mapped_column(String(32), ForeignKey("research_topics.id"), index=True)
    rows: Mapped[list] = mapped_column(JSON, default=list)
    row_source: Mapped[str] = mapped_column(String(16), default="llm")
    paper_sig: Mapped[str] = mapped_column(Text, default="")  # cache key: included paper ids
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# ---- Wave 7: workspace -> project hierarchy + persisted ask ----


class Workspace(Base):
    __tablename__ = "workspaces"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(Text, default="")
    type: Mapped[str | None] = mapped_column(Text, nullable=True)  # W9-B1 eyebrow kartu: "Thesis"|"Coursework"|...
    # W11: field modal "New workspace" (docs/MODAL-NEW-WORKSPACE-SPEC.md)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    output_language: Mapped[str | None] = mapped_column(String(8), nullable=True)  # en|ms
    citation_style: Mapped[str | None] = mapped_column(String(16), nullable=True)  # apa7|mla9|...
    # W20: konteks AI + recency (nullable, additive — db.py _COLUMN_ADDITIONS)
    level: Mapped[str | None] = mapped_column(String(32), nullable=True)  # undergraduate|masters|phd|other
    field_of_study: Mapped[str | None] = mapped_column(String(80), nullable=True)
    last_opened_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    workspace_id: Mapped[str] = mapped_column(String(32), ForeignKey("workspaces.id"), index=True)
    name: Mapped[str] = mapped_column(Text, default="")
    purpose: Mapped[str | None] = mapped_column(Text, nullable=True)  # W9-B1 satu baris kenapa proyek ada
    status: Mapped[str | None] = mapped_column(String(32), nullable=True)  # W9-B1 verified|completed|in_review|needs_check|draft
    last_opened_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)  # W9-B1 sort Recent research
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class Document(Base):
    """Link (not copy): a workspace_file attached to a project. One file may
    appear in several projects; retrieval dedupes per file_id."""

    __tablename__ = "documents"
    __table_args__ = (UniqueConstraint("file_id", "project_id", name="uq_documents_file_project"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    file_id: Mapped[str] = mapped_column(String(32), ForeignKey("workspace_files.id"), index=True)
    project_id: Mapped[str] = mapped_column(String(32), ForeignKey("projects.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class WorkspacePaper(Base):
    """W15: link (not copy) a user's Library file to one workspace. Library
    stays user-level; this only scopes the view. Additive table (create_all)."""

    __tablename__ = "workspace_papers"
    __table_args__ = (UniqueConstraint("workspace_id", "file_id", name="uq_workspace_papers_ws_file"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    workspace_id: Mapped[str] = mapped_column(String(32), ForeignKey("workspaces.id"), index=True)
    file_id: Mapped[str] = mapped_column(String(32), ForeignKey("workspace_files.id"), index=True)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class AskSession(Base):
    """Persisted Q&A thread. scope_type: 'workspace'|'project'; scope_id =
    workspace or project id (must match the ask endpoint's scope).
    M8: title 'General' = session default workspace-level (auto-create);
    position = urutan sesi per scope mulai 1 (numbering M8)."""

    __tablename__ = "ask_sessions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    scope_type: Mapped[str] = mapped_column(String(16), default="workspace")
    scope_id: Mapped[str] = mapped_column(String(32), index=True)
    title: Mapped[str] = mapped_column(Text, default="")
    # M8 (RUN_ID=71672d6c): urutan tampil mulai 1 per (scope_type, scope_id).
    position: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class AskResult(Base):
    __tablename__ = "ask_results"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    session_id: Mapped[str] = mapped_column(String(32), ForeignKey("ask_sessions.id"), index=True)
    question: Mapped[str] = mapped_column(Text, default="")
    answer: Mapped[str] = mapped_column(Text, default="")
    mode: Mapped[str] = mapped_column(String(16), default="extractive")
    citations: Mapped[list] = mapped_column(JSON, default=list)
    # s2ui12 (RUN_ID=s2ui12-20261207-owl): papers dari jalur literature/
    # general-no-chunks dipersist — dulu hilang setelah POST (BUG 1: GET
    # session detail hanya teks "Ditemukan N paper..."). JSON nullable di DB
    # lama; default list di sisi app.
    search_results: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class PaperAICache(Base):
    """W14 F5: cached per-paper AI analysis (library = a workspace_file row
    with source='search_saved'). key = paper_file_id; refreshed only on
    demand. payload JSON always carries mode ('ilmu'|'extractive')."""

    __tablename__ = "paper_ai_cache"

    paper_file_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(32), ForeignKey("workspaces.id"), index=True)
    mode: Mapped[str] = mapped_column(String(16), default="extractive")
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class DOIRefCheck(Base):
    """W14 F7: reference existence check (Crossref), cached per DOI+style."""

    __tablename__ = "doi_ref_checks"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    doi: Mapped[str] = mapped_column(String(512), index=True, nullable=False)
    exists: Mapped[bool] = mapped_column(Boolean, default=False)
    title: Mapped[str | None] = mapped_column(Text, nullable=True)  # real title from Crossref
    status: Mapped[str] = mapped_column(String(16), default="unknown")  # verified|missing|error
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# ---- W19: Autopilot per project (run/event/artifact/draft_version/brief/source) ----


class ProjectBrief(Base):
    """W19: brief per project — single source of instructions for autopilot.
    Auto-filled from the workspace (W20 answers) when absent; editable via API."""

    __tablename__ = "project_briefs"
    __table_args__ = (UniqueConstraint("project_id", name="uq_project_briefs_project"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(String(32), ForeignKey("projects.id"), index=True)
    topic: Mapped[str] = mapped_column(Text, default="")
    assignment_type: Mapped[str] = mapped_column(String(32), default="")
    level: Mapped[str] = mapped_column(String(32), default="")
    language: Mapped[str] = mapped_column(String(8), default="")
    citation_style: Mapped[str] = mapped_column(String(16), default="")
    target_length: Mapped[int | None] = mapped_column(Integer, nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class AutopilotRun(Base):
    """W19: one autopilot run. status: queued|running|paused|completed|failed|stopped.

    state = persisted worker scratch (JSON) so a restarted worker resumes from
    the last completed stage — never from memory, never from the filesystem.
    """

    __tablename__ = "autopilot_runs"
    __table_args__ = (
        UniqueConstraint("project_id", "idempotency_key", name="uq_autopilot_runs_proj_idem"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(String(32), ForeignKey("projects.id"), index=True)
    workspace_id: Mapped[str] = mapped_column(String(32), ForeignKey("workspaces.id"), index=True)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(16), default="queued", index=True)
    mode: Mapped[str] = mapped_column(String(16), default="extractive")  # ai|extractive
    brief_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)
    current_stage: Mapped[str | None] = mapped_column(String(32), nullable=True)
    state: Mapped[dict] = mapped_column(JSON, default=dict)
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RunEvent(Base):
    """W19: append-only, immutable run event log. seq monotonic per run
    (unique with run_id). Never updated or deleted."""

    __tablename__ = "run_events"
    __table_args__ = (UniqueConstraint("run_id", "seq", name="uq_run_events_run_seq"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    run_id: Mapped[str] = mapped_column(String(32), ForeignKey("autopilot_runs.id"), index=True)
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    activity_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    type: Mapped[str] = mapped_column(String(40), nullable=False)
    stage: Mapped[str | None] = mapped_column(String(32), nullable=True)
    payload: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class Artifact(Base):
    """W19: run output. Content lives in the DB (LargeBinary) — W19 state must
    survive process restarts without the local filesystem; export bytes are
    rendered in memory and streamed from here."""

    __tablename__ = "artifacts"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    run_id: Mapped[str] = mapped_column(String(32), ForeignKey("autopilot_runs.id"), index=True)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)  # draft_md|draft_docx|draft_pdf|sources_csv|disclosure_md
    name: Mapped[str] = mapped_column(String(255), default="")
    mime: Mapped[str] = mapped_column(String(64), default="")
    content: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class DraftVersion(Base):
    """W19: immutable version history per project. label: ai_draft|after_revision|user_edit.
    Autopilot never deletes or mutates old versions — it only appends."""

    __tablename__ = "draft_versions"
    __table_args__ = (UniqueConstraint("project_id", "version", name="uq_draft_versions_project_version"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(String(32), ForeignKey("projects.id"), index=True)
    # QA-019: index pendukung FK + ON DELETE SET NULL (riwayat draft tetap saat run dihapus)
    run_id: Mapped[str | None] = mapped_column(String(32), ForeignKey("autopilot_runs.id", ondelete="SET NULL"), nullable=True, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    label: Mapped[str] = mapped_column(String(16), default="ai_draft")
    content: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class ProjectSource(Base):
    """W19: sources used by a project (autopilot-selected or manually added).
    credibility + score_explain (weighted signals + plain-language explanation)
    always travel together — never a score without its explanation."""

    __tablename__ = "project_sources"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(String(32), ForeignKey("projects.id"), index=True)
    # QA-019: index pendukung FK + ON DELETE SET NULL (sumber proyek tetap saat run dihapus)
    run_id: Mapped[str | None] = mapped_column(String(32), ForeignKey("autopilot_runs.id", ondelete="SET NULL"), nullable=True, index=True)
    origin: Mapped[str] = mapped_column(String(32), default="manual")  # openalex|crossref|semantic_scholar|core|manual
    title: Mapped[str] = mapped_column(Text, default="")
    authors: Mapped[list] = mapped_column(JSON, default=list)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    doi: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    journal: Mapped[str | None] = mapped_column(Text, nullable=True)
    abstract: Mapped[str | None] = mapped_column(Text, nullable=True)
    credibility: Mapped[int] = mapped_column(Integer, default=0)
    score_explain: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # M8b B7: label bahasa asli + terjemahan judul/abstrak (fallback jujur)
    language: Mapped[str | None] = mapped_column(String(16), nullable=True)
    translated_title: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    translated_abstract: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # M8b (RUN_ID=6f9b461d): poin 14 Sources panel — citation_count + tier
    # server-side, relevance terpisah, ringkasan on-demand (cache).
    citation_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    relevance: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # s2ui7 (RUN_ID=s2ui7-20261207-owl): indikator indexing venue — copy dari
    # Paper saat save. Nullable; baris lama tanpa data = venue tidak terindeks.
    is_doaj: Mapped[bool] = mapped_column(Boolean, nullable=True, default=False)
    venue_h_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class SourceSummary(Base):
    """M8b poin 14: cache ringkasan on-demand per source (LLM ILMU, budget
    timeout). Satu baris per source_id; degraded_reason jujur saat LLM gagal."""

    __tablename__ = "source_summaries"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    source_id: Mapped[str] = mapped_column(String(32), ForeignKey("project_sources.id"), index=True)
    mode: Mapped[str] = mapped_column(String(16), default="extractive")
    summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    degraded_reason: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


def _engine_kwargs(url: str) -> dict:
    if url.startswith("sqlite"):
        # check_same_thread=False: FastAPI may use threads across requests.
        return {"connect_args": {"check_same_thread": False}}
    return {}


DATABASE_URL = os.environ.get("DATABASE_URL") or f"sqlite:///{DEFAULT_DB}"
if DATABASE_URL.startswith("postgres"):
    # ponytail: Neon Postgres needs the psycopg3 dialect spelled out; pooled URL
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
engine = create_engine(DATABASE_URL, **_engine_kwargs(DATABASE_URL))
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


# W9-B1: create_all tidak membuat kolom untuk tabel yang sudah ada (deploy
# SQLite/Postgres lama) — tambahkan kolom baru via ALTER idempoten.
_COLUMN_ADDITIONS = [
    ("workspaces", "type", "TEXT"),
    ("projects", "purpose", "TEXT"),
    ("projects", "status", "VARCHAR(32)"),
    # TIMESTAMP WITH TIME ZONE (dialek-aware: 'TIMESTAMP' SQLite tetap jalan;
    # naive != timestamptz menyebabkan drift skema di Postgres — lihat
    # .lead/w19/pg-report.md §3a). DB lama yang sudah naive di-ALTER oleh
    # _ensure_timestamptz() di bawah.
    ("projects", "last_opened_at", "TIMESTAMP WITH TIME ZONE"),
    # Wave 10: paper source metadata on workspace_files (nullable, no default)
    ("workspace_files", "paper_title", "TEXT"),
    ("workspace_files", "paper_authors", "TEXT"),
    ("workspace_files", "paper_year", "INTEGER"),
    ("workspace_files", "paper_venue", "TEXT"),
    ("workspace_files", "paper_url", "TEXT"),
    # W11: field modal "New workspace" (nullable, no default)
    ("workspaces", "description", "TEXT"),
    ("workspaces", "output_language", "VARCHAR(8)"),
    ("workspaces", "citation_style", "VARCHAR(16)"),
    # W20: level/field_of_study/last_opened_at (nullable, no default)
    ("workspaces", "level", "VARCHAR(32)"),
    ("workspaces", "field_of_study", "VARCHAR(80)"),
    ("workspaces", "last_opened_at", "TIMESTAMP WITH TIME ZONE"),
    # W13: score v2 + discovery fields on topic_journals (nullable, no default)
    ("topic_journals", "score_breakdown", "JSON"),
    ("topic_journals", "score_tier", "VARCHAR(16)"),
    ("topic_journals", "doc_type", "VARCHAR(32)"),
    ("topic_journals", "language", "VARCHAR(16)"),
    ("topic_journals", "oa_url", "TEXT"),
    # W14 F5: abstract persisted for per-paper AI (nullable, no default)
    ("topic_journals", "abstract", "TEXT"),
    # M8b (RUN_ID=6f9b461d): Sources panel — citation_count + relevance
    ("project_sources", "citation_count", "INTEGER"),
    ("project_sources", "relevance", "INTEGER"),
    # s2ui7 (RUN_ID=s2ui7-20261207-owl): indikator indexing venue — nullable
    # tanpa default (SQLite ADD COLUMN constraint; NULL = venue tidak terindeks)
    ("project_sources", "is_doaj", "BOOLEAN"),
    ("project_sources", "venue_h_index", "INTEGER"),
    # M8b B7: bahasa asli + terjemahan (nullable)
    ("project_sources", "language", "VARCHAR(16)"),
    ("project_sources", "translated_title", "JSON"),
    ("project_sources", "translated_abstract", "JSON"),
    # W17: profil pengguna (nullable, tanpa default)
    ("users", "display_name", "VARCHAR(60)"),
    ("users", "birth_date", "DATE"),
    ("users", "education_level", "VARCHAR(80)"),
    ("users", "field_of_study", "VARCHAR(80)"),
    ("users", "avatar_path", "VARCHAR(512)"),
    ("users", "avatar_mime", "VARCHAR(32)"),
    ("users", "onboarding_done", "BOOLEAN"),
    ("users", "personalize_ai", "BOOLEAN"),
    # S1b #6: nickname (nullable, tanpa default)
    ("users", "nickname", "VARCHAR(60)"),
    ("users", "use_nickname", "BOOLEAN"),
    # M8 (RUN_ID=71672d6c): urutan sesi per scope (nullable; default 1 di sisi
    # app — SQLite ADD COLUMN tanpa non-constant default).
    ("ask_sessions", "position", "INTEGER"),
    # W1 Neon Auth: kolom identitas Neon (nullable, unik)
    ("users", "neon_user_id", "VARCHAR(64)"),
    # s2ui12 (RUN_ID=s2ui12-20261207-owl): papers ask_results dipersist
    # (nullable, no default — SQLite ADD COLUMN constraint; NULL = row lama).
    ("ask_results", "search_results", "JSON"),
]


def _ensure_columns() -> None:
    insp = sa_inspect(engine)
    for table, column, ddl_type in _COLUMN_ADDITIONS:
        if table not in insp.get_table_names():
            continue
        existing = {c["name"] for c in insp.get_columns(table)}
        if column in existing:
            continue
        # SQLite tidak bisa ADD COLUMN dengan non-constant default — kolom baru
        # nullable tanpa default (aman juga untuk Postgres).
        with engine.begin() as conn:
            conn.exec_driver_sql(f'ALTER TABLE {table} ADD COLUMN {column} {ddl_type}')


def _ensure_unique_project_sources() -> None:
    """W19 butir 1: sumber per project tidak boleh duplikat.

    Kunci stabil = (project_id, doi) — partial unique index (doi IS NOT NULL
    supaya sumber tanpa DOI tetap bisa lebih dari satu). Migrasi aditif
    idempoten untuk DB lama: dedupe dulu (simpan baris TERTUA per
    project_id+doi), baru CREATE UNIQUE INDEX IF NOT EXISTS. SQLite & Postgres
    keduanya mendukung partial index.
    """
    insp = sa_inspect(engine)
    if "project_sources" not in insp.get_table_names():
        return
    with engine.begin() as conn:
        conn.exec_driver_sql(
            "DELETE FROM project_sources WHERE doi IS NOT NULL AND id IN ("
            " SELECT p.id FROM project_sources p JOIN ("
            "  SELECT project_id, doi, MIN(created_at) AS keep_at"
            "  FROM project_sources WHERE doi IS NOT NULL"
            "  GROUP BY project_id, doi HAVING COUNT(*) > 1"
            " ) d ON p.project_id = d.project_id AND p.doi = d.doi"
            "   AND (p.created_at > d.keep_at"
            "        OR (p.created_at = d.keep_at AND p.id >"
            "            (SELECT MIN(p2.id) FROM project_sources p2"
            "             WHERE p2.project_id = d.project_id AND p2.doi = d.doi"
            "               AND p2.created_at = d.keep_at)))"
            ")")
        conn.exec_driver_sql(
            "CREATE UNIQUE INDEX IF NOT EXISTS uq_project_sources_project_doi"
            " ON project_sources(project_id, doi) WHERE doi IS NOT NULL")


def _ensure_timestamptz() -> None:
    """W19 butir 3 (D): kolom last_opened_at yang SUDAH naive (hasil ALTER
    lama dengan 'TIMESTAMP') diubah jadi timestamptz di Postgres.

    ASUMSI (diverifikasi pg-report.md §2/§3a): nilai naive lama = UTC, karena
    app selalu menulis _utcnow() (datetime.now(timezone.utc)) dan offset
    dibuang oleh kolom naive. Tidak ada server_default/CURRENT_TIMESTAMP di
    app (default semua sisi Python) -> migrasi ini aman.
    Idempoten: deteksi via information_schema.columns
    data_type = 'timestamp without time zone'; SQLite: no-op (dialect bukan
    postgresql — SQLite tidak punya tipe tz, tetap jalan).
    """
    if engine.dialect.name != "postgresql":
        return
    with engine.begin() as conn:
        for table in ("projects", "workspaces"):
            row = conn.execute(sa_text(
                "SELECT 1 FROM information_schema.columns"
                " WHERE table_name = :t AND column_name = 'last_opened_at'"
                "   AND data_type = 'timestamp without time zone'"), {"t": table}
            ).first()
            if row is not None:
                # nilai naive lama ditafsir UTC (asumsi di atas)
                conn.exec_driver_sql(
                    f"ALTER TABLE {table} ALTER COLUMN last_opened_at"
                    " TYPE timestamptz USING last_opened_at AT TIME ZONE 'UTC'")


def _ensure_neon_user_id_unique() -> None:
    """W1 Neon Auth: unik bila memungkinkan. DB lama dengan duplikat neon_user_id
    NULL-safe: partial unique index (WHERE neon_user_id IS NOT NULL) — nilai NULL
    tetap boleh berulang (semua user legacy)."""
    insp = sa_inspect(engine)
    if "users" not in insp.get_table_names():
        return
    with engine.begin() as conn:
        conn.exec_driver_sql(
            "CREATE UNIQUE INDEX IF NOT EXISTS uq_users_neon_user_id"
            " ON users(neon_user_id) WHERE neon_user_id IS NOT NULL")


def init_db() -> None:
    """create_all on startup — no migrations framework (per lead decision).

    W9-B1: lalu ALTER TABLE ADD COLUMN idempoten untuk kolom wave9
    (workspaces.type, projects.purpose/status/last_opened_at) — create_all
    tidak menyentuh tabel yang sudah ada.
    """
    Base.metadata.create_all(engine)
    _ensure_columns()
    _ensure_timestamptz()
    _ensure_unique_project_sources()
    _ensure_neon_user_id_unique()
