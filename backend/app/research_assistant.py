"""Wave 5 F4: AI Research Assistant — grounded ask over uploaded docs.

Accepts every F1 format (pdf/md/txt/docx). Pipeline:
1. Retriever: per-page text (fitz for pdf, single page for md/txt/docx)
   -> paragraph chunks (fallback blocks ~1200 chars) -> BM25 (pure stdlib).
2. Composer interface: compose(question, chunks) -> {answer, mode}
   - "extractive": deterministic — quote top BM25 segments, labelled.
   - "ilmu": app.research.ilmu_chat (free internal) with citations,
     post-validated against the real text (chatpdf pattern).
3. Provider via RESEARCH_LLM_PROVIDER: "ilmu" | "extractive" | "auto"
   (default auto: try ILMU, on any failure/timeout fall back to extractive;
   never 503, never a paid API).
"""
from __future__ import annotations

import asyncio
import json
import math
import os
import re
from collections import Counter
from dataclasses import dataclass
from typing import Any, Protocol

import fitz
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session as OrmSession

from .db import SessionLocal, User
from .deps import current_user
from .models import AskRequest, AskResponse, AskResultCitation
from . import research
from .workspace import owned_file

router = APIRouter(prefix="/api/research", tags=["wave5"])

CHUNK_FALLBACK_CHARS = 1200
STOP = {
    "the", "a", "an", "is", "are", "was", "were", "of", "in", "on", "to", "and",
    "for", "with", "what", "how", "why", "does", "do", "this", "that", "it",
    "where", "which", "when", "who",
}
ILMU_TIMEOUT_S = 60


@dataclass
class Chunk:
    text: str
    page: int          # 1-based
    segment_index: int  # global index across the document


def _tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", (text or "").lower())
            if t not in STOP and len(t) > 2]


# ---- retriever ----


