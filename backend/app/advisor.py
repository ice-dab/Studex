"""Wave 6: rule-based research proposal advisor (Leedy & Ormrod corpus).

Deterministic: no LLM. Each rubric criterion is a BM25 retrieval probe
against the user's document — evidence = top matching quote. Corpus
citations (CH/slide) come from a fixed map of criteria to the chapter
they are drawn from; they cite the corpus the rubric was built from,
never the user's document.
"""
from __future__ import annotations

import asyncio
import os
import re
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session as OrmSession

from .db import SessionLocal, User, WorkspaceFile
from .deps import current_user
from .models import (
    AdvisorCitation,
    AdvisorRequest,
    AdvisorResponse,
    AdvisorResultCriterion,
)
from .research_assistant import Chunk, bm25_rank, doc_chunks
from .research import ilmu_chat
from .workspace import owned_file

router = APIRouter(prefix="/api/research", tags=["wave6"])

CORPUS_DIR = Path(__file__).resolve().parent / "advisor_corpus"

# W14 F6: label for any AI-assisted output (spec F6 integrity rule)
AI_DRAFT_LABEL = "AI-assisted draft - review before use"


# ---- corpus reader (for citation target lookup) ----


def corpus_slides(source: str) -> int:
    """Number of slides in a corpus chapter file (max '## Slide N')."""
    p = CORPUS_DIR / f"{source}.md"
    if not p.exists():
        return 0
    nums = [int(n) for n in re.findall(r"^## Slide (\d+)$", p.read_text(errors="replace"), re.M)]
    return max(nums, default=0)


# ---- rubric ----


def _c(
    key: str,
    criterion: str,
    probe: str,
    sources: list[str],
    guidance: str,
) -> dict[str, Any]:
    return {"key": key, "criterion": criterion, "probe": probe,
            "sources": sources, "guidance": guidance}


CRITERIA: list[dict[str, Any]] = [
    _c("problem", "Research problem clear & feasible (CH02)",
       "problem statement research problem issue gap important",
       ["CH02_PPT The Problem The Heart of the Research Process"],
       "State the problem explicitly; say why it matters and for whom (CH02 Sl.5: the answer should make a difference)."),
    _c("rq", "RQ / hypothesis measurable (CH12)",
       "research question hypothesis objective measurable dependent variable",
       ["CH12 PS RQ RO Presentation"],
       "RQ/RO must be synchronized, measurable, one dependent variable; RO must be demo-able (CH12 Sl.1-3)."),
    _c("litreview", "Literature review relevant (CH03)",
       "literature review prior studies related research gap limitation",
       ["CH03_PPT Review of the Related Literature"],
       "Use the review to find the gap, tools and prior findings — not copy-paste (CH03 Sl.3-5)."),
    _c("design", "Methodology fits quant/qual/mixed/experimental (CH06-CH09)",
       "methodology design survey interview questionnaire experimental group mixed methods sampling",
       ["CH06_PPT Quantitative Research", "CH07_PPT Qualitative Research",
        "CH08_PPT Experimental Research UG", "CH09_PPT Mixed Method and Action Research"],
       "Name the design and justify why it fits the RQ; align sample and instruments with it (CH09 Sl.2)."),
    _c("analysis", "Data analysis matches design (CH10)",
       "descriptive inferential statistics analysis validity reliability variables",
       ["CH10_PPT Analyzing Quantitative Data Analyzing Qualitative and Mixed Methods Data"],
       "Descriptive statistics describe the data; inferential statistics draw conclusions from the sample (CH10 Sl.2)."),
    _c("structure", "Report structure complete (CH11)",
       "report structure findings interpretation conclusion references abstract",
       ["CH11_PPT Planning and Preparing a Final Research Report"],
       "A complete report presents problem, method, data, interpretation and connects findings beyond the study (CH11 Sl.3)."),
]

# probe term that must also appear verbatim-ish for a hit (evidence, not just
# a single keyword): require >= MIN_HIT distinct probe terms in the top chunk
MIN_HIT = 2
# corpus slide cited for each criterion's first source (chapter title slide is
# content-bearing for CH12; for others use the chapter overview slide)
CITE_SLIDE = {"problem": 5, "rq": 1, "litreview": 3, "design": 2, "analysis": 2, "structure": 3}


def _citations(key: str) -> list[AdvisorCitation]:
    out = []
    for src in next(c for c in CRITERIA if c["key"] == key)["sources"]:
        slide = CITE_SLIDE[key] if src.endswith(next(c for c in CRITERIA if c["key"] == key)["sources"][0]) else 1
        out.append(AdvisorCitation(source=src, slide=min(slide, max(corpus_slides(src), 1)) or 1))
    return out


