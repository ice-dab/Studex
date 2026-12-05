"""W19: Autopilot API routes — the Run and Event Contract
(.lead/w19/spec.md addendum, followed exactly).

- POST /api/projects/{projectId}/autopilot/runs: Idempotency-Key, 202 {runId,
  status:"queued"}; 422 brief; 409 one active run per project.
- GET /api/runs/{runId}: status, current_stage, mode, counters.
- GET /api/runs/{runId}/events?after={seq}&limit=100: cursor idempotent.
- POST /api/runs/{runId}/pause|resume|stop, retry-stage {stage}.
- GET /api/runs/{runId}/artifacts, /api/artifacts/{id}/download.
- GET /api/projects/{projectId}/versions, POST .../versions/{id}/restore.
- GET /api/runs/{runId}/disclosure: AI-use disclosure from the event log.

Security: IDOR -> 404 (run owned via project->workspace->user), rate limit on
run start, brief validation with one-line reasons, no stacktraces in errors.
"""
from __future__ import annotations

import csv
import io
import math
import threading
import time
from collections import defaultdict, deque
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from .db import (
    Artifact,
    AutopilotRun,
    DraftVersion,
    Project,
    ProjectBrief,
    ProjectSource,
    RunEvent,
    SessionLocal,
    Workspace,
    _utcnow,
)
from .deps import current_user

router = APIRouter(prefix="/api", tags=["w19"])

RUN_ACTIVE_STATES = ("queued", "running", "paused")
BRIEF_REQUIRED = ("topic", "language")  # spec: brief wajib topic + language


# ---- pydantic ----


class BriefRequest(BaseModel):
    topic: str | None = Field(default=None, max_length=1000)
    assignment_type: str | None = Field(default=None, max_length=32)
    level: str | None = Field(default=None, max_length=32)
    language: str | None = Field(default=None, max_length=8)
    citation_style: str | None = Field(default=None, max_length=16)
    target_length: int | None = Field(default=None, ge=100, le=100_000)
    notes: str | None = Field(default=None, max_length=5000)


class RetryStageRequest(BaseModel):
    stage: str

    @field_validator("stage")
    @classmethod
    def _stage_enum(cls, v: str) -> str:
        from .autopilot_worker import STAGES

        v = v.strip().lower()
        if v not in STAGES:
            raise ValueError(f"stage must be one of {STAGES}")
        return v


# ---- ownership ----


def _owned_project_by_id(db, user, pid: str) -> Project:
    p = db.get(Project, pid)
    if p is None:
        raise HTTPException(status_code=404, detail="Project not found")
    ws = db.get(Workspace, p.workspace_id)
    if ws is None or ws.user_id != user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    return p


def _owned_run(db, user, run_id: str) -> AutopilotRun:
    run = db.get(AutopilotRun, run_id)
    if run is None or run.user_id != user.id:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


# ---- brief ----


def _brief_from_workspace(ws: Workspace) -> dict[str, Any]:
    return {
        "topic": ws.description or "",  # workspace creation topic answer, not the name
        "assignment_type": ws.type or "",
        "level": ws.level or "",
        "language": ws.output_language or "en",
        "citation_style": ws.citation_style or "apa7",
        "field_of_study": ws.field_of_study or "",
        "notes": "",
    }


def _brief_missing(brief: dict[str, Any]) -> list[str]:
    missing = []
    for k in BRIEF_REQUIRED:
        if not (brief.get(k) or "").strip():
            missing.append(k)
    return missing


def brief_out(b: ProjectBrief) -> dict[str, Any]:
    return {"topic": b.topic, "assignment_type": b.assignment_type,
            "level": b.level, "language": b.language,
            "citation_style": b.citation_style, "target_length": b.target_length,
            "notes": b.notes,
            "updated_at": b.updated_at.isoformat() if b.updated_at else None}