def paragraph_chunks(text: str, page: int = 1, start_index: int = 0) -> list[Chunk]:
    """Split text into paragraph chunks; oversize paragraphs become ~1200-char
    blocks. Every chunk keeps its 1-based page and global segment_index.
    Markdown headings are merged into the following paragraph so a heading
    never outranks its own content in BM25."""
    paras = [p.strip() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    # merge each markdown heading paragraph into the next paragraph
    body: list[str] = []
    pending_heading = ""
    for p in paras:
        if re.match(r"^#{1,6}\s+\S", p):
            pending_heading = f"{pending_heading} {p}".strip() if pending_heading else p
            continue
        body.append(f"{pending_heading}\n{p}".strip() if pending_heading else p)
        pending_heading = ""
    if pending_heading:  # trailing heading with no following paragraph
        body.append(pending_heading)

    out: list[Chunk] = []
    idx = start_index
    for para in body:
        if len(para) <= CHUNK_FALLBACK_CHARS:
            out.append(Chunk(text=para, page=page, segment_index=idx))
            idx += 1
        else:
            for i in range(0, len(para), CHUNK_FALLBACK_CHARS):
                out.append(Chunk(text=para[i:i + CHUNK_FALLBACK_CHARS], page=page,
                                 segment_index=idx))
                idx += 1
    return out


def doc_chunks(row) -> list[Chunk]:
    """Chunks for a workspace file row; PDF gets real per-page numbers."""
    path = row.storage_path
    if row.kind == "pdf":
        try:
            doc = fitz.open(path)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid or corrupted PDF")
        try:
            if doc.needs_pass:  # QA-021: encrypted PDF -> 400, bukan 500
                raise HTTPException(status_code=400, detail="PDF is password protected")
            chunks: list[Chunk] = []
            idx = 0
            for i, page in enumerate(doc, 1):
                for c in paragraph_chunks(page.get_text(), page=i, start_index=idx):
                    chunks.append(c)
                idx = len(chunks)
        finally:
            doc.close()
        if not chunks:
            raise HTTPException(status_code=400, detail="PDF has no extractable text")
        return chunks
    if row.kind == "txt":
        with open(path, "rb") as f:
            text = f.read().decode("utf-8", errors="replace")
        return paragraph_chunks(text) or _single_placeholder()
    if row.kind == "docx":
        from docx import Document

        try:
            d = Document(path)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid or corrupted docx file")
        return paragraph_chunks("\n\n".join(p.text for p in d.paragraphs)) or _single_placeholder()
    if row.kind == "pptx":
        from pptx import Presentation

        try:
            prs = Presentation(path)
            chunks: list[Chunk] = []
            idx = 0
            # DEFEK A: pptx malformed (zip tanpa presentation rels) melempar
            # KeyError dari lazy-load prs.slides SETELAH Presentation(path)
            # sukses — iterasi ikut di dalam try agar jadi 400, bukan 500.
            for i, slide in enumerate(prs.slides, 1):
                # wave6: per-slide segment with 'Slide N' marker so citations
                # point at the slide; all text-frame runs joined per slide.
                texts: list[str] = [f"Slide {i}"]
                for shape in slide.shapes:
                    if shape.has_text_frame and getattr(shape, "has_text_frame", False):
                        t = shape.text_frame.text.strip()  # type: ignore[union-attr]
                        if t:
                            texts.append(t)
                text = "\n".join(texts)
                if len(texts) > 1:
                    for c in paragraph_chunks(text, page=i, start_index=idx):
                        chunks.append(c)
                    idx = len(chunks)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid or corrupted pptx file")
        if not chunks:
            raise HTTPException(status_code=400, detail="pptx has no extractable text")
        return chunks
    if row.kind == "xlsx":
        # M3: xlsx via openpyxl (lazy import; tanpa lib -> 400 = file
        # dilewati caller _do_ask, masuk skipped_files, bukan 500).
        try:
            import openpyxl
        except ImportError:
            raise HTTPException(status_code=400, detail="xlsx handler unavailable")
        try:
            wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid or corrupted xlsx file")
        try:
            chunks: list[Chunk] = []
            idx = 0
            for page, ws in enumerate(wb.worksheets, 1):
                texts: list[str] = [f"Sheet {ws.title}"]
                for row_vals in ws.iter_rows(values_only=True):
                    cells = [str(c).strip() for c in row_vals if c is not None and str(c).strip()]
                    if cells:
                        texts.append("\t".join(cells))
                text = "\n".join(texts)
                if len(texts) > 1:
                    for c in paragraph_chunks(text, page=page, start_index=idx):
                        chunks.append(c)
                    idx = len(chunks)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid or corrupted xlsx file")
        finally:
            wb.close()
        if not chunks:
            raise HTTPException(status_code=400, detail="xlsx has no extractable text")
        return chunks
    raise HTTPException(status_code=400, detail="File kind not supported for research ask")


def _single_placeholder() -> list[Chunk]:
    raise HTTPException(status_code=400, detail="File has no extractable text")


def bm25_rank(chunks: list[Chunk], question: str, k: int = 4) -> list[Chunk]:
    """Pure-stdlib BM25 (k1=1.5, b=0.75) over chunk texts; top-k chunks."""
    q_terms = _tokens(question)
    if not q_terms or not chunks:
        return chunks[:k]
    tok_lists = [_tokens(c.text) for c in chunks]
    tfs = [Counter(t) for t in tok_lists]
    N = len(chunks)
    avgdl = sum(len(t) for t in tok_lists) / N
    df: Counter = Counter()
    for tl in tok_lists:
        df.update(set(tl))
    scores = []
    for i, tf in enumerate(tfs):
        s = 0.0
        for term in set(q_terms):
            if term not in tf:
                continue
            idf = math.log(1 + (N - df[term] + 0.5) / (df[term] + 0.5))
            s += idf * tf[term] * (2.5) / (tf[term] + 1.5 * (0.25 + 0.75 * len(tok_lists[i]) / avgdl))
        scores.append((s, -i, i))
    scores.sort(reverse=True)
    return [chunks[i] for s, ni, i in scores[:k] if s > 0] or chunks[:1]


# ---- composer interface ----


class Composer(Protocol):
    def compose(self, question: str, chunks: list[Chunk]) -> dict[str, Any]:
        """Returns {"answer": str, "citations": [...]} — mode added by caller."""
        ...


def _citation(c: Chunk) -> AskResultCitation:
    return AskResultCitation(
        page=c.page, snippet=c.text[:300].replace("\n", " ").strip(),
        segment_index=c.segment_index,
    )


def compose_extractive(question: str, chunks: list[Chunk]) -> dict[str, Any]:
    """Deterministic: quote the top BM25 segments with citations."""
    # QA-033: teks user-facing humanis — tanpa "extractive mode"/"segment N"
    # (istilah implementasi). Jumlah segmen tetap akurat untuk sitaan.
    lines = ["The AI assistant is not available right now, so here are the most relevant passages from your document:"]
    citations = []
    for rank, c in enumerate(chunks[:3], 1):
        quote = c.text[:500].replace("\n", " ").strip()
        lines.append(f'[{rank}] (page {c.page}) "{quote}"')
        citations.append(_citation(c))
    return {"answer": "\n".join(lines), "citations": citations}


def _ilmu_messages(question: str, chunks: list[Chunk], personal: str = "") -> list[dict[str, str]]:
    ctx = "\n\n".join(
        f"--- PAGE {c.page} SEGMENT {c.segment_index} ---\n{c.text[:2000]}"
        for c in chunks
    )
    system = (
        "You are a research assistant answering questions about a document. "
        "Answer ONLY from the document segments in the user message. "
        "End your answer with a JSON array of citations, each "
        "{\"page\": <page number from the PAGE markers>, \"segment\": <segment "
        "number from the SEGMENT markers>, \"snippet\": <short verbatim quote "
        "from that segment>}. Cite 1-3 segments; never cite anything not provided."
    )
    if personal:  # W17: konteks opt-in pengguna (tanpa tanggal lahir mentah)
        system += " " + personal
    from .prompt_guard import guard_system_user

    system, user = guard_system_user(
        system, f"Question: {question[:1000]}\n\n{ctx}")
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def _validate_ilmu_citations(raw: Any, chunks: list[Chunk]) -> list[AskResultCitation]:
    """chatpdf pattern: drop citations whose page/segment does not exist or
    whose snippet is not from the real text."""
    out: list[AskResultCitation] = []
    if not isinstance(raw, list):
        return out
    by_seg = {c.segment_index: c for c in chunks}
    for c in raw:
        if not isinstance(c, dict):
            continue
        try:
            seg = int(c.get("segment"))
        except (TypeError, ValueError):
            seg = -1
        chunk = by_seg.get(seg)
        if chunk is None:
            continue
        try:
            page = int(c.get("page"))
        except (TypeError, ValueError):
            page = chunk.page
        if page != chunk.page:
            continue
        text = str(c.get("snippet") or "").strip()
        norm = re.sub(r"\s+", " ", text.lower())
        src = re.sub(r"\s+", " ", chunk.text.lower())
        if text and (norm[:80] in src or len(set(_tokens(text)) & set(_tokens(chunk.text))) >= 3):
            out.append(AskResultCitation(page=page, snippet=text[:300],
                                         segment_index=chunk.segment_index))
    return out


def _extract_json_array(answer: str) -> Any:
    for m in reversed(re.findall(r"\[[\s\S]*?\]", answer)):
        try:
            v = json.loads(m)
        except Exception:
            continue
        if isinstance(v, list):
            return v
    return None


def compose_ilmu(question: str, chunks: list[Chunk], personal: str = "") -> dict[str, Any]:
    """ILMU composer. Raises on any failure — caller decides the fallback."""
    answer = asyncio.run(ilmu_chat(_ilmu_messages(question, chunks, personal), max_tokens=700))
    citations = _validate_ilmu_citations(_extract_json_array(answer), chunks)
    if not citations:
        citations = [_citation(chunks[0])]
    answer = re.sub(r"\s*\[[\s\S]*?\]\s*$", "", answer).strip() or answer
    return {"answer": answer, "citations": citations}


# The ilmu_chat import lives here so tests can repoint research module state.
ilmu_chat = research.ilmu_chat


def _provider() -> str:
    v = os.environ.get("RESEARCH_LLM_PROVIDER", "auto").strip().lower()
    return v if v in ("ilmu", "extractive", "auto") else "auto"


def ask_question(question: str, chunks: list[Chunk], personal: str = "") -> dict[str, Any]:
    """Route to the selected composer; auto = ILMU then extractive fallback.
    Never raises on ILMU failure — always returns an answer."""
    top = bm25_rank(chunks, question)
    provider = _provider()
    if provider in ("ilmu", "auto"):
        try:
            return {**compose_ilmu(question, top, personal), "mode": "ilmu"}
        except Exception:
            if provider == "ilmu":
                # explicit ilmu with a dead endpoint degrades, never 503
                return {**compose_extractive(question, top), "mode": "extractive"}
    return {**compose_extractive(question, top), "mode": "extractive"}


# ---- endpoint ----


@router.post("/ask", response_model=AskResponse)
def ask(req: AskRequest, user: User = Depends(current_user)) -> AskResponse:
    db: OrmSession = SessionLocal()
    try:
        row = owned_file(db, user.id, req.file_id)
        kind, path = row.kind, row.storage_path
    finally:
        db.close()
    if kind not in ("pdf", "txt", "docx", "pptx", "xlsx"):
        raise HTTPException(status_code=400, detail="File kind not supported for research ask")

    class _Row:
        pass

    r = _Row()
    r.kind, r.storage_path = kind, path
    chunks = doc_chunks(r)
    if not chunks:
        raise HTTPException(status_code=400, detail="File has no extractable text")
    from .me import build_personal_context
    result = ask_question(req.question, chunks, build_personal_context(user))
    return AskResponse(answer=result["answer"], mode=result["mode"],
                       citations=result["citations"])