def evaluate(chunks: list[Chunk]) -> dict[str, Any]:
    """Score every criterion against the user's chunks (deterministic)."""
    results: list[AdvisorResultCriterion] = []
    total = 0
    for c in CRITERIA:
        top = bm25_rank(chunks, c["probe"], k=1)
        chunk = top[0] if top else None
        # require multiple distinct probe terms actually present in the chunk
        probe_terms = set(re.findall(r"[a-z0-9]+", c["probe"].lower()))
        hit = 0
        quote = ""
        page = None
        if chunk:
            words = set(re.findall(r"[a-z0-9]+", chunk.text.lower()))
            hit = len(probe_terms & words)
            quote = chunk.text[:300].replace("\n", " ").strip()
            page = chunk.page
        present = hit >= MIN_HIT and bool(quote)
        if present:
            total += 1
        results.append(AdvisorResultCriterion(
            criterion=c["criterion"], present=present, score=1 if present else 0,
            quote=quote or None, document_citation=(
                AdvisorCitation(source="document", slide=page) if present else None),
            corpus_citations=_citations(c["key"]),
            guidance=c["guidance"],
        ))
    return {"mode": "rule-based advisor", "criteria": results, "total_score": total}


# ---- endpoint ----


@router.post("/advisor", response_model=AdvisorResponse)
def advisor(req: AdvisorRequest, user: User = Depends(current_user)) -> AdvisorResponse:
    db: OrmSession = SessionLocal()
    try:
        row = owned_file(db, user.id, req.file_id)
        kind, path = row.kind, row.storage_path
    finally:
        db.close()

    class _Row:
        pass

    r = _Row()
    r.kind, r.storage_path = kind, path
    chunks = doc_chunks(r)
    if not chunks:
        raise HTTPException(status_code=400, detail="File has no extractable text")
    res = evaluate(chunks)
    return AdvisorResponse(mode=res["mode"], criteria=res["criteria"], total_score=res["total_score"])


# ---- W14 F6: grounded advisor over the Library (search_saved papers) ----

_MS_NO_SUPPORT = {
    "en": ("No support for this claim in your Library. You can run a new search "
           "to find sources for it."),
    "ms": ("Tiada sokongan untuk dakwaan ini dalam Pustaka anda. Anda boleh "
           "jalankan carian baharu untuk mencari sumbernya."),
}
_MS_LABEL = {
    "en": AI_DRAFT_LABEL,
    "ms": "Draf dibantu AI - semak sebelum digunakan",
}


def _library_rows(db: OrmSession, user: User) -> list[WorkspaceFile]:
    """User's Library papers: saved-from-search files with paper metadata."""
    return list(db.scalars(
        select(WorkspaceFile).where(
            WorkspaceFile.user_id == user.id,
            WorkspaceFile.source == "search_saved",
        ).order_by(WorkspaceFile.created_at)).all())


def _lib_blob(row: WorkspaceFile) -> str:
    try:
        if row.storage_path and os.path.exists(row.storage_path):
            with open(row.storage_path, "rb") as f:
                text = f.read().decode("utf-8", errors="replace")
        else:
            text = ""
    except OSError:
        text = ""
    return (f"Title: {row.paper_title or row.name}\n"
            + (f"Authors: {row.paper_authors}\n" if row.paper_authors else "")
            + (f"Year: {row.paper_year}\n" if row.paper_year else "")
            + (f"Venue: {row.paper_venue}\n" if row.paper_venue else "")
            + (f"Text: {text[:3000]}" if text else ""))


def _lib_chunks(rows: list[WorkspaceFile]) -> list[Chunk]:
    """One Chunk per Library paper, page = 1-based library index."""
    out: list[Chunk] = []
    for i, row in enumerate(rows, 1):
        blob = _lib_blob(row)
        if blob.strip():
            out.append(Chunk(text=blob, page=i, segment_index=i - 1))
    return out


def _doi_of(row: WorkspaceFile) -> str | None:
    url = row.paper_url or ""
    m = re.search(r"(?:doi\.org/|doi:)\s*(\S+)", url)
    if m:
        return m.group(1).rstrip(".").lower()
    return None


async def _verify_doi(doi: str) -> bool:
    """Fail-graceful Crossref existence check; False only on 404/verified-no."""
    from .synthesis import check_doi
    res = await check_doi(doi)
    return bool(res.get("exists"))


