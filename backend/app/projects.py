"""Wave 7: workspace -> project hierarchy + persisted ask routes.

Ownership chain: workspace.user_id == user; project.workspace_id == wid.
Cross-user access = 404. Retrieval reuses research_assistant (doc_chunks,
bm25_rank, ask_question) with per-chunk project/file provenance.
"""
from __future__ import annotations

import os
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as OrmSession

from .db import (
    AskResult,
    AskSession,
    Document,
    Project,
    SessionLocal,
    User,
    Workspace,
    WorkspaceFile,
)
from .deps import current_user
from .research_assistant import ask_question, doc_chunks
from .workspace import owned_file, save_file_handle, validate_ext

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
    return {"id": ws.id, "name": ws.name,
            "created_at": ws.created_at.isoformat() if ws.created_at else None,
            "project_count": project_count}


def _proj_out(p: Project, document_count: int, session_count: int) -> dict[str, Any]:
    return {"id": p.id, "name": p.name,
            "created_at": p.created_at.isoformat() if p.created_at else None,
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
    db = _db()
    try:
        rows = db.scalars(select(Workspace).where(Workspace.user_id == user.id)
                          .order_by(Workspace.created_at)).all()
        if not rows:  # auto-create default, idempotent
            ws = Workspace(user_id=user.id, name="My Workspace")
            db.add(ws)
            db.commit()
            db.refresh(ws)
            rows = [ws]
        counts = {
            wid: db.scalar(select(func.count()).select_from(Project)
                           .where(Project.workspace_id == wid)) or 0
            for wid in (w.id for w in rows)
        }
        return {"workspaces": [_ws_out(w, counts[w.id]) for w in rows]}
    finally:
        db.close()


@router.post("/workspaces", status_code=201)
def create_workspace(req: NameRequest, user: User = Depends(current_user)) -> dict:
    db = _db()
    try:
        ws = Workspace(user_id=user.id, name=req.name.strip()[:200])
        db.add(ws)
        db.commit()
        db.refresh(ws)
        return _ws_out(ws, 0)
    finally:
        db.close()


@router.patch("/workspaces/{wid}")
def rename_workspace(wid: str, req: NameRequest, user: User = Depends(current_user)) -> dict:
    db = _db()
    try:
        ws = _owned_workspace(db, user, wid)
        ws.name = req.name.strip()[:200]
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
def rename_project(wid: str, pid: str, req: NameRequest, user: User = Depends(current_user)) -> dict:
    db = _db()
    try:
        p = _owned_project(db, user, wid, pid)
        p.name = req.name.strip()[:200]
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


def _do_ask(db: OrmSession, user: User, scope_type: str, scope_id: str,
            req: AskScopedRequest) -> dict:
    if req.session_id:
        sess = db.get(AskSession, req.session_id)
        if (sess is None or sess.user_id != user.id
                or sess.scope_type != scope_type or sess.scope_id != scope_id):
            raise HTTPException(status_code=404, detail="Session not found")
    else:
        sess = AskSession(user_id=user.id, scope_type=scope_type, scope_id=scope_id,
                          title=req.question.strip()[:120])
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
    if not docs:
        raise HTTPException(status_code=400, detail="No documents in scope")

    all_chunks = []
    provenance: dict[int, tuple] = {}
    seg_offset = 0
    for f, p in docs:
        try:
            chunks = doc_chunks(f)
        except HTTPException:
            continue  # unsupported/corrupt doc: skip, don't fail the ask
        for c in chunks:
            provenance[seg_offset + c.segment_index] = (p, f)
            c.segment_index = seg_offset + c.segment_index  # renumber globally
        seg_offset += len(chunks)
        all_chunks.extend(chunks)
    if not all_chunks:
        raise HTTPException(status_code=400, detail="No documents in scope")

    result = ask_question(req.question, all_chunks)
    citations = _citations_with_provenance(result["citations"], provenance)
    db.add(AskResult(session_id=sess.id, question=req.question, answer=result["answer"],
                     mode=result["mode"], citations=citations))
    db.commit()
    return {"session_id": sess.id, "answer": result["answer"], "mode": result["mode"],
            "citations": citations}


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
         "created_at": s.created_at.isoformat() if s.created_at else None,
         "result_count": counts[s.id]}
        for s in rows
    ]}


@router.get("/workspaces/{wid}/ask/sessions")
def workspace_sessions(wid: str, user: User = Depends(current_user)) -> dict:
    db = _db()
    try:
        _owned_workspace(db, user, wid)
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
