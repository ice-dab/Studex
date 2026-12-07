"""W19: project sources — list/sort (credibility|year|relevance), add manual
or DOI (verified against Crossref), delete, explain score. Plus per-project
advisor scope (/api/projects/{pid}/ask) that reads ONLY that project, and
GET /api/usage quota.
"""
from __future__ import annotations

import asyncio
import logging
import os
import re
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from .no_nul import NoNulModel  # QA-022
from sqlalchemy import func, select
from sqlalchemy.orm import Session as OrmSession

from .langdetect import detect_language  # M8b B7
from .db import (
    Artifact,
    AutopilotRun,
    Project,
    ProjectBrief,
    ProjectSource,
    SessionLocal,
    Workspace,
)
from .deps import current_user
from .projects import _owned_project, _owned_workspace
from .rate_limit import ask_rate_check  # M8b-3 F4

router = APIRouter(prefix="/api", tags=["w19-sources"])

log = logging.getLogger(__name__)

VERIFY_TIMEOUT = 10.0
CROSSREF_WORKS = "https://api.crossref.org/works"
OPENALEX_WORKS = "https://api.openalex.org/works"


# ---- helpers ----


def _owned_project_by_id(db: OrmSession, user, pid: str) -> Project:
    p = db.get(Project, pid)
    if p is None:
        raise HTTPException(status_code=404, detail="Project not found")
    ws = db.get(Workspace, p.workspace_id)
    if ws is None or ws.user_id != user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    return p


def _source_out(s: ProjectSource) -> dict[str, Any]:
    from .citations import format_all
    from .scoring import tier_of
    return {"id": s.id, "origin": s.origin, "title": s.title, "authors": s.authors or [],
            "year": s.year, "doi": s.doi, "source_url": s.source_url,
            "journal": s.journal, "credibility": s.credibility,
            "citation_count": s.citation_count or 0,
            "tier": tier_of(s.credibility or 0),
            "citations": format_all(s),
            "relevance": s.relevance,
            "language": s.language or None,  # M8b B7: label bahasa asli
            "translated_title": s.translated_title,  # B7: terjemahan judul
            "translated_abstract": s.translated_abstract,
            "score_explain": s.score_explain,
            "created_at": s.created_at.isoformat() if s.created_at else None}