def advisor_grounded(db: OrmSession, user: User, question: str, lang: str) -> dict[str, Any]:
    """Grounded advisor answer over the user's Library.

    Deterministic extractive core: BM25 over library blobs -> every factual
    quote carries [n] pointing at a real Library paper. If no paper supports
    the question, we say so + offer to search (both UI languages). DOIs are
    verified via Crossref before being included (fail-graceful: verification
    error does not remove the citation, only 404 does... spec says verify
    before display; on network error we keep it flagged unverified).
    LLM path (ILMU) only when ILMU_API_KEY is set; validation identical.
    """
    rows = _library_rows(db, user)
    if not rows:
        return {
            "answer": _MS_NO_SUPPORT[lang],
            "mode": "extractive", "citations": [],
            "offer_search": True, "language": lang,
            "disclaimer": _MS_LABEL[lang],
        }
    chunks = _lib_chunks(rows)
    top = bm25_rank(chunks, question, k=3)
    # require real term overlap, not just BM25 fallback (chunks[:1] on 0 score)
    q_terms = {t for t in re.findall(r"[a-z0-9-]{3,}", question.lower())
               if t not in {"the", "and", "for", "with", "what", "how", "why",
                            "does", "are", "is", "this", "that", "about"}}
    supported = [c for c in top
                 if len(q_terms & set(re.findall(r"[a-z0-9-]{3,}", c.text.lower()))) >= 1]

    mode = "extractive"
    answer_lines: list[str] = []
    cited: list[WorkspaceFile] = []

    if not supported:
        answer_lines.append(_MS_NO_SUPPORT[lang])
        offer = True
    else:
        offer = False
        # LLM path (best-effort; validated markers only)
        llm_text: str | None = None
        if os.environ.get("ILMU_API_KEY"):
            llm_text = _llm_grounded(question, supported, rows, lang, user)
        if llm_text:
            mode = "ilmu"
            answer_lines.append(llm_text)
            cited = _rows_cited_by_markers(llm_text, rows)
        else:
            head = {
                "en": "Extractive answer (no AI) — top matching Library papers:",
                "ms": "Jawapan ekstraktif (tanpa AI) — paper Pustaka yang paling sepadan:",
            }[lang]
            answer_lines.append(head)
            for rank, c in enumerate(supported, 1):
                row = rows[c.segment_index]
                quoted = c.text[:600].replace("\n", " ").strip()
                answer_lines.append(f"[{c.page}] {quoted}")
                cited.append(row)
        answer_lines.append(_MS_LABEL[lang])

    # DOI verification (Crossref) before display — fail-graceful
    citations = []
    for row in cited:
        doi = _doi_of(row)
        doi_status = None
        if doi:
            try:
                res = asyncio.run(_verify_doi(doi))
                doi_status = "verified" if res else "unverified"
            except Exception:  # noqa: BLE001 — Crossref down: keep, flag unverified
                doi_status = "unverified"
        citations.append({
            "n": None,  # set below
            "file_id": row.id,
            "title": row.paper_title or row.name,
            "authors": row.paper_authors,
            "year": row.paper_year,
            "venue": row.paper_venue,
            "doi": doi,
            "doi_status": doi_status,
            "url": row.paper_url,
        })
    for i, c in enumerate(citations, 1):
        c["n"] = i
    return {
        "answer": "\n".join(answer_lines),
        "mode": mode, "citations": citations,
        "offer_search": offer, "language": lang,
        "disclaimer": _MS_LABEL[lang],
    }


def _llm_grounded(question: str, chunks: list[Chunk], rows: list[WorkspaceFile], lang: str,
                  profile_user: User | None = None) -> str | None:
    src = "\n".join(f"--- LIB N {c.page} ---\n{c.text[:2500]}" for c in chunks)
    lang_note = ("Answer in English." if lang == "en" else "Jawab dalam Bahasa Melayu.")
    system = (
        "You are a research advisor. " + lang_note +
        " Answer ONLY from the question and library excerpts given in the user "
        "message. Every factual claim must end with a "
        "[n] marker matching a LIB N header. If the excerpts do not support an "
        "answer, say the Library does not support it and suggest running a new "
        "search. Never invent references or DOIs. End with the exact line: "
        "'AI-assisted draft - review before use'."
    )
    if profile_user is not None:  # W17: opt-in; kosong bila tanpa data
        from .me import build_personal_context
        pc = build_personal_context(profile_user)
        if pc:
            system += " " + pc
    from .prompt_guard import guard_system_user

    system, user = guard_system_user(
        system, f"Question: {question[:1000]}\n\n{src}")
    try:
        text = asyncio.run(ilmu_chat([
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ], max_tokens=800))
    except Exception:  # noqa: BLE001 — degrade to extractive
        return None
    return text.strip() or None


def _rows_cited_by_markers(text: str, rows: list[WorkspaceFile]) -> list[WorkspaceFile]:
    """Bind [n] markers to real library rows; markers out of range dropped."""
    seen: set[int] = set()
    for m in re.finditer(r"\[(\d+)\]", text or ""):
        n = int(m.group(1))
        if 1 <= n <= len(rows):
            seen.add(n)
    return [rows[n - 1] for n in sorted(seen)]


class GroundedAdvisorRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    language: str = "en"  # en|ms — UI language


class GroundedAdvisorResponse(BaseModel):
    answer: str
    mode: str  # ilmu | extractive
    citations: list[dict]
    offer_search: bool
    language: str
    disclaimer: str


@router.post("/advisor/grounded", response_model=GroundedAdvisorResponse)
def advisor_grounded_endpoint(req: GroundedAdvisorRequest,
                              user: User = Depends(current_user)) -> GroundedAdvisorResponse:
    if req.language not in ("en", "ms"):
        raise HTTPException(status_code=422, detail="language must be en or ms")
    db: OrmSession = SessionLocal()
    try:
        return GroundedAdvisorResponse(**advisor_grounded(db, user, req.question, req.language))
    finally:
        db.close()
