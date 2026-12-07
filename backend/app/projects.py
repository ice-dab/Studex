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
import re
from typing import Any, Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field, field_validator, model_validator

from .no_nul import NoNulModel  # QA-022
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
from .ingest import find_urls, ingest_url  # M8b B8
from .langdetect import detect_language  # S1 B3: label bahasa ProjectSource
from .models import Paper  # S1 B3: hitung ulang credibility paper
from .rate_limit import ask_rate_check  # M8b-3 F4
from .research_assistant import ask_question, doc_chunks
from .sources import guided_fetch  # M2: helper search — hanya dipanggil, tidak diubah
from .workspace import owned_file, save_file_handle, validate_ext

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["wave7"])


def _db() -> OrmSession:
    return SessionLocal()


# ---- pydantic ----


class NameRequest(NoNulModel):
    name: str = Field(min_length=1, max_length=200)

    @field_validator("name")
    @classmethod
    def _name_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name must contain non-whitespace characters")
        return v


class AttachRequest(NoNulModel):
    file_id: str = Field(min_length=1, max_length=64)


class AskScopedRequest(NoNulModel):
    question: str = Field(min_length=1, max_length=2000)
    session_id: str | None = Field(default=None, max_length=64)

    @field_validator("question")
    @classmethod
    def _question_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("question must contain non-whitespace characters")
        return v


# S1b #2: riset terpandu dalam project. Pola modul: NoNulModel tanpa
# extra="forbid" eksplisit (grep ConfigDict di modul ini kosong) — ikuti pola itu.
class ResearchRunRequest(NoNulModel):
    title: str = Field(min_length=1, max_length=300)
    detail_question: str = Field(default="", max_length=2000)
    method: str = Field(default="", max_length=2000)
    type: Literal["full_scope_project"]

    @field_validator("title")
    @classmethod
    def _title_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("title must contain non-whitespace characters")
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


class WorkspaceCreateRequest(NoNulModel):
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


class WorkspacePatchRequest(NoNulModel):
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


class ProjectPatchRequest(NoNulModel):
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


