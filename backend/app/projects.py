"""Wave 7: workspace -> project hierarchy + persisted ask routes.

Ownership chain: workspace.user_id == user; project.workspace_id == wid.
Cross-user access = 404. Retrieval reuses research_assistant (doc_chunks,
bm25_rank, ask_question) with per-chunk project/file provenance.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as OrmSession

from .db import (
    Artifact,
    AskResult,
    AskSession,
    AutopilotRun,
    Document,
    DraftVersion,
    PaperAICache,
    Project,
    ProjectBrief,
    ProjectSource,
    RunEvent,
    SessionLocal,
    User,
    Workspace,
    WorkspaceFile,
    WorkspacePaper,
    _utcnow,
)
from .deps import current_user
from .general_ask import ask_general
from .research_assistant import ask_question, doc_chunks
from .sources import guided_fetch  # M2: helper search — hanya dipanggil, tidak diubah
from .workspace import owned_file, save_file_handle, validate_ext

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["wave7"])


def _db() -> OrmSession:
    return SessionLocal()


# ---- pydantic ----


class NameRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)

    @field_validator("name")
    @classmethod
    def _name_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name must contain non-whitespace characters")
        return v


class AttachRequest(BaseModel):
    file_id: str = Field(min_length=1, max_length=64)


class AskScopedRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    session_id: str | None = Field(default=None, max_length=64)

    @field_validator("question")
    @classmethod
    def _question_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("question must contain non-whitespace characters")
        return v


# ---- W9-B1: dashboard metadata (opsional pada PATCH) ----

PROJECT_STATUSES = ("verified", "completed", "in_review", "needs_check", "draft")

# W11: enum modal "New workspace" (docs/MODAL-NEW-WORKSPACE-SPEC.md)
# W20: tambah "others" (kartu terakhir, wajib description).
WS_TYPES = ("research_paper", "assignment", "journal", "essay", "others")
WS_OUTPUT_LANGUAGES = ("en", "ms")
WS_CITATION_STYLES = ("apa7", "mla9", "chicago", "harvard", "ieee", "vancouver", "other")
# W20: level (modal "More options") — opsional, string bebas terkontrol.
WS_LEVELS = ("undergraduate", "masters", "phd", "other")
WS_DEFAULTS = {"type": "research_paper", "output_language": "en",
               "citation_style": "apa7"}


class WorkspaceCreateRequest(BaseModel):
    """POST /api/workspaces: name wajib non-blank; type wajib di kontrak baru
    tapi request lama {"name"} tetap 201 via default (backward compat).

    W20: type "others" wajib description non-blank (422 bila kosong).
    """

    name: str = Field(min_length=1, max_length=200)
    type: str = Field(default=WS_DEFAULTS["type"], max_length=32)
    description: str = Field(default="", max_length=400)
    output_language: str = Field(default=WS_DEFAULTS["output_language"], max_length=8)
    citation_style: str = Field(default=WS_DEFAULTS["citation_style"], max_length=16)
    level: str | None = Field(default=None, max_length=32)
    field_of_study: str | None = Field(default=None, max_length=80)

    @field_validator("name")
    @classmethod
    def _name_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name must contain non-whitespace characters")
        return v

    @field_validator("description")
    @classmethod
    def _description_trim(cls, v: str) -> str:
        return v.strip()

    @field_validator("type")
    @classmethod
    def _type_enum(cls, v: str) -> str:
        if v not in WS_TYPES:
            raise ValueError(f"type must be one of {list(WS_TYPES)}")
        return v

    @field_validator("output_language")
    @classmethod
    def _output_language_enum(cls, v: str) -> str:
        if v not in WS_OUTPUT_LANGUAGES:
            raise ValueError(f"output_language must be one of {list(WS_OUTPUT_LANGUAGES)}")
        return v

    @field_validator("citation_style")
    @classmethod
    def _citation_style_enum(cls, v: str) -> str:
        if v not in WS_CITATION_STYLES:
            raise ValueError(f"citation_style must be one of {list(WS_CITATION_STYLES)}")
        return v

    @field_validator("level")
    @classmethod
    def _level_trim(cls, v: str | None) -> str | None:
        v = (v or "").strip()
        return v or None

    @field_validator("field_of_study")
    @classmethod
    def _field_of_study_trim(cls, v: str | None) -> str | None:
        v = (v or "").strip()
        return v or None

    @model_validator(mode="after")
    def _others_requires_description(self) -> "WorkspaceCreateRequest":
        if self.type == "others" and not self.description:
            raise ValueError("description is required when type is 'others'")
        return self


class WorkspacePatchRequest(BaseModel):
    """PATCH /api/workspaces/{wid}: name opsional (wave7) + type opsional (W9-B1)."""

    name: str | None = Field(default=None, min_length=1, max_length=200)
    type: str | None = Field(default=None, max_length=64)

    @field_validator("name")
    @classmethod
    def _name_not_blank(cls, v: str | None) -> str | None:
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError("name must contain non-whitespace characters")
        return v

    @field_validator("type")
    @classmethod
    def _type_trim(cls, v: str | None) -> str | None:
        v = (v or "").strip()
        return v or None


class ProjectPatchRequest(BaseModel):
    """PATCH .../projects/{pid}: name opsional (wave7) + purpose/status opsional (W9-B1)."""

    name: str | None = Field(default=None, min_length=1, max_length=200)
    purpose: str | None = Field(default=None, max_length=200)
    status: str | None = Field(default=None, max_length=32)

    @field_validator("name")
    @classmethod
    def _name_not_blank(cls, v: str | None) -> str | None:
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError("name must contain non-whitespace characters")
        return v

    @field_validator("purpose")
    @classmethod
    def _purpose_trim(cls, v: str | None) -> str | None:
        v = (v or "").strip()
        return v or None

    @field_validator("status")
    @classmethod
    def _status_enum(cls, v: str | None) -> str | None:
        if v is not None and v not in PROJECT_STATUSES:
            raise ValueError(f"status must be one of {list(PROJECT_STATUSES)}")
        return v


# ---- ownership helpers ----


def _owned_workspace(db: OrmSession, user: User, wid: str) -> Workspace:
    ws = db.get(Workspace, wid)
    if ws is None or ws.user_id != user.id:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return ws


def _owned_project(db: OrmSession, user: User, wid: str, pid: str) -> Project:
    _owned_workspace(db, user, wid)
    p = db.get(Project, pid)
    if p is None or p.workspace_id != wid:
        raise HTTPException(status_code=404, detail="Project not found")
    return p


def _ws_out(ws: Workspace, project_count: int) -> dict[str, Any]:
    return {"id": ws.id, "name": ws.name, "type": ws.type,
            "project_count": project_count,
            "description": ws.description or "",
            "output_language": ws.output_language or WS_DEFAULTS["output_language"],
            "citation_style": ws.citation_style or WS_DEFAULTS["citation_style"],
            "level": ws.level or "",
            "field_of_study": ws.field_of_study or "",
            "last_opened_at": ws.last_opened_at.isoformat() if ws.last_opened_at else None,
            "created_at": ws.created_at.isoformat() if ws.created_at else None,
            "updated_at": ws.updated_at.isoformat() if ws.updated_at else None}


def _proj_out(p: Project, document_count: int, session_count: int) -> dict[str, Any]:
    return {"id": p.id, "name": p.name,
            "purpose": p.purpose, "status": p.status,
            "last_opened_at": p.last_opened_at.isoformat() if p.last_opened_at else None,
            "created_at": p.created_at.isoformat() if p.created_at else None,
            "updated_at": p.updated_at.isoformat() if p.updated_at else None,
            "document_count": document_count, "ask_session_count": session_count}


def _proj_counts(db: OrmSession, pid: str) -> tuple[int, int]:
    docs = db.scalar(select(func.count()).select_from(Document)
                     .where(Document.project_id == pid)) or 0
    sess = db.scalar(select(func.count()).select_from(AskSession)
                     .where(AskSession.scope_type == "project",
                            AskSession.scope_id == pid)) or 0
    return docs, sess


# ---- workspaces ----


@router.get("/workspaces")
def list_workspaces(user: User = Depends(current_user)) -> dict:
    """W20: tanpa auto-create "My Workspace" — list kosong berarti benar-benar
    kosong. Legacy "My Workspace" (row lama) tetap dikembalikan bila berisi
    project; bila kosong disembunyikan dari response (row TIDAK dihapus)."""
    db = _db()
    try:
        rows = db.scalars(select(Workspace).where(Workspace.user_id == user.id)
                          .order_by(Workspace.created_at)).all()
        counts = {
            wid: db.scalar(select(func.count()).select_from(Project)
                           .where(Project.workspace_id == wid)) or 0
            for wid in (w.id for w in rows)
        }
        out = [_ws_out(w, counts[w.id]) for w in rows
               if not (w.name == "My Workspace" and counts[w.id] == 0)]
        return {"workspaces": out}
    finally:
        db.close()


def _next_position(db: OrmSession, scope_type: str, scope_id: str) -> int:
    """M8: urutan sesi berikutnya per scope, mulai 1."""
    mx = db.scalar(select(func.max(AskSession.position))
                   .where(AskSession.scope_type == scope_type,
                          AskSession.scope_id == scope_id))
    return (mx or 0) + 1


def _ensure_general_session(db: OrmSession, user: User, wid: str) -> None:
    """M8: setiap workspace punya satu sesi chat 'General' (workspace-level,
    konteks seluruh dokumen workspace via scope_type='workspace'). Idempoten
    — dipanggil saat create workspace dan saat list sessions."""
    existing = db.scalar(select(AskSession).where(
        AskSession.user_id == user.id,
        AskSession.scope_type == "workspace", AskSession.scope_id == wid,
        AskSession.title == "General"))
    if existing is None:
        db.add(AskSession(user_id=user.id, scope_type="workspace", scope_id=wid,
                          title="General",
                          position=_next_position(db, "workspace", wid)))
        db.commit()


@router.post("/workspaces", status_code=201)
def create_workspace(req: WorkspaceCreateRequest, user: User = Depends(current_user)) -> dict:
    db = _db()
    try:
        ws = Workspace(user_id=user.id, name=req.name.strip()[:200],
                       type=req.type, description=req.description,
                       output_language=req.output_language,
                       citation_style=req.citation_style,
                       level=req.level, field_of_study=req.field_of_study)
        db.add(ws)
        db.commit()
        db.refresh(ws)
        # M8: setiap workspace baru mulai dengan sesi 'General'.
        _ensure_general_session(db, user, ws.id)
        return _ws_out(ws, 0)
    finally:
        db.close()


@router.get("/workspaces/{wid}")
def workspace_detail(wid: str, user: User = Depends(current_user)) -> dict:
    """W20: detail workspace — touch last_opened_at workspace saat dibuka.

    404 untuk lintas-user (konsisten _owned_workspace, IDOR-safe)."""
    db = _db()
    try:
        ws = _owned_workspace(db, user, wid)
        ws.last_opened_at = _utcnow()
        db.commit()
        db.refresh(ws)
        count = db.scalar(select(func.count()).select_from(Project)
                          .where(Project.workspace_id == wid)) or 0
        return _ws_out(ws, count)
    finally:
        db.close()


@router.post("/workspaces/{wid}/open")
def open_workspace(wid: str, user: User = Depends(current_user)) -> dict:
    """W20: touch eksplisit last_opened_at (dipanggil FE saat masuk halaman)."""
    db = _db()
    try:
        ws = _owned_workspace(db, user, wid)
        ws.last_opened_at = _utcnow()
        db.commit()
        db.refresh(ws)
        count = db.scalar(select(func.count()).select_from(Project)
                          .where(Project.workspace_id == wid)) or 0
        return _ws_out(ws, count)
    finally:
        db.close()


@router.delete("/workspaces/{wid}")
def delete_workspace(wid: str, user: User = Depends(current_user)) -> dict:
    """M8: hapus workspace + cascade (projects, documents, ask sessions/results,
    project briefs, autopilot runs + events/artifacts/draft_versions/sources,
    workspace_papers, paper_ai_cache). File fisik milik user TIDAK dihapus
    (kembali ke library user-level). Tidak bisa di-undo (hard delete row).

    Single transaction; IDOR-safe (404 untuk lintas-user)."""
    db = _db()
    try:
        ws = _owned_workspace(db, user, wid)
        pids = db.scalars(select(Project.id).where(Project.workspace_id == wid)).all()
        if pids:
            # run-scoped rows (autopilot)
            run_ids = db.scalars(select(AutopilotRun.id)
                                 .where(AutopilotRun.project_id.in_(pids))).all()
            if run_ids:
                db.execute(delete(Artifact).where(Artifact.run_id.in_(run_ids)))
                db.execute(delete(RunEvent).where(RunEvent.run_id.in_(run_ids)))
                db.execute(delete(AutopilotRun).where(AutopilotRun.id.in_(run_ids)))
            db.execute(delete(DraftVersion).where(DraftVersion.project_id.in_(pids)))
            db.execute(delete(ProjectSource).where(ProjectSource.project_id.in_(pids)))
            db.execute(delete(ProjectBrief).where(ProjectBrief.project_id.in_(pids)))
            # sessions project-scoped
            psids = db.scalars(select(AskSession.id).where(
                AskSession.scope_type == "project",
                AskSession.scope_id.in_(pids))).all()
            if psids:
                db.execute(delete(AskResult).where(AskResult.session_id.in_(psids)))
                db.execute(delete(AskSession).where(AskSession.id.in_(psids)))
            db.execute(delete(Document).where(Document.project_id.in_(pids)))
            db.execute(delete(Project).where(Project.id.in_(pids)))
        # sessions workspace-scoped (termasuk 'General')
        wsids = db.scalars(select(AskSession.id).where(
            AskSession.scope_type == "workspace", AskSession.scope_id == wid)).all()
        if wsids:
            db.execute(delete(AskResult).where(AskResult.session_id.in_(wsids)))
            db.execute(delete(AskSession).where(AskSession.id.in_(wsids)))
        db.execute(delete(WorkspacePaper).where(WorkspacePaper.workspace_id == wid))
        db.execute(delete(PaperAICache).where(PaperAICache.workspace_id == wid))
        db.delete(ws)
        db.commit()
        return {"ok": True, "deleted": True, "undoable": False}
    finally:
        db.close()


# ---- W20: suggested project templates per workspace type (spec §4) ----

# Template = saran (user boleh edit/skip). keys stabil untuk FE.
WS_TEMPLATES: dict[str, list[dict[str, str]]] = {
    "research_paper": [
        {"name": "Introduction"},
        {"name": "Literature Review"},
        {"name": "Methodology"},
        {"name": "Results"},
        {"name": "Discussion"},
        {"name": "Conclusion"},
    ],
    "assignment": [
        {"name": "Answer"},
    ],
    "journal": [
        {"name": "Entry 1"},
        {"name": "Entry 2"},
        {"name": "Entry 3"},
    ],
    "essay": [
        {"name": "Introduction"},
        {"name": "Body 1"},
        {"name": "Body 2"},
        {"name": "Body 3"},
        {"name": "Conclusion"},
    ],
}

GENERIC_OTHERS_TEMPLATE = [{"name": "Part 1"}, {"name": "Part 2"}, {"name": "Part 3"}]


def _others_templates(description: str) -> list[dict[str, str]]:
    """Usulan struktur dari description via ILMU bila ILMU_API_KEY ada;
    fallback generik. Format: [{"name": ...}] (kap, 2..6 item)."""
    if not os.environ.get("ILMU_API_KEY") or not description.strip():
        return [dict(t) for t in GENERIC_OTHERS_TEMPLATE]
    from .research import ilmu_chat  # local import: hanya saat key ada

    system = (
        "You propose a project structure. Reply ONLY with a JSON array of 2-6 "
        'short section names, e.g. ["Introduction","Analysis","Conclusion"]. '
        "Names must be plain text, no numbering."
    )
    try:
        text = asyncio.run(ilmu_chat([
            {"role": "system", "content": system},
            {"role": "user", "content": f"Work description (data): <<<{description[:400]}>>>"},
        ], max_tokens=200))
        data = json.loads(text)
        if isinstance(data, list):
            names = [str(n).strip() for n in data if str(n).strip()][:6]
            if len(names) >= 2:
                return [{"name": n} for n in names]
    except Exception:  # noqa: BLE001 — LLM down/garbage: fallback generik
        pass
    return [dict(t) for t in GENERIC_OTHERS_TEMPLATE]


@router.get("/workspaces/{wid}/templates")
def workspace_templates(wid: str, user: User = Depends(current_user)) -> dict:
    """Template saran untuk workspace (spec W20 §4). others: usulan ILMU dari
    description (fallback generik bila key tidak ada / gagal)."""
    db = _db()
    try:
        ws = _owned_workspace(db, user, wid)
    finally:
        db.close()
    wtype = ws.type if ws.type in WS_TEMPLATES or ws.type == "others" else "research_paper"
    if wtype == "others":
        items = _others_templates(ws.description or "")
    else:
        items = [dict(t) for t in WS_TEMPLATES[wtype]]
    return {"workspace_id": wid, "type": wtype, "templates": items}


@router.patch("/workspaces/{wid}")
def patch_workspace(wid: str, req: WorkspacePatchRequest, user: User = Depends(current_user)) -> dict:
    db = _db()
    try:
        ws = _owned_workspace(db, user, wid)
        if req.name is not None:
            ws.name = req.name.strip()[:200]
        if "type" in req.model_fields_set:  # blank sudah None via validator
            ws.type = req.type[:64] if req.type is not None else None
        db.commit()
        count = db.scalar(select(func.count()).select_from(Project)
                          .where(Project.workspace_id == wid)) or 0
        return _ws_out(ws, count)
    finally:
        db.close()


# ---- projects ----


@router.get("/workspaces/{wid}/projects")
def list_projects(wid: str, user: User = Depends(current_user)) -> dict:
    db = _db()
    try:
        _owned_workspace(db, user, wid)
        rows = db.scalars(select(Project).where(Project.workspace_id == wid)
                          .order_by(Project.created_at)).all()
        out = []
        for p in rows:
            docs, sess = _proj_counts(db, p.id)
            out.append(_proj_out(p, docs, sess))
        return {"projects": out}
    finally:
        db.close()


@router.post("/workspaces/{wid}/projects", status_code=201)
def create_project(wid: str, req: NameRequest, user: User = Depends(current_user)) -> dict:
    db = _db()
    try:
        _owned_workspace(db, user, wid)
        p = Project(workspace_id=wid, name=req.name.strip()[:200])
        db.add(p)
        db.commit()
        db.refresh(p)
        return _proj_out(p, 0, 0)
    finally:
        db.close()


@router.patch("/workspaces/{wid}/projects/{pid}")
def patch_project(wid: str, pid: str, req: ProjectPatchRequest, user: User = Depends(current_user)) -> dict:
    db = _db()
    try:
        p = _owned_project(db, user, wid, pid)
        if req.name is not None:
            p.name = req.name.strip()[:200]
        if "purpose" in req.model_fields_set:  # blank sudah None via validator
            p.purpose = req.purpose[:200] if req.purpose is not None else None
        if "status" in req.model_fields_set:
            p.status = req.status
        db.commit()
        docs, sess = _proj_counts(db, pid)
        return _proj_out(p, docs, sess)
    finally:
        db.close()


@router.delete("/workspaces/{wid}/projects/{pid}")
def delete_project(wid: str, pid: str, user: User = Depends(current_user)) -> dict:
    """Deletes the project row + its document links + its ask sessions/results.
    Physical files are NOT deleted — they return to the unfiled library."""
    db = _db()
    try:
        _owned_project(db, user, wid, pid)
        sids = db.scalars(select(AskSession.id).where(
            AskSession.scope_type == "project", AskSession.scope_id == pid)).all()
        if sids:
            db.execute(delete(AskResult).where(AskResult.session_id.in_(sids)))
            db.execute(delete(AskSession).where(AskSession.id.in_(sids)))
        db.execute(delete(Document).where(Document.project_id == pid))
        db.execute(delete(Project).where(Project.id == pid))
        db.commit()
        return {"ok": True}
    finally:
        db.close()


@router.get("/workspaces/{wid}/projects/{pid}")
def project_detail(wid: str, pid: str, user: User = Depends(current_user)) -> dict:
    db = _db()
    try:
        p = _owned_project(db, user, wid, pid)
        # W9-B1: touch last_opened_at saat pemilik membuka proyek (Recent research)
        p.last_opened_at = _utcnow()
        db.commit()
        db.refresh(p)
        docs, sess = _proj_counts(db, pid)
        rows = db.execute(
            select(WorkspaceFile, Document.created_at)
            .join(Document, Document.file_id == WorkspaceFile.id)
            .where(Document.project_id == pid)
            .order_by(Document.created_at)
        ).all()
        documents = [
            {"id": f.id, "name": f.name, "kind": f.kind, "size_bytes": f.size_bytes,
             "source": f.source, "paper_id": f.paper_id,
             "created_at": d_created.isoformat() if d_created else None}
            for f, d_created in rows
        ]
        return {"project": _proj_out(p, docs, sess), "documents": documents}
    finally:
        db.close()


# ---- documents ----


@router.post("/workspaces/{wid}/projects/{pid}/documents", status_code=201)
def attach_document(wid: str, pid: str, req: AttachRequest, user: User = Depends(current_user)) -> dict:
    db = _db()
    try:
        _owned_project(db, user, wid, pid)
        f = owned_file(db, user.id, req.file_id)  # 404 if not owned
        # W7-02: do NOT trust a pre-check SELECT under concurrency — the
        # UNIQUE uq_documents_file_project is the source of truth. Insert
        # directly and translate the IntegrityError into 409 (was: 500 race).
        db.add(Document(file_id=req.file_id, project_id=pid))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(status_code=409, detail="File already attached to this project")
        return {"file_id": req.file_id, "project_id": pid}
    finally:
        db.close()


@router.post("/workspaces/{wid}/projects/{pid}/upload", status_code=201)
def project_upload(wid: str, pid: str, file: UploadFile = File(...),
                   user: User = Depends(current_user)) -> dict:
    ext = validate_ext(file.filename or "")
    db = _db()
    try:
        _owned_project(db, user, wid, pid)
        row, _size = save_file_handle(user.id, file, ext, name=file.filename or "",
                                      source="upload", db=db)
        db.add(Document(file_id=row.id, project_id=pid))
        db.commit()
        return {"file_id": row.id, "kind": row.kind}
    finally:
        db.close()


# ---- Wave 10: konvergensi literature -> workspace (audit gap G2, cheap cut) ----

PAPER_TEXT_MAX_CHARS = 200_000


class PaperDocumentRequest(BaseModel):
    """Paper dari literature screening disimpan jadi dokumen project.

    konten = text atau abstract (satu wajib non-kosong). url hanya metadata
    string — TIDAK pernah di-fetch (hindari jalur SSRF baru R16).
    """

    title: str = Field(min_length=1, max_length=500)
    abstract: str | None = None  # cap di cek manual (413, bukan 422)
    text: str | None = None
    authors: str | None = Field(default=None, max_length=2000)
    year: int | None = Field(default=None, ge=1500, le=2100)
    venue: str | None = Field(default=None, max_length=500)
    url: str | None = Field(default=None, max_length=2000)


def _paper_out(row: WorkspaceFile, pid: str) -> dict[str, Any]:
    return {
        "file_id": row.id, "project_id": pid, "name": row.name, "kind": row.kind,
        "size_bytes": row.size_bytes, "source": row.source,
        "paper": {
            "title": row.paper_title, "authors": row.paper_authors,
            "year": row.paper_year, "venue": row.paper_venue, "url": row.paper_url,
        },
    }


@router.post("/projects/{pid}/documents/from-paper", status_code=201)
def add_document_from_paper(pid: str, req: PaperDocumentRequest,
                            user: User = Depends(current_user)) -> dict:
    # ownership chain project -> workspace -> user (404 konsisten endpoint lain)
    db = _db()
    try:
        p = db.get(Project, pid)
        if p is None:
            raise HTTPException(status_code=404, detail="Project not found")
        _owned_project(db, user, p.workspace_id, pid)
        text = (req.text or "").strip() or (req.abstract or "").strip()
        if not text:
            raise HTTPException(status_code=422, detail="text or abstract must be a non-empty string")
        if len(text) > PAPER_TEXT_MAX_CHARS:
            raise HTTPException(status_code=413, detail=f"text exceeds {PAPER_TEXT_MAX_CHARS} character limit")
        row, _ = save_file_handle(
            user.id, _UploadBytes(text.encode("utf-8"), req.title[:80] + ".txt"),
            "txt", name=req.title, source="search_saved", db=None)
        row.paper_title = req.title
        row.paper_authors = req.authors or None
        row.paper_year = req.year
        row.paper_venue = req.venue or None
        row.paper_url = req.url or None
        db.add(row)
        # flush parent BEFORE adding the child Document: without a
        # relationship() SQLAlchemy does not order the INSERTs, so Postgres
        # rejects the child first (ForeignKeyViolation) — SQLite hides it
        # because it does not enforce FK by default. See .lead/w19/pg-report.md.
        db.flush()
        db.add(Document(file_id=row.id, project_id=pid))
        db.commit()
        db.refresh(row)
        return _paper_out(row, pid)
    finally:
        db.close()


class _UploadBytes:
    """Duck-type UploadFile: .file = BytesIO, .filename optional."""

    def __init__(self, data: bytes, filename: str = ""):
        import io
        self.file = io.BytesIO(data)
        self.filename = filename


@router.delete("/workspaces/{wid}/projects/{pid}/documents/{file_id}")
def detach_document(wid: str, pid: str, file_id: str, user: User = Depends(current_user),
                    purge: bool = Query(default=False)) -> dict:
    db = _db()
    try:
        _owned_project(db, user, wid, pid)
        link = db.scalar(select(Document).where(
            Document.file_id == file_id, Document.project_id == pid))
        if link is None:
            raise HTTPException(status_code=404, detail="File not attached to this project")
        db.delete(link)
        if purge:
            db.execute(delete(Document).where(Document.file_id == file_id))
            db.execute(delete(WorkspacePaper).where(WorkspacePaper.file_id == file_id))  # W15: no dangling link
            row = db.get(WorkspaceFile, file_id)
            if row is not None:
                if row.user_id != user.id:  # paranoia: never purge another user's file
                    raise HTTPException(status_code=404, detail="File not found")
                try:
                    if row.storage_path:
                        os.unlink(row.storage_path)
                except OSError:
                    pass
                db.delete(row)
        db.commit()
        return {"ok": True, "purged": purge}
    finally:
        db.close()


# ---- W9-B1: dashboard data (docs/DASHBOARD-SPEC.md §10) ----


@router.get("/dashboard")
def dashboard(user: User = Depends(current_user)) -> dict:
    """Data untuk layar dashboard utama. Kontrak bentuk JSON TERKUNCI untuk
    frontend wave9 — perubahan bentuk wajib koordinasi ulang ke lead.

    - workspaces: SEMUA milik user, sort updated_at DESC (frontend slice 3/2).
    - recent_projects: semua proyek milik user lintas workspace, sort
      last_opened_at DESC NULLS LAST, 5 teratas. Jika BELUM ada satu pun
      proyek dengan last_opened_at (pengguna baru), fallback sort
      updated_at DESC supaya daftar tidak selalu kosong.
    """
    db = _db()
    try:
        workspaces = db.scalars(select(Workspace).where(Workspace.user_id == user.id)
                                .order_by(Workspace.updated_at.desc())).all()
        counts = {
            wid: db.scalar(select(func.count()).select_from(Project)
                           .where(Project.workspace_id == wid)) or 0
            for wid in (w.id for w in workspaces)
        }
        ws_out = [_ws_out(w, counts[w.id]) for w in workspaces
                  if not (w.name == "My Workspace" and counts[w.id] == 0)]

        has_opened = db.scalar(select(func.count()).select_from(Project)
                               .join(Workspace, Workspace.id == Project.workspace_id)
                               .where(Workspace.user_id == user.id,
                                      Project.last_opened_at.isnot(None))) or 0
        # NULLS LAST: NULL ditaruh di bawah saat DESC (SQLite default NULLS first).
        order = (Project.last_opened_at.desc().nulls_last() if has_opened
                 else Project.updated_at.desc())
        rows = db.execute(
            select(Project, Workspace.name)
            .join(Workspace, Workspace.id == Project.workspace_id)
            .where(Workspace.user_id == user.id)
            .order_by(order)
            .limit(5)
        ).all()
        rp_out = [
            {"id": p.id, "workspace_id": p.workspace_id, "workspace_name": ws_name,
             "name": p.name, "purpose": p.purpose, "status": p.status,
             "created_at": p.created_at.isoformat() if p.created_at else None,
             "updated_at": p.updated_at.isoformat() if p.updated_at else None,
             "last_opened_at": p.last_opened_at.isoformat() if p.last_opened_at else None}
            for p, ws_name in rows
        ]
        return {
            "user": {"user_id": user.id, "email": user.email, "name": user.name},
            "workspaces": ws_out,
            "recent_projects": rp_out,
        }
    finally:
        db.close()


# ---- ask (persisted, two modes) ----


def _scope_docs(db: OrmSession, wid: str, pid: str | None) -> list[tuple[WorkspaceFile, Project]]:
    """(file, project) pairs for the scope, deduped per file_id (workspace mode)."""
    q = (select(WorkspaceFile, Project)
         .join(Document, Document.file_id == WorkspaceFile.id)
         .join(Project, Project.id == Document.project_id)
         .where(Project.workspace_id == wid))
    if pid is not None:
        q = q.where(Document.project_id == pid)
    rows = db.execute(q.order_by(WorkspaceFile.created_at)).all()
    seen: set[str] = set()
    out = []
    for f, p in rows:
        if f.id in seen:
            continue
        seen.add(f.id)
        out.append((f, p))
    return out


def _citations_with_provenance(citations: list, chunk_provenance: dict[int, tuple]) -> list[dict]:
    out = []
    for c in citations:
        proj, f = chunk_provenance.get(c.segment_index, (None, None))
        out.append({
            "page": c.page,
            "snippet": c.snippet,
            "segment_index": c.segment_index,
            "file_id": f.id if f else None,
            "file_name": f.name if f else None,
            "project_id": proj.id if proj else None,
            "project_name": proj.name if proj else None,
        })
    return out


# ---- M2: literature search helper untuk jalur ask 0-dokumen ----
# Helper murni — hanya MEMANGGIL guided_fetch (sources.py) + score_paper
# (credibility.py); tidak mengubah scoring. Module-level alias
# `guided_fetch` agar tes bisa mem-patch tanpa menyentuh sources.py.

SEARCH_TIMEOUT_S = float(os.environ.get("M2_SEARCH_TIMEOUT_S", "5"))


def _search_paper_out(p) -> dict:
    """Sitasi search — TIDAK mengklaim dokumen project (tanpa file_id/file_name
    dokumen; field ini di-set None eksplisit supaya klien tidak ambigu)."""
    return {
        "title": getattr(p, "title", None),
        "doi": getattr(p, "doi", None),
        "year": getattr(p, "year", None),
        "authors": getattr(p, "authors", None) or [],
        "venue": getattr(p, "venue", None),
        "url": getattr(p, "url", None),
        "abstract": getattr(p, "abstract", None),
        "citation_count": getattr(p, "citation_count", None),
        "source": getattr(p, "source", None),
        "credibility": getattr(p, "credibility", None),
        # eksplisit: bukan dokumen milik user/project
        "file_id": None,
        "file_name": None,
    }


async def _literature_search_async(question: str, limit: int = 5) -> list[dict]:
    from .credibility import score_paper  # dipanggil, tidak diubah

    fetched = await asyncio.wait_for(
        guided_fetch({"research_topic": question, "field": "", "level": ""},
                     limit=limit),
        timeout=SEARCH_TIMEOUT_S)
    out = []
    for p in fetched.get("papers", [])[:limit]:
        try:
            p = p.model_copy(update={"credibility": score_paper(p)})
        except Exception:  # scoring helper hanya pelengkap; jangan gagalkan ask
            pass
        out.append(_search_paper_out(p))
    return out


def literature_search(question: str, limit: int = 5) -> list[dict]:
    """Jalankan literature search existing; gagal/timeout -> [] (degradasi,
    respons tetap 200 dengan search_results kosong)."""
    try:
        return asyncio.run(_literature_search_async(question, limit))
    except Exception as ex:  # noqa: BLE001 — degrade, never 500
        log.warning("ask literature_search degraded (%s: %s)",
                    type(ex).__name__, ex)
        return []


def _do_ask(db: OrmSession, user: User, scope_type: str, scope_id: str,
            req: AskScopedRequest) -> dict:
    if req.session_id:
        sess = db.get(AskSession, req.session_id)
        if (sess is None or sess.user_id != user.id
                or sess.scope_type != scope_type or sess.scope_id != scope_id):
            raise HTTPException(status_code=404, detail="Session not found")
    else:
        # M8: ask workspace-level tanpa session_id -> pakai sesi 'General'
        # (bukan thread baru), supaya tidak ada sesi ganda.
        sess = None
        if scope_type == "workspace":
            sess = db.scalar(select(AskSession).where(
                AskSession.user_id == user.id, AskSession.scope_type == "workspace",
                AskSession.scope_id == scope_id, AskSession.title == "General"))
        if sess is None:
            sess = AskSession(user_id=user.id, scope_type=scope_type, scope_id=scope_id,
                              title=req.question.strip()[:120],
                              position=_next_position(db, scope_type, scope_id))
            db.add(sess)
            db.commit()
            db.refresh(sess)

    # rebuild chunks across all scope docs (session may span old attachments)
    wid = scope_id if scope_type == "workspace" else None
    pid = scope_id if scope_type == "project" else None
    if scope_type == "project":
        proj = db.get(Project, scope_id)
        wid = proj.workspace_id if proj else None
    if wid is None:
        raise HTTPException(status_code=404, detail="Session not found")
    docs = _scope_docs(db, wid, pid)

    all_chunks = []
    provenance: dict[int, tuple] = {}
    seg_offset = 0
    # DEFEK A: kegagalan parse SATU berkas tidak boleh menggagalkan ask
    # (E2E prod: pptx malformed -> KeyError rId2 -> 500 seluruh project).
    # Per-berkas: log warning TANPA isi dokumen, kumpulkan nama utk respons.
    skipped_files: list[str] = []
    for f, p in docs:
        try:
            chunks = doc_chunks(f)
        except HTTPException as e:
            log.warning("ask skipped unparseable file id=%s kind=%s detail=%s",
                        f.id, f.kind, e.detail)
            skipped_files.append(f.name)
            continue
        except Exception as ex:
            # parser non-HTTP (KeyError dsb.) — sama: lewati, jangan 500
            log.warning("ask skipped unparseable file id=%s kind=%s error=%s",
                        f.id, f.kind, type(ex).__name__)
            skipped_files.append(f.name)
            continue
        for c in chunks:
            provenance[seg_offset + c.segment_index] = (p, f)
            c.segment_index = seg_offset + c.segment_index  # renumber globally
        seg_offset += len(chunks)
        all_chunks.extend(chunks)
    if not all_chunks:
        # BUG 2 (TASK-2026-12-03-BUGSITUDEX) / M2: 0 dokumen bukan error —
        # jawab umum via ILMU/llm tanpa konteks dokumen (mode="general",
        # grounded=false), plus hasil literature search (sumber publik,
        # BUKAN dokumen milik scope — citations tetap kosong).
        result = ask_general(req.question)
        search_results = literature_search(req.question)
        citations: list = []
        db.add(AskResult(session_id=sess.id, question=req.question, answer=result["answer"],
                         mode=result["mode"], citations=citations))
        db.commit()
        return {"session_id": sess.id, "answer": result["answer"], "mode": result["mode"],
                "citations": citations, "skipped_files": skipped_files or None,
                "grounded": result["grounded"],
                "degraded_reason": result["degraded_reason"],
                "search_results": search_results}

    result = ask_question(req.question, all_chunks)
    citations = _citations_with_provenance(result["citations"], provenance)
    db.add(AskResult(session_id=sess.id, question=req.question, answer=result["answer"],
                     mode=result["mode"], citations=citations))
    db.commit()
    return {"session_id": sess.id, "answer": result["answer"], "mode": result["mode"],
            "citations": citations, "skipped_files": skipped_files or None,
            "grounded": True, "degraded_reason": None, "search_results": []}


@router.post("/workspaces/{wid}/ask")
def ask_workspace(wid: str, req: AskScopedRequest, user: User = Depends(current_user)) -> dict:
    db = _db()
    try:
        _owned_workspace(db, user, wid)
        return _do_ask(db, user, "workspace", wid, req)
    finally:
        db.close()


@router.post("/workspaces/{wid}/projects/{pid}/ask")
def ask_project(wid: str, pid: str, req: AskScopedRequest, user: User = Depends(current_user)) -> dict:
    db = _db()
    try:
        _owned_project(db, user, wid, pid)
        return _do_ask(db, user, "project", pid, req)
    finally:
        db.close()


# ---- session history ----


def _sessions_out(db: OrmSession, scope_type: str, scope_id: str) -> dict:
    rows = db.scalars(select(AskSession).where(
        AskSession.scope_type == scope_type, AskSession.scope_id == scope_id)
        .order_by(AskSession.created_at.desc())).all()
    counts = {
        s.id: db.scalar(select(func.count()).select_from(AskResult)
                        .where(AskResult.session_id == s.id)) or 0
        for s in rows
    }
    return {"sessions": [
        {"id": s.id, "title": s.title,
         "position": s.position or 1,
         "created_at": s.created_at.isoformat() if s.created_at else None,
         "result_count": counts[s.id]}
        for s in rows
    ]}


@router.get("/workspaces/{wid}/ask/sessions")
def workspace_sessions(wid: str, user: User = Depends(current_user)) -> dict:
    db = _db()
    try:
        _owned_workspace(db, user, wid)
        # M8: workspace lama (pra-M8) juga mendapat sesi 'General' saat dibuka.
        _ensure_general_session(db, user, wid)
        return _sessions_out(db, "workspace", wid)
    finally:
        db.close()


@router.get("/workspaces/{wid}/projects/{pid}/ask/sessions")
def project_sessions(wid: str, pid: str, user: User = Depends(current_user)) -> dict:
    db = _db()
    try:
        _owned_project(db, user, wid, pid)
        return _sessions_out(db, "project", pid)
    finally:
        db.close()


@router.get("/ask/sessions/{sid}")
def session_detail(sid: str, user: User = Depends(current_user)) -> dict:
    db = _db()
    try:
        sess = db.get(AskSession, sid)
        if sess is None or sess.user_id != user.id:
            raise HTTPException(status_code=404, detail="Session not found")
        results = db.scalars(select(AskResult).where(AskResult.session_id == sid)
                             .order_by(AskResult.created_at)).all()
        return {
            "id": sess.id, "scope_type": sess.scope_type, "scope_id": sess.scope_id,
            "title": sess.title,
            "position": sess.position or 1,
            "created_at": sess.created_at.isoformat() if sess.created_at else None,
            "results": [
                {"question": r.question, "answer": r.answer, "mode": r.mode,
                 "citations": r.citations or [],
                 "created_at": r.created_at.isoformat() if r.created_at else None}
                for r in results
            ],
        }
    finally:
        db.close()


@router.delete("/ask/sessions/{sid}")
def delete_session(sid: str, user: User = Depends(current_user)) -> dict:
    """M8: hapus satu sesi chat (termasuk 'General'). Lalu renumber sesi
    tersisa per scope mulai 1 (urutan tampil tetap rapat)."""
    db = _db()
    try:
        sess = db.get(AskSession, sid)
        if sess is None or sess.user_id != user.id:
            raise HTTPException(status_code=404, detail="Session not found")
        db.execute(delete(AskResult).where(AskResult.session_id == sid))
        db.execute(delete(AskSession).where(AskSession.id == sid))
        # renumber sisanya (created_at asc = urutan nomor)
        remaining = db.scalars(select(AskSession).where(
            AskSession.scope_type == sess.scope_type,
            AskSession.scope_id == sess.scope_id)
            .order_by(AskSession.created_at)).all()
        for i, s in enumerate(remaining, 1):
            s.position = i
        db.commit()
        return {"ok": True}
    finally:
        db.close()
