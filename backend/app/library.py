"""W15: Library per-workspace. Library stays user-level (GET /api/files);
workspace_papers links a user's file to one workspace. Every query filters
user_id; foreign/missing ids = 404.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as OrmSession

from .db import SessionLocal, User, Workspace, WorkspaceFile, WorkspacePaper
from .deps import current_user
from .workspace import owned_file

router = APIRouter(prefix="/api", tags=["w15"])


class PaperAttach(BaseModel):
    file_id: str = Field(min_length=1, max_length=64)


def owned_ws(db: OrmSession, user_id: str, wid: str) -> Workspace:
    ws = db.get(Workspace, wid)
    if ws is None or ws.user_id != user_id:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return ws


def workspace_file_ids(user_id: str, wid: str):
    """Subquery: file ids linked to workspace wid for this user."""
    return select(WorkspacePaper.file_id).where(
        WorkspacePaper.workspace_id == wid, WorkspacePaper.user_id == user_id)


def file_out(r: WorkspaceFile) -> dict:
    return {"id": r.id, "name": r.name, "kind": r.kind, "size_bytes": r.size_bytes,
            "source": r.source, "paper_id": r.paper_id,
            "created_at": r.created_at.isoformat() if r.created_at else None}


@router.post("/workspaces/{wid}/papers")
def attach_paper(wid: str, req: PaperAttach, user: User = Depends(current_user)) -> JSONResponse:
    """Idempotent: 201 on new link, 200 {already_attached: true} on repeat."""
    db = SessionLocal()
    try:
        owned_ws(db, user.id, wid)
        f = owned_file(db, user.id, req.file_id)  # 404 if missing / not owned
        db.add(WorkspacePaper(workspace_id=wid, file_id=f.id, user_id=user.id))
        try:
            db.commit()
            code, again = 201, False
        except IntegrityError:  # UNIQUE(workspace_id, file_id) = source of truth (race-safe)
            db.rollback()
            code, again = 200, True
        return JSONResponse({"workspace_id": wid, "file_id": f.id, "already_attached": again},
                            status_code=code)
    finally:
        db.close()


@router.get("/workspaces/{wid}/papers")
def list_papers(wid: str, user: User = Depends(current_user)) -> dict:
    db = SessionLocal()
    try:
        owned_ws(db, user.id, wid)
        rows = db.scalars(select(WorkspaceFile).where(
            WorkspaceFile.user_id == user.id,
            WorkspaceFile.id.in_(workspace_file_ids(user.id, wid)),
        ).order_by(WorkspaceFile.created_at.desc())).all()
        return {"files": [file_out(r) for r in rows]}
    finally:
        db.close()


@router.delete("/workspaces/{wid}/papers/{file_id}")
def detach_paper(wid: str, file_id: str, user: User = Depends(current_user)) -> dict:
    """Unlink only; the file stays in the user's Library."""
    db = SessionLocal()
    try:
        owned_ws(db, user.id, wid)
        link = db.scalar(select(WorkspacePaper).where(
            WorkspacePaper.workspace_id == wid, WorkspacePaper.file_id == file_id,
            WorkspacePaper.user_id == user.id))
        if link is None:
            raise HTTPException(status_code=404, detail="Paper not attached to this workspace")
        db.delete(link)
        db.commit()
        return {"ok": True}
    finally:
        db.close()


@router.delete("/library/{file_id}")
def delete_library_item(file_id: str, user: User = Depends(current_user)) -> dict:
    """M8: hapus SATU item library (paper/hasil research) milik user —
    hard delete: row workspace_files + semua link (workspace_papers,
    documents) + file fisik di disk. Journal topic research klasik
    (topic_journals) tidak tersentuh (dihapus lewat delete workspace/
    account saja). IDOR-safe: 404 bila bukan milik user."""
    from sqlalchemy import delete as sa_delete

    import os

    from .db import Document, WorkspacePaper
    from .workspace import workspace_root

    db = SessionLocal()
    try:
        f = owned_file(db, user.id, file_id)  # 404 bila hilang/bukan milik
        db.execute(sa_delete(Document).where(Document.file_id == file_id))
        db.execute(sa_delete(WorkspacePaper).where(WorkspacePaper.file_id == file_id))
        if f.storage_path:
            try:
                os.unlink(f.storage_path)
            except OSError:
                pass  # file sudah tidak ada di disk; row tetap dihapus
        db.delete(f)
        db.commit()
        return {"ok": True, "file_id": file_id}
    finally:
        db.close()