@router.get("/projects/{pid}/brief")
def get_brief(pid: str, user=Depends(current_user)) -> dict:
    db = SessionLocal()
    try:
        p = _owned_project_by_id(db, user, pid)
        b = db.query(ProjectBrief).filter(ProjectBrief.project_id == p.id).first()
        if b is None:
            ws = db.get(Workspace, p.workspace_id)
            auto = _brief_from_workspace(ws) if ws else {}
            missing = _brief_missing(auto)
            return {"brief": auto, "missing_fields": missing,
                    "reason": ("brief incomplete: missing " + ", ".join(missing))
                              if missing else None, "auto_filled": True}
        return {"brief": brief_out(b), "missing_fields": _brief_missing(brief_out(b)),
                "reason": None, "auto_filled": False}
    finally:
        db.close()


@router.put("/projects/{pid}/brief")
def put_brief(pid: str, req: BriefRequest, user=Depends(current_user)) -> dict:
    db = SessionLocal()
    try:
        p = _owned_project_by_id(db, user, pid)
        b = db.query(ProjectBrief).filter(ProjectBrief.project_id == p.id).first()
        if b is None:
            b = ProjectBrief(project_id=p.id)
            db.add(b)
        data = req.model_dump()
        for k, v in data.items():
            if v is not None:
                setattr(b, k, v.strip() if isinstance(v, str) else v)
        db.commit()
        return {"brief": brief_out(b), "missing_fields": _brief_missing(brief_out(b)),
                "reason": None}
    finally:
        db.close()


# ---- create run (Idempotency-Key, 202, 422, 409) ----

RUN_RATE_MAX = 10
RUN_RATE_WINDOW = 3600.0
_run_hits: dict[str, deque] = defaultdict(deque)
_run_hits_lock = threading.Lock()


def _run_rate_limit(user) -> None:
    now = time.monotonic()
    with _run_hits_lock:
        q = _run_hits[user.id]
        while q and now - q[0] >= RUN_RATE_WINDOW:
            q.popleft()
        if len(q) >= RUN_RATE_MAX:
            raise HTTPException(
                status_code=429, detail="Run limit reached for this hour",
                headers={"Retry-After": str(math.ceil(RUN_RATE_WINDOW))})
        q.append(now)