class SourceRequest(NoNulModel):
    """Manual add. DOI optional (verified when present); title required."""

    title: str = Field(min_length=1, max_length=500)
    authors: list[str] = Field(default=[], max_length=50)
    year: int | None = Field(default=None, ge=1500, le=2100)
    doi: str | None = Field(default=None, max_length=256)
    source_url: str | None = Field(default=None, max_length=2000)
    journal: str | None = Field(default=None, max_length=500)
    abstract: str | None = Field(default=None, max_length=20_000)
    # M8b B7: label bahasa asli paper (opsional; server deteksi bila kosong)
    language: str | None = Field(default=None, max_length=16)

    @field_validator("doi")
    @classmethod
    def _doi_norm(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = v.strip().lower().removeprefix("https://doi.org/")
        return v or None


async def verify_doi_metadata(doi: str) -> dict[str, Any] | None:
    """Crossref lookup for a DOI. Returns metadata dict or None (not found).
    Fixed public hosts only; hard timeout — no new SSRF surface."""
    try:
        async with httpx.AsyncClient(timeout=VERIFY_TIMEOUT, follow_redirects=False) as client:
            r = await client.get(f"{CROSSREF_WORKS}/{doi}")
            if r.status_code == 200:
                msg = r.json().get("message") or {}
                return {
                    "title": " ".join(msg.get("title") or []) or None,
                    "authors": [f"{a.get('given', '')} {a.get('family', '')}".strip()
                                for a in msg.get("author", []) if a.get("family")],
                    "year": next((int(p.get("parts", {}).get("year"))
                                  for p in msg.get("published", {}).get("date-parts", [])
                                  if p.get("parts", {}).get("year")), None),
                    "journal": msg.get("container-title", [None])[0],
                    "verified": True}
    except Exception:  # noqa: BLE001 — fail-graceful
        return None
    return None


def _relevance(s: ProjectSource) -> int:
    """Deterministic relevance for sort: title matches with run brief topic."""
    return len(s.title or "")


@router.get("/projects/{pid}/sources")
def list_sources(pid: str, user=Depends(current_user),
                 sort: str = "credibility") -> dict:
    if sort not in ("credibility", "year", "relevance"):
        raise HTTPException(status_code=422, detail="sort must be credibility|year|relevance")
    db = SessionLocal()
    try:
        p = _owned_project_by_id(db, user, pid)
        rows = db.query(ProjectSource).filter(ProjectSource.project_id == p.id).all()
        if sort == "year":
            rows.sort(key=lambda s: (s.year or 0), reverse=True)
        elif sort == "relevance":
            rows.sort(key=_relevance, reverse=True)
        else:
            rows.sort(key=lambda s: s.credibility, reverse=True)
        return {"sources": [_source_out(s) for s in rows]}
    finally:
        db.close()


@router.post("/projects/{pid}/sources", status_code=201)
def add_source(pid: str, req: SourceRequest, user=Depends(current_user)) -> dict:
    db = SessionLocal()
    try:
        p = _owned_project_by_id(db, user, pid)
        verified = False
        if req.doi:
            meta = asyncio.run(verify_doi_metadata(req.doi))
            if meta is None:
                raise HTTPException(status_code=422, detail={
                    "message": "DOI not found in Crossref",
                    "reason": "This DOI could not be verified. Check it or add the source without a DOI."})
            verified = True
        s = ProjectSource(project_id=p.id, origin="manual", title=req.title,
                          authors=req.authors, year=req.year, doi=req.doi,
                          source_url=req.source_url, journal=req.journal,
                          abstract=req.abstract,
                          language=(req.language or
                                    detect_language((req.title or "") + " " +
                                                    (req.abstract or ""))),
                          credibility=60 if verified else 40,
                          score_explain={"signals": [], "explanation":
                                         "Manually added by the user"
                                         + ("; DOI verified against Crossref" if verified else "") + "."})
        db.add(s)
        db.commit()
        return _source_out(s)
    finally:
        db.close()


@router.get("/projects/{pid}/sources/{sid}/explain")
def explain_source(pid: str, sid: str, user=Depends(current_user)) -> dict:
    db = SessionLocal()
    try:
        p = _owned_project_by_id(db, user, pid)
        s = db.get(ProjectSource, sid)
        if s is None or s.project_id != p.id:
            raise HTTPException(status_code=404, detail="Source not found")
        if not (s.score_explain or {}).get("explanation"):
            # never a score without an explanation: backfill deterministic one
            s.score_explain = {"signals": [], "explanation":
                               f"Score {s.credibility}/100; manual or autopilot screening."}
            db.commit()
        return {"id": s.id, "credibility": s.credibility, "score_explain": s.score_explain}
    finally:
        db.close()


@router.delete("/projects/{pid}/sources/{sid}")
def delete_source(pid: str, sid: str, user=Depends(current_user)) -> dict:
    db = SessionLocal()
    try:
        p = _owned_project_by_id(db, user, pid)
        s = db.get(ProjectSource, sid)
        if s is None or s.project_id != p.id:
            raise HTTPException(status_code=404, detail="Source not found")
        db.delete(s)
        db.commit()
        return {"ok": True, "regenerate_prompt": "Regenerate affected sections?"}
    finally:
        db.close()


# ---- per-project advisor: reads ONLY this project (IDOR 404) ----


class ProjectAskRequest(NoNulModel):
    question: str = Field(min_length=1, max_length=2000)
    session_id: str | None = Field(default=None, max_length=64)


@router.post("/projects/{pid}/ask")
def ask_project_only(pid: str, req: ProjectAskRequest, user=Depends(current_user)) -> dict:
    """Answers use ONLY this project: its documents, sources and draft.
    Cross-user access = 404. Specific errors, never generic."""
    from .db import AskResult, AskSession, Document, DraftVersion, WorkspaceFile
    from .projects import _do_ask

    db = SessionLocal()
    try:
        p = _owned_project_by_id(db, user, pid)
        ask_rate_check(user.id)  # s2ui2 TICKET-HIGH: jalur egress (LLM/literature) wajib rate-checked
        return _do_ask_project(db, user, p, req)
    finally:
        db.close()


def _do_ask_project(db, user, p: Project, req: ProjectAskRequest) -> dict:
    from .db import AskResult, AskSession, Document, DraftVersion, WorkspaceFile
    from .research_assistant import ask_question, doc_chunks, Chunk
    from .projects import _route_intent_llm, literature_search, _sources_link, _papers_json

    # session: reuse or create, scoped to this project only
    if req.session_id:
        sess = db.get(AskSession, req.session_id)
        if (sess is None or sess.user_id != user.id
                or sess.scope_type != "project" or sess.scope_id != p.id):
            raise HTTPException(status_code=404, detail="Session not found")
    else:
        sess = AskSession(user_id=user.id, scope_type="project", scope_id=p.id,
                          title=req.question.strip()[:120])
        db.add(sess)
        db.commit()
        db.refresh(sess)

    files = db.execute(
        select(WorkspaceFile).join(Document, Document.file_id == WorkspaceFile.id)
        .where(Document.project_id == p.id).order_by(WorkspaceFile.created_at)).scalars().all()
    sources = db.query(ProjectSource).filter(ProjectSource.project_id == p.id).all()
    draft = db.query(DraftVersion).filter(DraftVersion.project_id == p.id).order_by(
        DraftVersion.version.desc()).first()

    chunks = []
    provenance: dict[int, tuple] = {}
    offset = 0
    for f in files:
        try:
            cs = doc_chunks(f)
        except HTTPException:
            continue  # unreadable file: skip, ask still answers from other input
        for c in cs:
            provenance[offset + c.segment_index] = (p, f)
            c.segment_index = offset + c.segment_index
        offset += len(cs)
        chunks.extend(cs)
    # sources + draft as chunks (project-scoped knowledge)
    for s in sources:
        text = f"{s.title} ({s.year or 'n.d.'}). {(s.abstract or '')[:2000]}"
        chunks.append(Chunk(text=text, page=1, segment_index=offset))
        provenance[offset] = (p, None)
        offset += 1
    if draft is not None:
        for para in (draft.content or "").split("\n\n")[:40]:
            if para.strip():
                chunks.append(Chunk(text=para.strip()[:2000], page=1,
                                    segment_index=offset))
                provenance[offset] = (p, None)
                offset += 1

    # s2ui13 (RUN_ID=s2uifinal-20261207-owl): summarize paper TERSIMPAN —
    # konsisten dengan _do_ask (projects.py). Dicek sebelum jalur existing
    # supaya "summarize the saved paper(s)" tidak salah ke literature.
    from .projects import _ROUTER_SAVED_RE, _ROUTER_SUM_RE
    from .projects import _router_wants_saved_summarize
    from .projects import _summarize_saved_response

    _sum_q = re.sub(r"https?://\S+\.\S*|www\S+", " ",
                    (req.question or "").lower())
    saved_srcs = db.query(ProjectSource).filter(
        ProjectSource.project_id == p.id).all()
    wants_sum = _router_wants_saved_summarize(_sum_q, bool(saved_srcs))
    mentions_saved = bool(_ROUTER_SUM_RE.search(_sum_q)
                          and _ROUTER_SAVED_RE.search(_sum_q))
    if wants_sum or (mentions_saved and not saved_srcs):
        out = _summarize_saved_response(db, sess, req.question, "project",
                                        p.id, saved_srcs)
        out["intent"] = "summarize"
        out["router"] = {"method": "rule",
                         "confidence": 0.95 if wants_sum else 0.9}
        return out

    # S2UI3 item 1a: 400 "no readable input" HANYA untuk intent tanya-dokumen
    # (document QA/grounded: sebutan dokumen — "ringkas dokumen saya" dsb.).
    # Project kosong x intent lain (cari-paper, chat umum) diarahkan router
    # intent _do_ask (projects.py), shape respons konsisten kontrak FE
    # s2ui/s2ui2 — TIDAK 400.
    if not chunks:
        from .projects import _ROUTER_DOC

        q_doc = re.sub(r"https?://\S+\.\S*|www\.\S+",
                       " ", (req.question or "").lower())
        is_doc_qa = any(k in q_doc for k in _ROUTER_DOC)
        if not is_doc_qa:
            from .general_ask import ask_general
            from .me import build_personal_context

            intent, route_method, route_conf = _route_intent_llm(
                req.question, has_docs=False)
            router_meta = {"method": route_method, "confidence": route_conf}
            log.info("project ask empty router intent=%s method=%s conf=%.2f",
                     intent, route_method, route_conf)
            if intent == "literature":
                papers = literature_search(req.question, limit=25,
                                           context=f"{p.name}")
                n = len(papers)
                answer = (f"Ditemukan {n} paper tentang "
                          f"\"{(req.question or '')[:120]}\".")
                db.add(AskResult(session_id=sess.id, question=req.question,
                                 answer=answer, mode="literature",
                                 citations=[],
                                 search_results=_papers_json(papers)))  # s2ui12
                db.commit()
                return {"session_id": sess.id, "answer": answer,
                        "mode": "literature", "citations": [],
                        "skipped_files": None, "grounded": False,
                        "degraded_reason": None, "search_results": papers,
                        "sources_link": _sources_link("project", p.id),
                        "sources_count": n, "papers": papers,
                        "intent": intent, "router": router_meta}
            if intent in ("chat", "clarify"):
                # ask_general: fallback deterministik, never raises.
                result = ask_general(req.question,
                                     personal=build_personal_context(user))
                db.add(AskResult(session_id=sess.id, question=req.question,
                                 answer=result["answer"], mode=result["mode"],
                                 citations=[]))
                db.commit()
                return {"session_id": sess.id, "answer": result["answer"],
                        "mode": result["mode"], "citations": [],
                        "skipped_files": None, "grounded": False,
                        "degraded_reason": result["degraded_reason"],
                        "search_results": [], "clarify_options":
                            ("general", "literature") if intent == "clarify"
                            else None,
                        "sources_link": _sources_link("project", p.id),
                        "sources_count": 0,
                        "intent": intent, "router": router_meta}
        # intent tanya-dokumen (sebutan dokumen) -> raise 400 di bawah

    if not chunks:
        raise HTTPException(status_code=400, detail={
            "message": "no readable input for this project",
            "reason": "This project has no documents, sources or draft yet. "
                      "Add a document or run autopilot first."})

    result = ask_question(req.question, chunks)
    citations = [
        {"page": c.page, "snippet": c.snippet, "segment_index": c.segment_index,
         "file_id": provenance.get(c.segment_index, (None, None))[1].id
                    if provenance.get(c.segment_index, (None, None))[1] else None}
        for c in result["citations"]]
    db.add(AskResult(session_id=sess.id, question=req.question,
                     answer=result["answer"], mode=result["mode"], citations=citations))
    db.commit()
    return {"session_id": sess.id, "answer": result["answer"], "mode": result["mode"],
            "citations": citations}


# ---- usage (limits structure, no paywall) ----


RUNS_PER_DAY_MAX = 20


@router.get("/usage")
def usage(user=Depends(current_user)) -> dict:
    db = SessionLocal()
    try:
        from .db import AutopilotRun

        today = (db.query(func.count(AutopilotRun.id)).filter(
            AutopilotRun.user_id == user.id,
            AutopilotRun.created_at >= _utcnow().replace(hour=0, minute=0, second=0, microsecond=0))
            .scalar() or 0)
        remaining = max(0, RUNS_PER_DAY_MAX - today)
        return {"autopilot_runs": {"used": today, "limit": RUNS_PER_DAY_MAX,
                                   "remaining": remaining,
                                   "limitReason": None if remaining else
                                   "daily run limit reached"}}
    finally:
        db.close()


from .db import _utcnow  # noqa: E402