def _purge_project_rows(db: OrmSession, pids: list[str]) -> None:
    """Hapus SEMUA baris dependen project (autopilot runs/events/artifacts,
    draft_versions, sources, brief, sesi+hasil ask, documents, project).
    Caller commit. File fisik tidak disentuh (kembali ke library)."""
    if not pids:
        return
    run_ids = db.scalars(select(AutopilotRun.id)
                         .where(AutopilotRun.project_id.in_(pids))).all()
    if run_ids:
        db.execute(delete(Artifact).where(Artifact.run_id.in_(run_ids)))
        db.execute(delete(RunEvent).where(RunEvent.run_id.in_(run_ids)))
    db.execute(delete(DraftVersion).where(DraftVersion.project_id.in_(pids)))
    db.execute(delete(ProjectSource).where(ProjectSource.project_id.in_(pids)))
    if run_ids:
        db.execute(delete(AutopilotRun).where(AutopilotRun.id.in_(run_ids)))
    db.execute(delete(ProjectBrief).where(ProjectBrief.project_id.in_(pids)))
    psids = db.scalars(select(AskSession.id).where(
        AskSession.scope_type == "project", AskSession.scope_id.in_(pids))).all()
    if psids:
        db.execute(delete(AskResult).where(AskResult.session_id.in_(psids)))
        db.execute(delete(AskSession).where(AskSession.id.in_(psids)))
    db.execute(delete(Document).where(Document.project_id.in_(pids)))
    db.execute(delete(Project).where(Project.id.in_(pids)))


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
        _purge_project_rows(db, list(pids))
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
        from .prompt_guard import guard_system_user

        system, user = guard_system_user(system, description[:400])
        text = asyncio.run(ilmu_chat([
            {"role": "system", "content": system},
            {"role": "user", "content": user},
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
        _purge_project_rows(db, [pid])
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


class PaperDocumentRequest(NoNulModel):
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
    # s2ui7 (RUN_ID=s2ui7-20261207-owl): indikator indexing venue dari hasil
    # literature search FE (optional, backward compatible; tanpa data = None
    # -> venue dianggap tidak terindeks, konservatif).
    is_doaj: bool | None = None
    venue_h_index: int | None = Field(default=None, ge=0)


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
        # QA-053: paper sama bisa ditambahkan dua kali (bulk + individual) ->
        # duplikat baris di project. Dedup murah: url sama ATAU (title+year)
        # sama pada dokumen source=search_saved di project ini -> 409 dengan
        # file_id existing (klien memperlakukan sebagai sudah-ada, bukan error).
        from .db import WorkspaceFile as _WF

        existing = db.execute(
            select(_WF).join(Document, Document.file_id == _WF.id)
            .where(Document.project_id == pid,
                   _WF.source == "search_saved",
                   _WF.paper_url.isnot(None) if req.url else _WF.paper_url.is_(None),
                   _WF.paper_url == req.url if req.url else _WF.paper_title == req.title,
                   (_WF.paper_year == req.year) if req.year is not None else True)
        ).scalars().first()
        if existing is not None and (
                (req.url and existing.paper_url == req.url)
                or (not req.url and existing.paper_title == req.title
                    and (req.year is None or existing.paper_year == req.year))):
            raise HTTPException(
                status_code=409,
                detail={"reason": "paper already added to this project",
                        "file_id": existing.id})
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
        # S1 B3: dual-write ProjectSource SATU transaksi (gagal satu =
        # rollback semua) — Sources panel membaca ProjectSource; sebelum ini
        # jalur save tidak pernah menulisnya (Sources selalu 0 untuk paper
        # hasil chat). origin=manual, language=heuristik judul, credibility
        # via score_paper bila field cukup (else default 40).
        db.add(ProjectSource(
            project_id=pid, origin="manual", title=req.title,
            authors=[a.strip() for a in (req.authors or "").split(",") if a.strip()],
            year=req.year,
            doi=_doi_of(req.url), source_url=req.url or None,
            journal=req.venue or None,
            abstract=((req.abstract or "").strip() or None) or text,
            language=detect_language(req.title or ""),
            credibility=_paper_credibility(req),
            is_doaj=bool(req.is_doaj or False),  # s2ui7: venue indexing dari request
            venue_h_index=req.venue_h_index,
            score_explain={"signals": [],
                           "explanation": "Saved from literature search"}))
        db.commit()
        db.refresh(row)
        return _paper_out(row, pid)
    finally:
        db.close()


def _doi_of(url: str | None) -> str | None:
    """S1 B3: DOI dari url https://doi.org/<doi> bila ada."""
    if not url:
        return None
    doi = url.removeprefix("https://doi.org/")
    return doi if url.startswith("https://doi.org/") and doi else None


def _paper_credibility(req: PaperDocumentRequest) -> int:
    """S1 B3: skor 0-100 untuk ProjectSource.credibility — dari kredibilitas
    paper bila field cukup, else default 40 (manual-save).

    s2ui4 fix (RUN_ID=s2ui4-20261207-owl): authors diambil dari req.authors
    (dulu hardcoded [] -> score_paper -10 metadata authors kosong -> paper
    lengkap pun tersimpan 67 < 75 PRISMA Included; bukti a3
    s2ui4-prod-baseline.txt). citation_count tetap 0 (tidak ada di request).
    Defensif (pola _paper_dict_credibility): bila skema request kelak punya
    field credibility_score, pakai nilai 0<=x<=100 itu apa adanya.
    """
    cs = getattr(req, "credibility_score", None)
    if isinstance(cs, (int, float)) and 0 <= cs <= 100:
        return max(0, min(100, int(cs)))
    try:
        from .credibility import score_paper

        res = score_paper(Paper(
            id="s1-save", title=req.title,
            authors=[a.strip() for a in (req.authors or "").split(",") if a.strip()],
            year=req.year, citation_count=0,
            journal=req.venue or None, doi=_doi_of(req.url)))
        return max(0, min(100, int(res.score)))
    except Exception:  # noqa: BLE001 — skor pelengkap, jangan gagalkan save
        return 40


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

# S1W4 FIX1: default 5 kalah dari guided_fetch (30s) -> literature selalu
# kosong. Default baru 35 (di atas budget internal guided_fetch 30s + margin;
# TASK minta 25 tapi live terukur fetch butuh ~30.0s -> 25 tetap 0 paper,
# TUJUAN >=10 paper hanya tercapai bila timeout > 30). Env
# M2_SEARCH_TIMEOUT_S tetap dipakai bila diset user.
SEARCH_TIMEOUT_S = float(os.environ.get("M2_SEARCH_TIMEOUT_S", "35"))


def _answer_with_ingest(question: str, general: dict, notes: list[dict]) -> dict:
    """M8b B8: susun jawaban dari hasil ingest URL (ringkasan + cuplikan),
    fallback ke jawaban general bila SEMUA ingest gagal.

    Deterministik (tanpa LLM tambahan): ringkasan ekstraktif ingest +
    2 kalimat pertama teks. LLM aktif tetap dipakai lewat ask_general
    sebelumnya; di sini konteks ingest MENGGANTI jawaban fallback generik.
    """
    ok_notes = [n for n in notes if n.get("ok")]
    failed = [n for n in notes if not n.get("ok")]
    if not ok_notes:
        # semua gagal: jawaban jujur (bukan 'belum ada dokumen' generik)
        reasons = "; ".join((n.get("error") or "gagal") for n in failed)
        return {**general,
                "answer": f"Aku tidak bisa membaca link yang kamu kirim. {reasons} "
                          "Coba salin-tempel teksnya langsung ke chat, atau "
                          "unggah dokumennya ke project ini.",
                "grounded": False,
                "degraded_reason": general.get("degraded_reason") or "ingest_failed"}
    parts: list[str] = []
    for n in ok_notes[:2]:
        title = n.get("title") or n.get("url")
        parts.append(f"Dari {n.get('url')}"
                     + (f" ({title})" if title and title != n.get("url") else "")
                     + ":")
        parts.append((n.get("summary") or (n.get("text") or "")[:500]).strip())
        txt = (n.get("text") or "").strip()
        if txt and n.get("summary") and n["summary"] not in txt[:len(n["summary"]) + 50]:
            sents = txt.split(". ")
            parts.append("Isi utama: " + ". ".join(sents[:2]).strip() + ".")
        if n.get("language") and n["language"] != "en" and n.get("translated"):
            tr = n["translated"]
            if tr.get("mode") == "fallback":
                parts.append(f"(Halaman berbahasa {n['language']}; terjemahan "
                             "belum tersedia, ditampilkan teks asli.)")
    answer = " ".join(p for p in parts if p).strip()
    if not answer:
        return general
    return {**general, "answer": answer, "grounded": True,
            "degraded_reason": None}


def _sources_link(scope_type: str, scope_id: str) -> dict[str, str]:
    """M8b poin 13: kontrak deep-link 'Buka di Sources' di respons chat."""
    if scope_type == "project":
        return {"href": f"/workspace/{{wid}}/project/{scope_id}?tab=sources",
                "label": "Buka di Sources", "scope": "project", "scope_id": scope_id}
    return {"href": f"/workspace/{scope_id}?tab=sources",
            "label": "Buka di Sources", "scope": "workspace", "scope_id": scope_id}


def _scope_sources(db: OrmSession, wid: str | None, pid: str | None) -> list[ProjectSource]:
    """Poin 12: source NYAMBUNG workspace<->project — workspace melihat
    gabungan source milik project-projectnya."""
    if pid:
        return db.scalars(select(ProjectSource).where(
            ProjectSource.project_id == pid)).all()
    if wid:
        pids = db.scalars(select(Project.id).where(Project.workspace_id == wid)).all()
        if not pids:
            return []
        return db.scalars(select(ProjectSource).where(
            ProjectSource.project_id.in_(pids))).all()
    return []


def _scope_context(db: OrmSession, wid: str | None, pid: str | None) -> str:
    """Poin (c) B4: konteks project (nama project/workspace + judul dokumen)."""
    parts: list[str] = []
    if pid:
        p = db.get(Project, pid)
        if p:
            parts.append(p.name or "")
    if wid:
        ws = db.get(Workspace, wid)
        if ws:
            parts.append(ws.name or "")
    docs = _scope_docs(db, wid or "", pid) if wid else []
    parts += [f.name for f, _ in docs[:10]]
    return " ".join(x for x in parts if x)[:500]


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
        "is_doaj": bool(getattr(p, "is_doaj", False) or False),  # s2ui7 venue indexing
        "venue_h_index": getattr(p, "venue_h_index", None),
        "source": getattr(p, "source", None),
        "credibility": getattr(p, "credibility", None),
        # eksplisit: bukan dokumen milik user/project
        "file_id": None,
        "file_name": None,
    }


async def _literature_search_async(question: str, limit: int = 5,
                                   context: str = "",
                                   year_min: int | None = None) -> list[dict]:
    from .credibility import score_paper  # dipanggil, tidak diubah
    from .relevance import expand_query  # B4: dua query + konteks project
    from .sources import parse_year_range, recent_years_cutoff

    profile = {"research_topic": question, "field": "", "level": "",
               "context": context[:500]}
    # s2ui8 (RUN_ID=s2uifinal-20261207-owl): default = 5 tahun terakhir;
    # override tahun/rentang eksplisit user (mis. "papers from 2015") tetap
    # dipatuhi. profile.year_min = None -> sumber TIDAK memfilter tahun
    # (override seluruh rentang), tahun tua lewat seperti permintaan user.
    o_min, _o_max = parse_year_range(question)
    if year_min is not None:
        profile["year_min"] = year_min
    elif o_min is not None:
        profile["year_min"] = None  # override eksplisit: tanpa default
    else:
        profile["year_min"] = recent_years_cutoff()
    fetched = await asyncio.wait_for(guided_fetch(profile, limit=limit),
                                     timeout=SEARCH_TIMEOUT_S)
    out = []
    for p in fetched.get("papers", [])[:limit]:
        try:
            p = p.model_copy(update={"credibility": score_paper(p)})
        except Exception:  # scoring helper hanya pelengkap; jangan gagalkan ask
            pass
        d = _search_paper_out(p)
        # B4: kontrak field relevansi terpisah dari kredibilitas
        d["relevance"] = getattr(p, "relevance", None)
        d["credibility_score"] = getattr(getattr(p, "credibility", None), "score", None)
        d["tier"] = getattr(getattr(p, "credibility", None), "tier", None)
        out.append(d)
    return out


def literature_search(question: str, limit: int = 5, context: str = "",
                      year_min: int | None = None) -> list[dict]:
    """Jalankan literature search existing; gagal/timeout -> [] (degradasi,
    respons tetap 200 dengan search_results kosong). s2ui8: default 5 tahun
    terakhir; override eksplisit di question tetap dipatuhi."""
    try:
        return asyncio.run(_literature_search_async(question, limit, context,
                                                    year_min))
    except Exception as ex:  # noqa: BLE001 — degrade, never 500
        log.warning("ask literature_search degraded (%s: %s)",
                    type(ex).__name__, ex)
        return []


def _papers_json(papers: list) -> list:
    """s2ui12: papers utk kolom JSON (AskResult.search_results). Field
    'credibility' bisa berupa objek CredibilityResult (pydantic) — aman untuk
    respons FastAPI tapi std json.dumps di kolom JSON SQLAlchemy gagal.
    jsonable_encoder menormalkan; gagal total -> [] (data teks jawaban tetap
    tersimpan, jangan 500)."""
    from fastapi.encoders import jsonable_encoder
    try:
        return jsonable_encoder(papers)
    except Exception as ex:  # noqa: BLE001 — degrade, never 500
        log.warning("ask papers persist degraded (%s: %s)", type(ex).__name__, ex)
        return []


# ---- S1 F1: router intent (chat tunggal, dropdown FE dihapus) ----

ROUTER_LLM_TIMEOUT_S = 3.0
INTENTS = ("literature", "assistant", "advisor", "chat")

# rule keyword: EN+ID(+BM), lowercase substring match — deterministik, murah.
# literature = intent MENCARI sumber publik: verb-cari + objek-sumber, atau
# frasa "literature search" (bukan sekadar menyebut kata 'literature').
_ROUTER_LIT_RE = re.compile(
    r"\b(cari|carian|temukan|cari(?:kan)?|find|search(?: for)?|look(?:ing)? for)\b"
    r".+\b(paper|papers|jurnal|journal|artikel|article|literatur|literature|"
    r"sumber|referensi|reference|sources)\b"
    r"|\b(paper|papers|jurnal|journal|artikel|literatur|literature|sumber|"
    r"referensi)\b.+\btentang\b",
)
_ROUTER_LIT_EXACT = (
    "literature search", "search literature", "sources for", "cari literatur",
    "referensi tentang",
)
_ROUTER_ADV_RE = re.compile(
    r"\b(evaluasi|evaluate|review|cek|asses|assess|nilai|rate)\b.+\bproposal\b"
    r"|\bproposal\b.+\b(rubrik|rubric)\b",
)
_ROUTER_DOC = (
    "dokumen ini", "document", "file ini", "this file", "ringkas dokumen",
    "summarize the document", "summarize this document", "the document",
    "dokumen aktif", "lampiran ini",
)
# s2ui13 (RUN_ID=s2uifinal-20261207-owl): intent summarize atas paper
# TERSIMPAN (ProjectSource scope). Kunci: verb summarize/ringkas +
# sebutan paper/sumber tersimpan — dicek SEBELUM rule literature supaya
# "summarize the saved paper(s)" tidak salah jatuh ke intent literature
# (bug prod). Has_saved_papers dicek pemanggil; tanpa paper tersimpan
# di scope -> bukan intent ini (jawaban clarify + CTA di jalur ask).
_ROUTER_SUM_RE = re.compile(
    r"\b(summari[sz]e|summari[sz]ed|ringkas|ikhtisar|resam)\b", re.IGNORECASE)
_ROUTER_SAVED_RE = re.compile(
    r"\b(saved|simpan(?:an)?|disimpan|tersimpan|stored|the papers?|"
    r"paper(?:s)?\s+(?:itu|tersebut|ini))\b", re.IGNORECASE)
# s2ui13b: sebutan "saved paper(s)" TANPA verb summarize, scope punya
# paper tersimpan -> tetap summarize (user implicitly minta itu).
_ROUTER_SAVED_ONLY_RE = re.compile(
    r"\b(saved|simpanan|tersimpan|disimpan)\b[^.?!]*\b(paper|papers|"
    r"jurnal|journal|artikel|literatur|literature)\b", re.IGNORECASE)


def _router_wants_saved_summarize(q: str, has_saved_papers: bool) -> bool:
    """s2ui13: pertanyaan minta ringkasan paper tersimpan (bukan dokumen,
    bukan literature-cari)? Dipakai KEDUA jalur ask (projects._do_ask +
    autopilot_sources._do_ask_project)."""
    if not has_saved_papers:
        return False
    if _ROUTER_SUM_RE.search(q) and _ROUTER_SAVED_RE.search(q):
        return True
    return bool(_ROUTER_SAVED_ONLY_RE.search(q))



# kata tanya/petunjuk umum EN+ID — pertanyaan jelas -> chat (rule).
_ROUTER_CHAT_RE = re.compile(
    r"\b(apa|siapa|bagaimana|kenapa|mengapa|kapan|berapa|which|what|why|how|"
    r"who|when|where|define|jelaskan|explain|tolong|bantu)\b")
# S1W4 FIX2: heuristik topik-research — TANPA kata tanya apa|siapa|kapan|
# mengapa|dimana|how|what|when|why|where (dan tanpa tanda tanya), tanpa
# menyebut dokumen, >=3 kata konten -> literature (jalur utama F1 user
# pemula ID/BM yang menulis topik polos, mis. "pengaruh media sosial ...").
_ROUTER_QWORD_RE = re.compile(
    r"\b(apa|siapa|kapan|mengapa|dimana|kenapa|bagaimana|berapa|how|what|"
    r"when|why|where|who|which|explain|jelaskan|define|tolong|bantu)\b")
_ROUTER_TOPIC_STOP = frozenset({
    "dan", "yang", "di", "ke", "dari", "untuk", "dengan", "adalah", "ini",
    "itu", "pada", "oleh", "the", "a", "an", "on", "of", "in", "to", "and",
    "or", "for", "about", "tentang",
})


def _is_topic_phrase(q: str) -> bool:
    """True bila q (sudah lowercase, URL dibuang) adalah frasa topik polos:
    tanpa kata tanya, tanpa tanda tanya, tanpa sebutan dokumen, dan
    >=3 kata konten (token >=3 huruf, bukan kata fungsi)."""
    if "?" in q or _ROUTER_QWORD_RE.search(q):
        return False
    if any(k in q for k in _ROUTER_DOC):
        return False
    words = [w for w in re.findall(r"[a-z]{3,}", q)
             if w not in _ROUTER_TOPIC_STOP]
    return len(words) >= 3


def _route_intent(question: str,
                  has_docs: bool) -> tuple[str, str, float] | None:
    """Router intent S1 F1. Return (intent, method, confidence).

    Rule keyword dulu (deterministik); ambigu -> ILMU (timeout 3s);
    gagal/timeout/tak ada key -> clarify (bertanya balik, bukan menebak).
    """
    q = (question or "").lower()
    # URL jangan ikut match keyword (mis. '.../paper tentang?' bukan pencarian)
    q = re.sub(r"https?://\S+\.\S*", " ", q)
    q = re.sub(r"www\.\S+", " ", q)
    if (_ROUTER_LIT_RE.search(q)
            or any(k in q for k in _ROUTER_LIT_EXACT)):
        return "literature", "rule", 0.95
    if _ROUTER_ADV_RE.search(q):
        if has_docs:
            return "advisor", "rule", 0.9
        # advisor butuh dokumen — tanpa doc: clarify, bukan tebak
        # S1W4 FIX3: log tanpa isi pertanyaan (privacy) — intent/method/conf/len saja.
        log.info("router intent=clarify method=rule conf=0.90 len=%d",
                 len(q))
        return "clarify", "rule", 0.9
    if any(k in q for k in _ROUTER_DOC):
        if has_docs:
            return "assistant", "rule", 0.9
        return None  # ambigu: minta LLM memutuskan
    # S1W4 FIX2: topik polos tanpa verb-cari/kata tanya -> literature.
    # (dicek sebelum chat-rule; _is_topic_phrase sendiri menolak kata tanya
    # / tanda tanya, jadi pertanyaan jelas tetap jatuh ke chat di bawah.)
    if _is_topic_phrase(q):
        return "literature", "rule", 0.75
    # pertanyaan jelas (kata tanya/tanda tanya) -> chat
    if _ROUTER_CHAT_RE.search(q) or q.strip().endswith("?"):
        return "chat", "rule", 0.85
    return None


def _route_intent_llm(question: str, has_docs: bool) -> tuple[str, str, float]:
    resolved = _route_intent(question, has_docs)
    if resolved is not None:
        return resolved
    if os.environ.get("ILMU_API_KEY"):
        try:
            answer = asyncio.run(asyncio.wait_for(
                _ilmu_classify(question), timeout=ROUTER_LLM_TIMEOUT_S))
            label = answer.strip().lower()
            for i in INTENTS:
                if i in label:
                    if i in ("assistant", "advisor") and not has_docs:
                        break  # butuh dokumen -> clarify
                    return i, "llm", 0.7
        except Exception as ex:  # noqa: BLE001 — degrade ke clarify
            log.warning("router llm degraded (%s: %s)", type(ex).__name__, ex)
        log.info("router intent=clarify method=fallback conf=0.50 len=%d",
                 len(question or ""))
        return "clarify", "fallback", 0.5
    # tanpa key LLM: jangan menebak ambigu -> jalur chat (ask_general
    # punya fallback deterministik sendiri), respons tetap berguna.
    log.info("router intent=chat method=fallback conf=0.50 len=%d",
             len(question or ""))
    return "chat", "fallback", 0.5


# S1b #5: peta kebutuhan deklaratif per intent — teks dari map, bukan tebakan model.
REQUIREMENTS = {
    "advisor": [{"key": "document", "label": "file proposal (PDF/DOCX)"}],
    "assistant": [{"key": "document", "label": "dokumen yang mau kamu tanya"}],
    "literature": [{"key": "topic", "label": "topik riset"}],
    "chat": [],
    "clarify": [{"key": "document", "label": "file/dokumen"},
                {"key": "topic", "label": "topik yang mau dicari"}],
}


def _missing_requirements(intent, has_docs, question="") -> list[dict]:
    """S1b #5: kebutuhan belum terpenuhi untuk intent. advisor/assistant
    tanpa dokumen -> entri document; literature tanpa topik -> entri topic;
    clarify -> kedua entri clarify; selain itu []."""
    if intent in ("advisor", "assistant") and not has_docs:
        return list(REQUIREMENTS[intent])
    if intent == "literature" and not (question or "").strip():
        return list(REQUIREMENTS["literature"])
    if intent == "clarify":
        return list(REQUIREMENTS["clarify"])
    return []


async def _ilmu_classify(question: str) -> str:
    from .research import ilmu_chat
    from .prompt_guard import guard_system_user

    # S1W4 FIX3 (appsec HIGH): question user dibungkus guard_system_user
    # seperti langdetect.py — instruksi classify di system, question sebagai
    # data untrusted ter-fence (BEGIN/END_UNTRUSTED_DATA), bukan mentah.
    system = ("Classify this message into chat|literature|assistant|advisor. "
              "Reply one word only.")
    system, user = guard_system_user(system, question[:4000])
    return await ilmu_chat(
        [{"role": "system", "content": system},
         {"role": "user", "content": user}],
        max_tokens=5)


def _clarify_response(db: OrmSession, sess, question: str,
                      scope_type: str, scope_id: str, missing=None) -> dict:
    """Ragu -> bertanya balik (FE menampilkan tombol pilihan). Kontrak lama
    tetap: session_id/answer/mode/citations + clarify_options baru.

    S1b #5: missing (dari REQUIREMENTS map) ditambahkan ke jawaban +
    field requirements/missing; teks murni dari map, model tidak menebak.
    """
    answer = ("Aku belum yakin maksudmu. Mau apa? (cari literature, "
              "tanya dokumen, evaluasi proposal, atau chat biasa)")
    if missing:
        labels = ", ".join(m["label"] for m in missing)
        answer += (f" Supaya aku bisa bantu, aku butuh: {labels}. "
                   "Unggah dulu, lalu kirim lagi pesanmu.")
    db.add(AskResult(session_id=sess.id, question=question, answer=answer,
                     mode="clarify", citations=[]))
    db.commit()
    return {"session_id": sess.id, "answer": answer, "mode": "clarify",
            "citations": [], "skipped_files": None, "grounded": False,
            "degraded_reason": None, "search_results": [],
            "sources_link": _sources_link(scope_type, scope_id),
            "sources_count": 0, "clarify_options": list(INTENTS),
            "requirements": missing or [],
            "missing": [m["key"] for m in (missing or [])]}


def _summarize_saved_response(db: OrmSession, sess, question: str,
                              scope_type: str, scope_id: str,
                              saved_srcs: list) -> dict:
    """s2ui13 (RUN_ID=s2uifinal-20261207-owl): respons intent summarize atas
    paper tersimpan scope. Reuse layanan ringkasan existing
    (paper_ai.extractive_summary / llm_paper_analysis — SAMA dengan endpoint
    /sources/{sid}/summarize), digabung per-paper jadi jawaban chat.
    Tanpa paper tersimpan -> clarify + CTA cari paper (bukan 400, bukan
    literature). shape respons = kontrak _do_ask (session_id/answer/mode/
    citations/search_results/papers/sources_link/clarify_options)."""
    import asyncio as _aio

    from .paper_ai import (LLM_SUMMARY_TIMEOUT_S, extractive_summary,
                           llm_available, llm_paper_analysis)

    def _blank(**extra) -> dict:
        return {"session_id": sess.id, "citations": [],
                "skipped_files": None, "grounded": False,
                "degraded_reason": None, "search_results": [],
                "sources_link": _sources_link(scope_type, scope_id),
                "sources_count": len(saved_srcs), **extra}

    if not saved_srcs:
        answer = ("Belum ada paper tersimpan di scope ini, jadi belum ada "
                  "yang bisa diringkas. Cari paper dulu lewat chat "
                  "(mis. \"cari paper tentang <topikmu>\") atau Research, "
                  "lalu minta ringkasan lagi.")
        db.add(AskResult(session_id=sess.id, question=question, answer=answer,
                         mode="clarify", citations=[]))
        db.commit()
        return _blank(answer=answer, mode="clarify", papers=[],
                      clarify_options=["literature", "chat"])

    per_paper: list[dict] = []
    for s in saved_srcs[:10]:
        title, abstract = s.title or "", s.abstract or ""
        analysis = None
        if llm_available():
            try:
                analysis = _aio.run(_aio.wait_for(
                    llm_paper_analysis(title, abstract, ""),
                    timeout=LLM_SUMMARY_TIMEOUT_S))
            except Exception:  # noqa: BLE001 — degrade extractive
                analysis = None
        if analysis is None:
            analysis = extractive_summary(title, abstract)
        per_paper.append({"source_id": s.id, "title": title,
                          "year": s.year, "doi": s.doi,
                          "summary": analysis.get("summary")
                          or analysis})
    n = len(per_paper)
    answer = (f"Ringkasan {n} paper tersimpan:\n" +
              "\n\n".join(
                  f"- {p['title']}"
                  f"{' (' + str(p['year']) + ')' if p['year'] else ''}: "
                  f"{(p['summary'] if isinstance(p['summary'], str) else p['summary'].get('objective', ''))[:400]}"
                  for p in per_paper))
    db.add(AskResult(session_id=sess.id, question=question, answer=answer,
                     mode="summarize", citations=[]))
    db.commit()
    return _blank(answer=answer, mode="summarize", papers=per_paper)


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

    # s2ui13 (RUN_ID=s2uifinal-20261207-owl): summarize paper TERSIMPAN.
    # Dicek SEBELUM router intent supaya "summarize the saved paper(s)"
    # tidak salah jatuh ke intent literature (bug prod). Scope project =
    # source project itu; scope workspace = gabungan source project-nya.
    _sum_q = re.sub(r"https?://\S+\.\S*|www\S+", " ",
                    (req.question or "").lower())
    saved_srcs = _scope_sources(db, wid, pid)
    if _router_wants_saved_summarize(_sum_q, bool(saved_srcs)):
        out = _summarize_saved_response(db, sess, req.question, scope_type,
                                        scope_id, saved_srcs)
        out["intent"] = "summarize"
        out["router"] = {"method": "rule", "confidence": 0.95}
        return out
    if (_ROUTER_SUM_RE.search(_sum_q) and _ROUTER_SAVED_RE.search(_sum_q)
            and not saved_srcs):
        out = _summarize_saved_response(db, sess, req.question, scope_type,
                                        scope_id, saved_srcs)  # clarify+CTA
        out["intent"] = "summarize"
        out["router"] = {"method": "rule", "confidence": 0.9}
        return out

    # S1 F1: router intent — chat tunggal (dropdown FE dihapus). Rule dulu,
    # ambigu -> ILMU (timeout 3s), gagal -> clarify (bertanya balik).
    intent, route_method, route_conf = _route_intent_llm(
        req.question, has_docs=bool(docs))
    # S1b #5: requirement map hanya untuk jalur clarify; log tanpa isi
    # pertanyaan (privacy) — tambah missing=<kunci koma> atau "-".
    # Clarify dari rule advisor-tanpa-dokumen: kebutuhan = entri advisor
    # (file proposal), bukan kedua entri clarify generik.
    if intent == "clarify" and not docs and _ROUTER_ADV_RE.search(
            re.sub(r"https?://\S+\.\S*|www\.\S+", " ", (req.question or "").lower())):
        missing = _missing_requirements("advisor", has_docs=False,
                                        question=req.question)
    elif intent == "clarify":
        missing = _missing_requirements(intent, has_docs=bool(docs),
                                        question=req.question)
    else:
        missing = []
    log.info("router intent=%s method=%s conf=%.2f len=%d missing=%s", intent,
             route_method, route_conf, len(req.question or ""),
             ",".join(m["key"] for m in missing) or "-")
    router_meta = {"method": route_method, "confidence": route_conf}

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
    # S1 F1: clarify -> bertanya balik (BUKAN menebak), kontrak lama tetap.
    if intent == "clarify":
        out = _clarify_response(db, sess, req.question, scope_type, scope_id,
                                missing=missing)
        out["intent"] = intent
        out["router"] = router_meta
        return out
    # S1 F1: literature -> search existing (limit 25) + papers; FE lama tetap
    # baca search_results (isi sama), field papers = alias kontrak baru.
    if intent == "literature":
        papers = literature_search(
            req.question, limit=25, context=_scope_context(db, wid, pid))
        n = len(papers)
        answer = (f"Ditemukan {n} paper tentang "
                  f"\"{(req.question or '')[:120]}\".")
        db.add(AskResult(session_id=sess.id, question=req.question,
                         answer=answer, mode="literature", citations=[],
                         search_results=_papers_json(papers)))  # s2ui12: persist papers
        db.commit()
        return {"session_id": sess.id, "answer": answer, "mode": "literature",
                "citations": [], "skipped_files": skipped_files or None,
                "grounded": False, "degraded_reason": None,
                "search_results": papers,
                "sources_link": _sources_link(scope_type, scope_id),
                "sources_count": n, "papers": papers,
                "intent": intent, "router": router_meta}
    # S1 F1: advisor -> evaluasi rubrik server-side atas chunks (perilaku
    # advisor.evaluate; dokumen tak ada -> clarify, sudah dijamin router).
    if intent == "advisor" and all_chunks:
        from .advisor import evaluate as advisor_evaluate

        adv = advisor_evaluate(all_chunks)
        total = len(adv.get("criteria") or [])
        score = adv.get("total_score", 0)
        answer = (f"Evaluasi proposal: {score}/{total} kriteria terpenuhi.")
        db.add(AskResult(session_id=sess.id, question=req.question,
                         answer=answer, mode="advisor", citations=[]))
        db.commit()
        return {"session_id": sess.id, "answer": answer, "mode": "advisor",
                "citations": [], "skipped_files": skipped_files or None,
                "grounded": True, "degraded_reason": None,
                "search_results": [],
                "sources_link": _sources_link(scope_type, scope_id),
                "sources_count": len(_scope_sources(db, wid, pid)),
                "advisor_score": score, "advisor_total": total,
                "intent": intent, "router": router_meta}
    # assistant/chat -> jalur _do_ask existing (ask_question bila ada chunks,
    # ask_general bila kosong); field router ditambahkan di return di bawah.
    if not all_chunks:
        # BUG 2 (TASK-2026-12-03-BUGSITUDEX) / M2: 0 dokumen bukan error —
        # jawab umum via ILMU/llm tanpa konteks dokumen (mode="general",
        # grounded=false), plus hasil literature search (sumber publik,
        # BUKAN dokumen milik scope — citations tetap kosong).
        # M8b B8: user paste link -> ingest URL server-side dulu; konten
        # hasil ingest dipakai sebagai konteks jawaban (bukan 'belum ada
        # dokumen' generik). Gagal ingest -> jawaban jujur.
        ingest_notes: list[dict] = []
        urls = find_urls(req.question)
        if urls:
            for u in urls:
                try:
                    ingest_notes.append(asyncio.run(
                        ingest_url(u, user_id=user.id)))  # F2: cache per-user
                except Exception:  # noqa: BLE001 — ingest gagal -> catat jujur
                    ingest_notes.append({"ok": False, "url": u,
                                         "error": "ingest gagal"})
        # S1b #6: personalisasi prompt (nickname independen personalize_ai)
        # hanya lewat build_personal_context ter-guard.
        from .me import build_personal_context
        personal_ctx = build_personal_context(user)
        result = ask_general(req.question, personal=personal_ctx)
        if ingest_notes:
            result = _answer_with_ingest(req.question, result, ingest_notes)
        # M8b poin 13 + poin 12-15: konteks project (nama + dokumen) untuk
        # relevansi; chat ringkas + deep-link 'Buka di Sources'.
        search_results = literature_search(req.question, context=_scope_context(db, wid, pid))
        citations: list = []
        db.add(AskResult(session_id=sess.id, question=req.question, answer=result["answer"],
                         mode=result["mode"], citations=citations,
                         search_results=_papers_json(search_results)))  # s2ui12
        db.commit()
        return {"session_id": sess.id, "answer": result["answer"], "mode": result["mode"],
                "citations": citations, "skipped_files": skipped_files or None,
                "grounded": result["grounded"],
                "degraded_reason": result["degraded_reason"],
                "search_results": search_results,
                "sources_link": _sources_link(scope_type, scope_id),
                "sources_count": len(search_results),
                "intent": intent, "router": router_meta}
    # S1b #6: teruskan konteks personal ke ask_question (sebelumnya tidak).
    from .me import build_personal_context
    result = ask_question(req.question, all_chunks, build_personal_context(user))
    citations = _citations_with_provenance(result["citations"], provenance)
    db.add(AskResult(session_id=sess.id, question=req.question, answer=result["answer"],
                     mode=result["mode"], citations=citations))
    db.commit()
    return {"session_id": sess.id, "answer": result["answer"], "mode": result["mode"],
            "citations": citations, "skipped_files": skipped_files or None,
            "grounded": True, "degraded_reason": None, "search_results": [],
            "sources_link": _sources_link(scope_type, scope_id),
            "sources_count": len(_scope_sources(db, wid, pid)),
            "intent": intent, "router": router_meta}


@router.post("/workspaces/{wid}/ask")
def ask_workspace(wid: str, req: AskScopedRequest, user: User = Depends(current_user)) -> dict:
    ask_rate_check(user.id)  # M8b-3 F4: rute ber-egress (ingest URL + LLM)
    db = _db()
    try:
        _owned_workspace(db, user, wid)
        return _do_ask(db, user, "workspace", wid, req)
    finally:
        db.close()


@router.post("/workspaces/{wid}/projects/{pid}/ask")
def ask_project(wid: str, pid: str, req: AskScopedRequest, user: User = Depends(current_user)) -> dict:
    ask_rate_check(user.id)  # M8b-3 F4
    db = _db()
    try:
        _owned_project(db, user, wid, pid)
        return _do_ask(db, user, "project", pid, req)
    finally:
        db.close()


# ---- S1b #2: riset terpandu dalam project ----

def _source_out(s: ProjectSource) -> dict:
    """Serialisasi ProjectSource — SATU bentuk untuk list sources existing
    (sources_list) dan research/run (S1b #2). Terjemahan on-read sama pola
    sources_list (fallback jujur, tanpa panggilan jaringan baru di luar
    translate_text existing).
    s2ui7 (RUN_ID=s2ui7-20261207-owl): KONTRAK API TERKUNCI — field
    is_doaj (bool) + venue_h_index (int|None) WAJIB ada; FE menghitung tier
    venue sendiri, BE kirim angka mentah."""
    from .citations import format_all as _fa
    from .langdetect import translate_text

    t_title, t_abstract, lang = s.translated_title, s.translated_abstract, s.language
    if lang and lang != "en" and t_title is None and (s.title or "").strip():
        t_title = translate_text(s.title or "")
    if lang and lang != "en" and t_abstract is None and (s.abstract or "").strip():
        t_abstract = translate_text(s.abstract or "")
    return {"id": s.id, "origin": s.origin, "title": s.title,
            "authors": s.authors or [], "year": s.year,
            "doi": s.doi, "source_url": s.source_url,
            "journal": s.journal, "abstract": s.abstract,
            "language": lang,
            "translated_title": t_title,
            "translated_abstract": t_abstract,
            "credibility": s.credibility,
            "tier": tier_of(s.credibility or 0),
            "citation_count": s.citation_count or 0,
            "relevance": s.relevance,
            "is_doaj": bool(s.is_doaj or False),  # s2ui7 venue indexing (kontrak terkunci)
            "venue_h_index": s.venue_h_index,
            "citations": _fa(s),
            "score_explain": s.score_explain}


def _venue_not_indexed(s: ProjectSource) -> bool:
    """s2ui7 (RUN_ID=s2ui7-20261207-owl): venue tidak terindeks = NOT is_doaj
    DAN (venue_h_index None/0). Baris lama tanpa data dianggap tidak terindeks
    (jujur + konservatif, PRISMA-friendly). Dipakai BOTH sites PRISMA stage
    (sources_prisma + _prisma_summary) — fix class, bukan satu site."""
    return not (s.is_doaj or False) and not (s.venue_h_index or 0)


_VENUE_NOT_INDEXED_REASON = (
    "venue not indexed in major index (DOAJ/OA h-index)")


def _prisma_excluded_reason(s: ProjectSource) -> str:
    """Reason excluded — venue reason DIDAHULUKAN (paper venue-tak-terindeks
    tetap excluded walau credibility >= 75)."""
    if _venue_not_indexed(s):
        return _VENUE_NOT_INDEXED_REASON
    return (f"credibility {s.credibility or 0} < 75 "
            f"(tier {tier_of(s.credibility or 0)})")


def _prisma_stages(srcs: list[ProjectSource]) -> dict[str, list]:
    """Stage PRISMA (gabungan 2 site lama + rule venue s2ui7):
    identified = semua; screened = cred >= 50; included = venue terindeks
    DAN cred >= 75; excluded = sisanya (venue reason didahulukan)."""
    by_stage: dict[str, list] = {"identified": [], "screened": [],
                                 "included": [], "excluded": []}
    for s in srcs:
        cred = s.credibility or 0
        by_stage["identified"].append(s)
        if cred >= 50:
            by_stage["screened"].append(s)
        if cred >= 75 and not _venue_not_indexed(s):
            by_stage["included"].append(s)
        else:
            by_stage["excluded"].append(s)
    return by_stage


def _citation_stats_hist(srcs: list) -> dict[str, int]:
    """s2ui6-BE (RUN_ID=s2uifinal-20261207-owl): histogram citation per tahun
    dari source included — RENTANG PENUH hasil aktual data (min..max tahun
    hasil), bukan hardcode 1993..current. Semua tahun dalam rentang yang ada
    di data muncul (tahun tanpa paper = 0) supaya FE chart tidak melompat.
    Tahun di luar data aktual tidak pernah dikirim."""
    years = [s.year for s in srcs if s.year is not None]
    if not years:
        return {}
    hist: dict[int, int] = {}
    for y in years:
        hist[y] = hist.get(y, 0) + 1
    lo, hi = min(years), max(years)
    return {str(y): hist.get(y, 0) for y in range(lo, hi + 1)}


def _prisma_summary(srcs: list[ProjectSource]) -> dict:
    """Hitung ulang seperti sources_prisma untuk scope project pid:
    stages/counts + citation_stats (#1)."""
    by_stage = _prisma_stages(srcs)
    stages = []
    for name in ("identified", "screened", "included", "excluded"):
        stages.append({
            "stage": name, "count": len(by_stage[name]),
            "exclude_reasons": (
                [_prisma_excluded_reason(s)
                 for s in by_stage["excluded"]] if name == "excluded" else [])})
    citation_stats = _citation_stats_hist(by_stage["included"])
    return {"stages": stages, "citation_stats": citation_stats,
            "counts": {"total": len(srcs)}}


def _paper_dict_credibility(paper: dict) -> int:
    """Skor ProjectSource.credibility — fungsi skor sama dengan jalur save
    paper existing (_paper_credibility -> score_paper), tapi input paper di
    sini dict hasil literature_search (fields: title/doi/year/venue/authors/
    credibility_score). Pakai credibility_score server bila ada; selain itu
    hitung ulang via score_paper dari Paper(title/authors/year/journal/doi)
    persis pola _paper_credibility. Gagal skor -> default 40 (pola lama)."""
    cs = paper.get("credibility_score")
    if isinstance(cs, (int, float)):
        return max(0, min(100, int(cs)))
    try:
        from .credibility import score_paper
        res = score_paper(Paper(
            id="s1b-research-run", title=paper.get("title") or "",
            authors=list(paper.get("authors") or []), year=paper.get("year"),
            citation_count=int(paper.get("citation_count") or 0),
            journal=paper.get("venue") or None, doi=paper.get("doi")))
        return max(0, min(100, int(res.score)))
    except Exception:  # noqa: BLE001 — skor pelengkap, jangan gagalkan run
        return 40


@router.post("/workspaces/{wid}/projects/{pid}/research/run")
def research_run(wid: str, pid: str, req: ResearchRunRequest, user: User = Depends(current_user)) -> dict:
    """S1b #2: riset terpandu — literature_search(title+detail+method) ->
    simpan ProjectSource baru (dedup DOI/judul di project), SATU commit.
    Hasil kosong -> 200 count 0."""
    ask_rate_check(user.id)  # pola route ask existing (egress LLM/search)
    db = _db()
    try:
        scope = _m8b(db, user, wid, pid)  # otorisasi scope, 404 lintas-user
        query = " ".join(x for x in (req.title, req.detail_question, req.method)
                         if x and x.strip()).strip()
        papers = literature_search(query, limit=25,
                                    context=_scope_context(db, wid, pid))
        existing = _scope_sources(db, wid, pid)
        seen_doi = {s.doi for s in existing if s.doi}
        seen_title = {(s.title or "").strip().lower() for s in existing if s.title}
        saved = 0
        try:
            for paper in papers or []:
                doi = paper.get("doi")
                title = (paper.get("title") or "").strip()
                if doi and doi in seen_doi:
                    continue
                if title and title.lower() in seen_title:
                    continue
                db.add(ProjectSource(
                    project_id=pid,
                    origin=paper.get("source") or "manual",
                    title=title, authors=list(paper.get("authors") or []),
                    year=paper.get("year"), doi=doi,
                    source_url=paper.get("url") or None,
                    journal=paper.get("venue") or None,
                    abstract=paper.get("abstract"),
                    language=detect_language(title),
                    credibility=_paper_dict_credibility(paper),
                    is_doaj=bool(paper.get("is_doaj") or False),  # s2ui7 venue indexing
                    venue_h_index=(int(paper["venue_h_index"])
                                   if isinstance(paper.get("venue_h_index"), (int, float))
                                   else None),
                    citation_count=paper.get("citation_count"),
                    relevance=(int(paper["relevance"])
                               if isinstance(paper.get("relevance"), (int, float)) else None),
                    score_explain={"signals": [],
                                   "explanation": "Saved from guided research run (S1b #2)"}))
                seen_doi.add(doi) if doi else None
                if title:
                    seen_title.add(title.lower())
                saved += 1
            db.commit()  # SATU commit di akhir (gagal -> rollback semua)
        except Exception:
            db.rollback()
            raise
        srcs = _scope_sources(db, wid, pid)
        out = [_source_out(s) for s in srcs]
        out.sort(key=lambda x: (x["relevance"] or 0, x["credibility"] or 0), reverse=True)
        return {"query": query, "count": saved, "papers": out,
                "prisma": _prisma_summary(srcs)}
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
                 # s2ui12 (RUN_ID=s2ui12-20261207-owl): papers dipersist —
                 # papers = alias kontrak FE baru, search_results = kontrak
                 # lama. Row lama (NULL) -> list kosong, bukan error.
                 "search_results": r.search_results or [],
                 "papers": r.search_results or [],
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


# ---- M8b (RUN_ID=6f9b461d): poin 12-14 — PRISMA / Sources / Summarize / Citation ----

from .db import Project, ProjectSource, SourceSummary, Workspace  # noqa: E402
from .citations import format_all, FORMATS  # noqa: E402
from .scoring import tier_of  # noqa: E402


class _M8bScope:
    """Helper otorisasi 404-lintas-user + scope workspace/project."""

    def __init__(self, db, user, wid: str | None, pid: str | None):
        self.db, self.user, self.wid, self.pid = db, user, wid, pid
        self.project = None

    def resolve(self):
        if self.pid is not None:
            p = self.db.get(Project, self.pid)
            if p is None:
                raise HTTPException(status_code=404, detail="Project not found")
            ws = self.db.get(Workspace, p.workspace_id)
            if ws is None or ws.user_id != self.user.id:
                raise HTTPException(status_code=404, detail="Project not found")
            self.wid = p.workspace_id
            self.project = p
        elif self.wid is not None:
            ws = self.db.get(Workspace, self.wid)
            if ws is None or ws.user_id != self.user.id:
                raise HTTPException(status_code=404, detail="Workspace not found")
        return self

    def sources(self) -> list[ProjectSource]:
        return _scope_sources(self.db, self.wid, self.pid)


def _m8b(db, user, wid=None, pid=None) -> _M8bScope:
    return _M8bScope(db, user, wid, pid).resolve()


def _m8b_source(db, user, wid, pid, sid) -> ProjectSource:
    scope = _m8b(db, user, wid, pid)
    s = db.get(ProjectSource, sid)
    in_scope = s is not None and s.project_id and db.get(Project, s.project_id) and \
        db.get(Project, s.project_id).workspace_id == scope.wid
    if not in_scope:
        raise HTTPException(status_code=404, detail="Source not found")
    return s


@router.get("/workspaces/{wid}/sources/prisma")
@router.get("/workspaces/{wid}/projects/{pid}/sources/prisma")
def sources_prisma(wid: str, pid: str | None = None,
                   user: User = Depends(current_user)) -> dict:
    """Poin 12-14: PRISMA flow diagram dari source scope workspace/project.

    identified = total source; screened = lolos kredibilitas >= 50;
    included = tier High (>= 75); excluded = sisanya dengan alasan.
    """
    db = _db()
    try:
        srcs = _m8b(db, user, wid, pid).sources()
        # s2ui7: stage logic shared dengan _prisma_summary (fix class) —
        # paper venue-tak-terindeks excluded walau cred >= 75.
        by_stage = _prisma_stages(srcs)
        stages = []
        for name in ("identified", "screened", "included", "excluded"):
            stages.append({
                "stage": name, "count": len(by_stage[name]),
                "exclude_reasons": (
                    [_prisma_excluded_reason(s)
                     for s in by_stage["excluded"]] if name == "excluded" else [])})
        per_source: dict[str, int] = {}
        for s in srcs:
            per_source[s.origin or "manual"] = per_source.get(s.origin or "manual", 0) + 1
        # S1b #1: citation_stats per tahun dari source included (cred>=75,
        # definisi sama seperti stages di atas), urut tahun.
        # s2ui6-BE: rentang penuh dari data aktual (min..max), shared
        # helper dengan _prisma_summary — fix class, bukan satu site.
        citation_stats = _citation_stats_hist(by_stage["included"])
        return {"scope": {"workspace_id": wid, "project_id": pid},
                "stages": stages,
                "per_source": per_source,
                "citation_stats": citation_stats,
                "counts": {"total": len(srcs)}}
    finally:
        db.close()


@router.post("/workspaces/{wid}/sources/{sid}/summarize")
@router.post("/workspaces/{wid}/projects/{pid}/sources/{sid}/summarize")
def sources_summarize(wid: str, sid: str, pid: str | None = None, refresh: bool = False,
                      user: User = Depends(current_user)) -> dict:
    """Poin 14: ringkasan ON-DEMAND (POST) per source, cache per source_id.
    LLM ILMU bila aktif (budget timeout M8B_LLM_TIMEOUT_S); degradasi jujur.
    """
    import asyncio

    from .paper_ai import (LLM_SUMMARY_TIMEOUT_S, extractive_key_data,
                           extractive_summary, llm_available,
                           llm_paper_analysis)

    db = _db()
    try:
        _m8b(db, user, wid, pid)  # otorisasi scope
        s = db.get(ProjectSource, sid)
        if s is None:
            raise HTTPException(status_code=404, detail="Source not found")
        cached = db.scalar(select(SourceSummary).where(
            SourceSummary.source_id == s.id).order_by(
            SourceSummary.created_at.desc()))
        if cached and not refresh:
            out = dict(cached.summary or {})
            out.update(source_id=s.id, cached=True)
            return out
        title, abstract = s.title or "", s.abstract or ""
        mode, degraded, analysis = "extractive", None, None
        if llm_available():
            try:
                analysis = asyncio.run(asyncio.wait_for(
                    llm_paper_analysis(title, abstract, ""), timeout=LLM_SUMMARY_TIMEOUT_S))
            except asyncio.TimeoutError:
                analysis = None
            if analysis is not None:
                mode = "ilmu"
            else:
                degraded = "llm_timeout"
        if analysis is None:
            analysis = {"summary": extractive_summary(title, abstract),
                        "key_data": extractive_key_data(title, abstract)}
        row = SourceSummary(source_id=s.id, mode=mode, summary=analysis,
                            degraded_reason=degraded)
        db.add(row)
        db.commit()
        out = dict(analysis)
        out.update(source_id=s.id, mode=mode, degraded_reason=degraded,
                   cached=False)
        return out
    finally:
        db.close()


@router.get("/workspaces/{wid}/sources/{sid}/citation")
@router.get("/workspaces/{wid}/projects/{pid}/sources/{sid}/citation")
def sources_citation(wid: str, sid: str, pid: str | None = None,
                     user: User = Depends(current_user)) -> dict:
    """Poin 14: citation APA/MLA/IEEE/BibTeX per paper (source)."""
    db = _db()
    try:
        s = _m8b_source(db, user, wid, pid, sid)
        return {"source_id": s.id, "citations": format_all(s)}
    finally:
        db.close()


@router.post("/workspaces/{wid}/sources/{sid}/citation")
@router.post("/workspaces/{wid}/projects/{pid}/sources/{sid}/citation")
def sources_citation_style(wid: str, sid: str, pid: str | None = None,
                           body: dict | None = None,
                           user: User = Depends(current_user)) -> dict:
    """Simpan style pilihan user per paper (opsional, body {\"style\": \"apa\"})."""
    db = _db()
    try:
        s = _m8b_source(db, user, wid, pid, sid)
        style = (body or {}).get("style") or "apa"
        if style not in FORMATS:
            raise HTTPException(status_code=422, detail="style must be apa|mla|ieee|bibtex")
        return {"source_id": s.id, "style": style,
                "citation": FORMATS[style](s)}
    finally:
        db.close()


@router.get("/workspaces/{wid}/sources")
@router.get("/workspaces/{wid}/projects/{pid}/sources")
def sources_list(wid: str, pid: str | None = None,
                 user: User = Depends(current_user)) -> dict:
    """Poin 12-14: daftar source scope (workspace = gabungan project-nya),
    tiap paper: credibility (skor+tier), citation_count, relevansi.
    Serialisasi lewat _source_out — bentuk yang SAMA dengan research/run (#2).
    """
    db = _db()
    try:
        srcs = _m8b(db, user, wid, pid).sources()
        out = [_source_out(s) for s in srcs]
        out.sort(key=lambda x: (x["relevance"] or 0, x["credibility"] or 0), reverse=True)
        return {"scope": {"workspace_id": wid, "project_id": pid},
                "sources": out}
    finally:
        db.close()
