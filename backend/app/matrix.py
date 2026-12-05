"""Wave 4 M-A: Literature Matrix — AI-extracted comparison rows per topic.

Extraction via ILMU, one call per included (PRISMA included) paper, prompted
from title + abstract/source metadata. Rows are cached in the
literature_matrices table (regenerate only when the included paper set
changes or refresh=1). ILMU failure -> serve cached rows; no cache ->
clearly-labeled mock rows (row_source=mock) — never a 500 (PRD resilience).
"""
from __future__ import annotations

import asyncio
import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete
from sqlalchemy.orm import Session as OrmSession

from .db import LiteratureMatrix, ResearchTopic, SessionLocal, TopicJournal, User
from .deps import current_user
from .models import MatrixRequest, MatrixResponse, MatrixRow
from .research import ilmu_chat

router = APIRouter(prefix="/api/literature", tags=["wave4"])


def badge_of(journal: TopicJournal) -> str:
    """Badge retained from the existing F02 credibility rubric."""
    c = journal.credibility_rubric or {}
    score = c.get("score")
    if score is None:
        return "unknown"
    if score >= 70:
        return "high"
    if score >= 50:
        return "medium"
    return "low"


def _paper_blob(j: TopicJournal) -> str:
    return (
        f"Title: {j.title}\n"
        f"Authors: {', '.join(j.authors or []) or 'Unknown'}\n"
        f"Year: {j.year or 'n.d.'}\n"
        f"DOI: {j.doi or 'none'}\n"
        f"Journal: {j.journal or 'unknown'}\n"
        f"Citations: {j.citation_count}\n"
    )


async def _extract_row(j: TopicJournal) -> dict | None:
    """One ILMU call per paper -> {methodology,sample,key_findings,research_gap}.
    None on failure (caller falls back)."""
    system = (
        "You are a systematic-review assistant. From the paper metadata in the user "
        "message, extract four fields: methodology, sample, "
        "key_findings, research_gap. Reply with EXACTLY four lines in the form "
        "'methodology: <text>' / 'sample: <text>' / 'key_findings: <text>' / "
        "'research_gap: <text>'. One short sentence each. If a field is not derivable "
        "from the metadata, write 'Not specified in available metadata'."
    )
    from .prompt_guard import guard_system_user

    system, user = guard_system_user(system, f"Paper:\n{_paper_blob(j)}")
    try:
        answer = await ilmu_chat([
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ], max_tokens=400)
    except Exception:
        return None
    fields = {}
    for line in answer.splitlines():
        m = re.match(r"(methodology|sample|key_findings|research_gap)\s*:\s*(.+)", line.strip(), re.I)
        if m:
            fields[m.group(1).lower()] = m.group(2).strip()
    if set(fields) != {"methodology", "sample", "key_findings", "research_gap"}:
        return None
    return fields


def _mock_row(j: TopicJournal) -> dict:
    return {
        "paper_id": j.id, "title": j.title, "authors": j.authors or [],
        "badge": badge_of(j),
        "methodology": "Demo fallback row (ILMU unavailable)",
        "sample": "Demo fallback row (ILMU unavailable)",
        "key_findings": "Demo fallback row (ILMU unavailable)",
        "research_gap": "Demo fallback row (ILMU unavailable)",
    }


def _row_from(j: TopicJournal, fields: dict) -> dict:
    return {
        "paper_id": j.id, "title": j.title, "authors": j.authors or [],
        "badge": badge_of(j), **fields,
    }


@router.post("/matrix", response_model=MatrixResponse)
def matrix(req: MatrixRequest, user: User = Depends(current_user)) -> MatrixResponse:
    db: OrmSession = SessionLocal()
    try:
        topic = db.get(ResearchTopic, req.topic_id)
        if topic is None or topic.user_id != user.id:
            raise HTTPException(status_code=404, detail="Topic not found")
        included = [j for j in topic.journals if j.prisma_stage == "included"]
        sig = ",".join(sorted(j.id for j in included))

        cached = db.query(LiteratureMatrix).filter_by(topic_id=topic.id).first()
        if cached and not req.refresh and cached.paper_sig == sig:
            return MatrixResponse(rows=cached.rows, row_source="cache")

        if not included:
            db.execute(delete(LiteratureMatrix).where(LiteratureMatrix.topic_id == topic.id))
            db.add(LiteratureMatrix(topic_id=topic.id, rows=[], row_source="llm", paper_sig=""))
            db.commit()
            return MatrixResponse(rows=[], row_source="llm")

        extracted: list[dict | None] = []
        source = "llm"
        for j in included:
            fields = asyncio.run(_extract_row(j))
            if fields is None:
                extracted.append(None)
            else:
                extracted.append(fields)

        if any(e is None for e in extracted):
            # partial/full failure: prefer cached rows, else labeled mock rows
            if cached and cached.paper_sig == sig and cached.row_source != "mock":
                return MatrixResponse(rows=cached.rows, row_source="cache")
            rows = [
                _row_from(j, e) if e is not None else _mock_row(j)
                for j, e in zip(included, extracted)
            ]
            source = "mock" if all(e is None for e in extracted) else "llm"
        else:
            rows = [_row_from(j, e) for j, e in zip(included, extracted)]

        if cached:
            db.execute(delete(LiteratureMatrix).where(LiteratureMatrix.id == cached.id))
            db.commit()
        db.add(LiteratureMatrix(topic_id=topic.id, rows=rows, row_source=source, paper_sig=sig))
        db.commit()
        return MatrixResponse(rows=rows, row_source=source)
    finally:
        db.close()
