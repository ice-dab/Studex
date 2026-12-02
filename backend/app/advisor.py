"""Wave 6: rule-based research proposal advisor (Leedy & Ormrod corpus).

Deterministic: no LLM. Each rubric criterion is a BM25 retrieval probe
against the user's document — evidence = top matching quote. Corpus
citations (CH/slide) come from a fixed map of criteria to the chapter
they are drawn from; they cite the corpus the rubric was built from,
never the user's document.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session as OrmSession

from .db import SessionLocal, User
from .deps import current_user
from .models import (
    AdvisorCitation,
    AdvisorRequest,
    AdvisorResponse,
    AdvisorResultCriterion,
)
from .research_assistant import Chunk, bm25_rank, doc_chunks
from .workspace import owned_file

router = APIRouter(prefix="/api/research", tags=["wave6"])

CORPUS_DIR = Path(__file__).resolve().parent / "advisor_corpus"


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