@router.post("/projects/{pid}/autopilot/runs", status_code=202)
def create_run(pid: str, user=Depends(current_user),
               idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")) -> dict:
    db = SessionLocal()
    try:
        p = _owned_project_by_id(db, user, pid)
        _run_rate_limit(user)

        # brief: persisted row, else auto-filled from the workspace (W20 answers)
        b = db.query(ProjectBrief).filter(ProjectBrief.project_id == p.id).first()
        if b is not None:
            brief = brief_out(b)
        else:
            ws = db.get(Workspace, p.workspace_id)
            brief = _brief_from_workspace(ws) if ws else {}
        missing = _brief_missing(brief)
        if missing:
            raise HTTPException(status_code=422, detail={
                "message": "brief incomplete", "missing_fields": missing,
                "reason": "Brief incomplete: missing " + ", ".join(missing)})

        # idempotency FIRST: same project+key returns the SAME run (202, not a dupe),
        # even if that run is now active
        if idempotency_key:
            existing = db.query(AutopilotRun).filter(
                AutopilotRun.project_id == p.id,
                AutopilotRun.idempotency_key == idempotency_key.strip()[:128]).first()
            if existing is not None:
                return {"runId": existing.id, "status": existing.status}

        active = db.query(AutopilotRun).filter(
            AutopilotRun.project_id == p.id,
            AutopilotRun.status.in_(RUN_ACTIVE_STATES)).first()
        if active is not None:
            raise HTTPException(status_code=409, detail={
                "message": "a run is already active for this project",
                "runId": active.id})

        run = AutopilotRun(
            project_id=p.id, workspace_id=p.workspace_id, user_id=user.id,
            status="queued", brief_snapshot=brief, state={},
            idempotency_key=idempotency_key.strip()[:128] if idempotency_key else None)
        db.add(run)
        db.flush()
        ev = RunEvent(run_id=run.id, seq=1, type="run_queued",
                      payload={"mode": "queued", "briefHash": _brief_hash(brief)})
        db.add(ev)
        db.commit()
        return {"runId": run.id, "status": "queued"}
    finally:
        db.close()


def _brief_hash(brief: dict) -> str:
    import hashlib
    import json

    return hashlib.sha256(json.dumps(brief, sort_keys=True).encode()).hexdigest()[:16]


# ---- run status ----


@router.get("/runs/{run_id}")
def get_run(run_id: str, user=Depends(current_user)) -> dict:
    db = SessionLocal()
    try:
        run = _owned_run(db, user, run_id)
        counts = _run_counters(db, run)
        return {"runId": run.id, "projectId": run.project_id,
                "status": run.status, "mode": run.mode,
                "current_stage": run.current_stage,
                "started_at": run.started_at.isoformat() if run.started_at else None,
                "finished_at": run.finished_at.isoformat() if run.finished_at else None,
                "failure_reason": run.failure_reason, **counts}
    finally:
        db.close()


def _run_counters(db, run: AutopilotRun) -> dict:
    events = db.query(func.count(RunEvent.id)).filter(RunEvent.run_id == run.id).scalar() or 0
    sources = db.query(func.count(ProjectSource.id)).filter(
        ProjectSource.run_id == run.id).scalar() or 0
    versions = db.query(func.count(DraftVersion.id)).filter(
        DraftVersion.run_id == run.id).scalar() or 0
    state = run.state or {}
    completed = state.get("completed_stages", [])
    return {"event_count": events, "sources_selected": sources,
            "draft_versions": versions, "stages_completed": len(completed)}


# ---- events (cursor idempotent) ----


@router.get("/runs/{run_id}/events")
def get_events(run_id: str, user=Depends(current_user),
               after: int = Query(default=0, ge=0),
               limit: int = Query(default=100, ge=1, le=100)) -> dict:
    db = SessionLocal()
    try:
        run = _owned_run(db, user, run_id)
        rows = db.query(RunEvent).filter(
            RunEvent.run_id == run.id, RunEvent.seq > after
        ).order_by(RunEvent.seq).limit(limit + 1).all()
        has_more = len(rows) > limit
        rows = rows[:limit]
        events = [{
            "eventId": r.id, "runId": r.run_id, "seq": r.seq,
            "at": r.created_at.isoformat() if r.created_at else None,
            "type": r.type, "stage": r.stage, "activityId": r.activity_id,
            "payload": r.payload or {},
        } for r in rows]
        next_cursor = rows[-1].seq if rows else after
        done = (not has_more) and run.status in ("completed", "failed", "stopped")
        return {"events": events, "nextCursor": next_cursor, "done": done}
    finally:
        db.close()


# ---- control: pause / resume / stop ----


def _emit_control(db, run, expect, status: str, events: list[str],
                  finished: bool = False) -> None:
    """Emit control events transactionally, retrying on run_events seq race
    (route vs worker thread both compute max(seq)+1 -> UNIQUE run_id+seq).
    K1: run_paused/run_resumed di-emit ROUTE (transisi terlihat selalu);
    pause mid-stage tidak pernah sampai loop boundary worker (fast-mode)."""
    from sqlalchemy.exc import IntegrityError

    from .autopilot_worker import _emit

    for _ in range(6):
        try:
            if not expect(run.status):
                raise HTTPException(
                    status_code=409,
                    detail=f"cannot change a run in status '{run.status}'")
            run.status = status
            if finished:
                run.finished_at = _utcnow()
            for t in events:
                _emit(db, run, t, payload={"actor": "user"})
            db.commit()
            return
        except IntegrityError:
            # worker committed an event between our SELECT max(seq) and
            # INSERT — rollback, re-read, retry with a fresh seq.
            db.rollback()
            db.refresh(run)
    raise HTTPException(status_code=500, detail="run busy; retry the request")


@router.post("/runs/{run_id}/pause")
def pause_run(run_id: str, user=Depends(current_user)) -> dict:
    db = SessionLocal()
    try:
        run = _owned_run(db, user, run_id)
        _emit_control(db, run, expect=lambda s: s == "running", status="paused",
                      events=["run_paused"])
        return {"runId": run.id, "status": "paused"}
    finally:
        db.close()


@router.post("/runs/{run_id}/resume")
def resume_run(run_id: str, user=Depends(current_user)) -> dict:
    db = SessionLocal()
    try:
        run = _owned_run(db, user, run_id)
        _emit_control(db, run, expect=lambda s: s == "paused", status="running",
                      events=["run_resumed"])
        return {"runId": run.id, "status": "running"}
    finally:
        db.close()


@router.post("/runs/{run_id}/stop")
def stop_run(run_id: str, user=Depends(current_user)) -> dict:
    db = SessionLocal()
    try:
        run = _owned_run(db, user, run_id)
        _emit_control(db, run,
                      expect=lambda s: s in RUN_ACTIVE_STATES, status="stopped",
                      events=["run_stop_requested", "run_stopped"], finished=True)
        return {"runId": run.id, "status": "stopped"}
    finally:
        db.close()


# ---- retry-stage ----


@router.post("/runs/{run_id}/retry-stage")
def retry_stage(run_id: str, req: RetryStageRequest, user=Depends(current_user)) -> dict:
    db = SessionLocal()
    try:
        run = _owned_run(db, user, run_id)
        if run.status != "failed":
            raise HTTPException(status_code=409, detail="retry-stage requires a failed run")
        state = dict(run.state or {})
        completed = state.get("completed_stages", [])
        # remove this stage (and every stage after it) so the worker re-runs it
        idx = STAGES_INDEX.get(req.stage, len(completed))
        state["completed_stages"] = [s for s in completed if STAGES_INDEX.get(s, 99) < idx]
        # re-run of verify must also invalidate later stages only; earlier output kept
        run.state = state
        run.status = "queued"
        run.failure_reason = None
        from .autopilot_worker import _emit

        _emit(db, run, "stage_retry_requested", stage=req.stage, payload={
            "stage": req.stage, "actor": "user"})
        db.commit()
        return {"runId": run.id, "status": "queued", "retry_stage": req.stage}
    finally:
        db.close()


from .autopilot_worker import STAGES  # noqa: E402

STAGES_INDEX = {s: i for i, s in enumerate(STAGES)}


# ---- artifacts ----


@router.get("/runs/{run_id}/artifacts")
def list_artifacts(run_id: str, user=Depends(current_user)) -> dict:
    db = SessionLocal()
    try:
        run = _owned_run(db, user, run_id)
        rows = db.query(Artifact).filter(Artifact.run_id == run.id).order_by(
            Artifact.created_at).all()
        return {"artifacts": [
            {"id": a.id, "run_id": a.run_id, "kind": a.kind, "name": a.name,
             "mime": a.mime, "size": len(a.content or b""),
             "created_at": a.created_at.isoformat() if a.created_at else None}
            for a in rows]}
    finally:
        db.close()


@router.get("/artifacts/{aid}/download")
def download_artifact(aid: str, user=Depends(current_user)) -> Response:
    db = SessionLocal()
    try:
        a = db.get(Artifact, aid)
        if a is None:
            raise HTTPException(status_code=404, detail="Artifact not found")
        run = db.get(AutopilotRun, a.run_id)
        if run is None or run.user_id != user.id:
            raise HTTPException(status_code=404, detail="Artifact not found")
        return Response(
            content=a.content or b"", media_type=a.mime or "application/octet-stream",
            headers={"Content-Disposition": f'attachment; filename="{a.name}"'})
    finally:
        db.close()


# ---- versions ----


@router.get("/projects/{pid}/versions")
def list_versions(pid: str, user=Depends(current_user)) -> dict:
    db = SessionLocal()
    try:
        p = _owned_project_by_id(db, user, pid)
        rows = db.query(DraftVersion).filter(DraftVersion.project_id == p.id).order_by(
            DraftVersion.version).all()
        return {"versions": [
            {"id": v.id, "version": v.version, "label": v.label,
             "run_id": v.run_id, "created_at": v.created_at.isoformat() if v.created_at else None}
            for v in rows]}
    finally:
        db.close()


class RestoreRequest(BaseModel):
    content: str | None = Field(default=None, max_length=200_000)


@router.post("/projects/{pid}/versions/{vid}/restore", status_code=201)
def restore_version(pid: str, vid: str, user=Depends(current_user)) -> dict:
    """Restore = append a NEW user_edit version with the old content.
    Autopilot never destroys earlier versions; neither does restore."""
    db = SessionLocal()
    try:
        p = _owned_project_by_id(db, user, pid)
        v = db.get(DraftVersion, vid)
        if v is None or v.project_id != p.id:
            raise HTTPException(status_code=404, detail="Version not found")
        nxt = (db.query(func.max(DraftVersion.version)).filter(
            DraftVersion.project_id == p.id).scalar() or 0) + 1
        nv = DraftVersion(project_id=p.id, run_id=v.run_id, version=nxt,
                          label="user_edit", content=v.content)
        db.add(nv)
        db.commit()
        return {"id": nv.id, "version": nv.version, "label": "user_edit",
                "restored_from": v.id}
    finally:
        db.close()


@router.get("/projects/{pid}/versions/{vid}")
def get_version(pid: str, vid: str, user=Depends(current_user)) -> dict:
    db = SessionLocal()
    try:
        p = _owned_project_by_id(db, user, pid)
        v = db.get(DraftVersion, vid)
        if v is None or v.project_id != p.id:
            raise HTTPException(status_code=404, detail="Version not found")
        return {"id": v.id, "version": v.version, "label": v.label,
                "content": v.content,
                "created_at": v.created_at.isoformat() if v.created_at else None}
    finally:
        db.close()


@router.put("/projects/{pid}/draft")
def save_user_draft(pid: str, body: dict, user=Depends(current_user)) -> dict:
    """User edits autosave: append a user_edit version (history preserved)."""
    content = (body or {}).get("content")
    if not isinstance(content, str) or not content.strip():
        raise HTTPException(status_code=422, detail="content must be a non-empty string")
    db = SessionLocal()
    try:
        p = _owned_project_by_id(db, user, pid)
        nxt = (db.query(func.max(DraftVersion.version)).filter(
            DraftVersion.project_id == p.id).scalar() or 0) + 1
        nv = DraftVersion(project_id=p.id, version=nxt, label="user_edit",
                          content=content[:200_000])
        db.add(nv)
        db.commit()
        return {"id": nv.id, "version": nv.version, "label": "user_edit"}
    finally:
        db.close()


# ---- disclosure ----


@router.get("/runs/{run_id}/disclosure")
def disclosure(run_id: str, user=Depends(current_user), format: str = "md") -> dict:
    db = SessionLocal()
    try:
        run = _owned_run(db, user, run_id)
        events = db.query(RunEvent).filter(RunEvent.run_id == run.id).order_by(
            RunEvent.seq).all()
        lines = [
            "# AI-use disclosure", "",
            f"- Run: {run.id}",
            f"- Mode: {run.mode}",
            f"- Started: {run.started_at.isoformat() if run.started_at else '-'}",
            f"- Finished: {run.finished_at.isoformat() if run.finished_at else '-'}",
            f"- Stages completed: {(run.state or {}).get('completed_stages', [])}",
            "",
            "## Event log", "",
        ]
        for e in events:
            stage = f" [{e.stage}]" if e.stage else ""
            lines.append(f"- seq {e.seq} ({e.type}){stage}")
        sources = db.query(func.count(ProjectSource.id)).filter(
            ProjectSource.run_id == run.id).scalar() or 0
        verify = (run.state or {}).get("verify") or {}
        lines += ["", "## Verification", "",
                  f"- Sources selected: {sources}",
                  f"- Citations verified: {verify.get('verified', 0)}",
                  f"- Claims flagged: {verify.get('flagged', 0)}", "",
                  "Generated by Studex autopilot from the immutable run event log."]
        content = "\n".join(lines)
        if format == "artifact":
            a = Artifact(run_id=run.id, kind="disclosure_md", name="disclosure.md",
                         mime="text/markdown", content=content.encode("utf-8"))
            db.add(a)
            db.commit()
            return {"artifact_id": a.id}
        return {"content": content, "runId": run.id}
    finally:
        db.close()
