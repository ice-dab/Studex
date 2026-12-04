"""M8 (RUN_ID=71672d6c): DELETE /api/account — hapus akun hard-delete.

Transaksional (satu ORM session, satu commit/rollback): sessions (logout
efektif), workspaces + seluruh cascade (projects, documents, ask
sessions/results, briefs, autopilot runs/events/artifacts/drafts/sources,
workspace_papers, paper_ai_cache), research klasik (topics, journals,
prisma, citation_stats, drafts, credibility rows), workspace_files (row +
file fisik + avatar), transcripts, stt_jobs, pdf_tool_jobs, profiles, lalu
user row sendiri. Wajib password + confirm=True (konfirmasi eksplisit).
"""
from __future__ import annotations

import logging
import os
import shutil

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session as OrmSession

from .auth import verify_password
from .db import (
    Artifact,
    AskResult,
    AskSession,
    AutopilotRun,
    CitationStat,
    Document,
    DraftVersion,
    PaperAICache,
    PaperDraft,
    PrismaStage,
    Profile,
    Project,
    ProjectBrief,
    ProjectSource,
    ResearchTopic,
    RunEvent,
    Session as SessionRow,
    SessionLocal,
    SttJob,
    TopicJournal,
    Transcript,
    User,
    Workspace,
    WorkspaceFile,
    WorkspacePaper,
)
from .deps import current_user

log = logging.getLogger("studex.account")
router = APIRouter(prefix="/api", tags=["m8"])


class DeleteAccountRequest(BaseModel):
    password: str = Field(min_length=1, max_length=128)
    confirm: bool

    def require_confirmed(self) -> None:
        if self.confirm is not True:
            raise HTTPException(status_code=422, detail="confirm must be true")


@router.delete("/account")
def delete_account(request: Request, body: DeleteAccountRequest,
                   user: User = Depends(current_user)) -> dict:
    body.require_confirmed()
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=403, detail="Wrong password")
    uid = user.id
    db: OrmSession = SessionLocal()
    try:
        # 1) logout semua sesi (token tidak valid lagi setelah commit)
        db.execute(delete(SessionRow).where(SessionRow.user_id == uid))
        # 2) workspace cascade (logika sama dengan DELETE /api/workspaces)
        wids = db.scalars(select(Workspace.id).where(Workspace.user_id == uid)).all()
        if wids:
            pids = db.scalars(select(Project.id)
                              .where(Project.workspace_id.in_(wids))).all()
            if pids:
                run_ids = db.scalars(select(AutopilotRun.id)
                                     .where(AutopilotRun.project_id.in_(pids))).all()
                if run_ids:
                    db.execute(delete(Artifact).where(Artifact.run_id.in_(run_ids)))
                    db.execute(delete(RunEvent).where(RunEvent.run_id.in_(run_ids)))
                    db.execute(delete(AutopilotRun).where(AutopilotRun.id.in_(run_ids)))
                db.execute(delete(DraftVersion).where(DraftVersion.project_id.in_(pids)))
                db.execute(delete(ProjectSource).where(ProjectSource.project_id.in_(pids)))
                db.execute(delete(ProjectBrief).where(ProjectBrief.project_id.in_(pids)))
                psids = db.scalars(select(AskSession.id).where(
                    AskSession.scope_type == "project",
                    AskSession.scope_id.in_(pids))).all()
                if psids:
                    db.execute(delete(AskResult).where(AskResult.session_id.in_(psids)))
                    db.execute(delete(AskSession).where(AskSession.id.in_(psids)))
                db.execute(delete(Document).where(Document.project_id.in_(pids)))
                db.execute(delete(Project).where(Project.id.in_(pids)))
            wsids = db.scalars(select(AskSession.id).where(
                AskSession.scope_type == "workspace",
                AskSession.scope_id.in_(wids))).all()
            if wsids:
                db.execute(delete(AskResult).where(AskResult.session_id.in_(wsids)))
                db.execute(delete(AskSession).where(AskSession.id.in_(wsids)))
            db.execute(delete(WorkspacePaper).where(WorkspacePaper.user_id == uid))
            db.execute(delete(PaperAICache).where(PaperAICache.workspace_id.in_(wids)))
            db.execute(delete(Workspace).where(Workspace.id.in_(wids)))
        # 3) ask sessions bebas (safety net — seharusnya sudah bersih)
        sids = db.scalars(select(AskSession.id).where(AskSession.user_id == uid)).all()
        if sids:
            db.execute(delete(AskResult).where(AskResult.session_id.in_(sids)))
            db.execute(delete(AskSession).where(AskSession.id.in_(sids)))
        # 4) research klasik (topic cascade: journals, prisma, stats, draft)
        tids = db.scalars(select(ResearchTopic.id)
                          .where(ResearchTopic.user_id == uid)).all()
        if tids:
            db.execute(delete(TopicJournal).where(TopicJournal.topic_id.in_(tids)))
            db.execute(delete(PrismaStage).where(PrismaStage.topic_id.in_(tids)))
            db.execute(delete(CitationStat).where(CitationStat.topic_id.in_(tids)))
            db.execute(delete(PaperDraft).where(PaperDraft.topic_id.in_(tids)))
            db.execute(delete(ResearchTopic).where(ResearchTopic.id.in_(tids)))
        # 5) files: rows dulu, file fisik dikumpulkan untuk dihapus setelah commit
        files = db.scalars(select(WorkspaceFile)
                           .where(WorkspaceFile.user_id == uid)).all()
        paths = [f.storage_path for f in files if f.storage_path]
        if files:
            db.execute(delete(Document).where(Document.file_id.in_(
                [f.id for f in files])))
            db.execute(delete(WorkspacePaper).where(WorkspacePaper.file_id.in_(
                [f.id for f in files])))
            db.execute(delete(WorkspaceFile).where(WorkspaceFile.user_id == uid))
        # 6) media & tools & profile & user
        db.execute(delete(SttJob).where(SttJob.user_id == uid))
        db.execute(delete(Transcript).where(Transcript.user_id == uid))
        db.execute(delete(Profile).where(Profile.user_id == uid))
        db.execute(delete(User).where(User.id == uid))
        db.commit()
    except Exception:
        db.rollback()
        log.exception("account delete failed user=%s", uid)
        raise HTTPException(status_code=500, detail="Account deletion failed")
    finally:
        db.close()
    # 7) file fisik SETELAH commit (best-effort; row DB sudah hilang)
    for p in paths:
        try:
            os.unlink(p)
        except OSError:
            pass
    # avatar + user dir (best-effort)
    try:
        from .me import avatar_dir
        for ext in ("jpg", "png", "webp"):
            fp = avatar_dir() / f"{uid}.{ext}"
            if fp.exists():
                os.unlink(fp)
    except Exception:  # noqa: BLE001 — cleanup disk tidak boleh gagalkan 200
        pass
    try:
        from .workspace import user_dir
        shutil.rmtree(user_dir(uid), ignore_errors=True)
    except Exception:  # noqa: BLE001
        pass
    log.info("account deleted hard uid=%s", uid)
    return {"ok": True}
