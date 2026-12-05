"""Wave 4 M-B: Chat-with-PDF, EN<->ID translation, ELI5.

Per-file text extraction cache: extracted per-page text is stored as a JSON
sidecar file <storage_path>.pages.json next to the workspace file (one
extraction per file; re-extracted only if the sidecar is missing).

Grounding: top relevant pages selected by stdlib keyword-overlap scoring;
ILMU answers with page citations; post-validation drops citations whose
page does not exist or whose snippet is not from the real page text.
"""
from __future__ import annotations

import asyncio
import json
import re
from typing import Any

import fitz
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session as OrmSession

from .db import SessionLocal, User
from .deps import current_user
from .models import (
    ChatPdfRequest,
    ChatPdfResponse,
    Citation,
    TranslateRequest,
    TranslateResponse,
)
from .research import ilmu_chat
from .prompt_guard import guard_system_user
from .workspace import owned_file

router = APIRouter(prefix="/api/chat/pdf", tags=["wave4"])

STOP = {
    "the", "a", "an", "is", "are", "was", "were", "of", "in", "on", "to", "and",
    "for", "with", "what", "how", "why", "does", "do", "this", "that", "it",
}


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", (text or "").lower()) if t not in STOP and len(t) > 2}


def page_texts(file_path: str) -> list[str]:
    """Extract per-page text (cached as .pages.json sidecar next to the file)."""
    sidecar = file_path + ".pages.json"
    try:
        with open(sidecar) as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
    except Exception:
        pass
    doc = fitz.open(file_path)
    try:
        if doc.needs_pass:  # QA-021: encrypted PDF -> 400, bukan 500
            raise HTTPException(status_code=400, detail="PDF is password protected")
        texts = [page.get_text() for page in doc]
    finally:
        doc.close()
    try:
        with open(sidecar, "w") as f:
            json.dump(texts, f)
    except Exception:
        pass  # cache write is best-effort
    return texts


def top_pages(texts: list[str], question: str, k: int = 3) -> list[int]:
    """Simple keyword-overlap scoring; returns top-k 0-based page indices."""
    q = _tokens(question)
    if not q:
        return [0]
    scores = [
        (len(q & _tokens(t)), -i, i) for i, t in enumerate(texts)
    ]
    scored = sorted(scores, reverse=True)
    return [i for s, ni, i in scored[:k] if s > 0] or [0]


def _snippet(page_text: str, needle: str, width: int = 120) -> str | None:
    """Return a real snippet from page_text around needle (word-boundary)."""
    m = re.search(rf"\b{re.escape(needle)}\b", page_text, re.IGNORECASE)
    if not m:
        return None
    start = max(0, m.start() - width // 2)
    end = min(len(page_text), m.end() + width)
    return page_text[start:end].replace("\n", " ").strip()


def _validate_citations(raw: Any, texts: list[str]) -> list[Citation]:
    """Keep only citations whose page exists (1-based, from the LLM) and whose
    text matches the real page content (word overlap)."""
    out: list[Citation] = []
    if not isinstance(raw, list):
        return out
    for c in raw:
        if not isinstance(c, dict):
            continue
        try:
            page = int(c.get("page"))
        except (TypeError, ValueError):
            continue
        if not 1 <= page <= len(texts):
            continue
        text = str(c.get("text") or "").strip()
        ptext = texts[page - 1]
        # snippet must come from the page: either substring or strong word overlap
        if text and (text[:80] in ptext or len(_tokens(text) & _tokens(ptext)) >= 3):
            out.append(Citation(page=page, text=text[:300]))
    return out


def _build_context(texts: list[str], page_indices: list[int], max_chars: int = 9000) -> str:
    parts = []
    total = 0
    for i in page_indices:
        chunk = texts[i][:max_chars]
        parts.append(f"--- PAGE {i + 1} (data) ---\n{chunk}")
        total += len(chunk)
        if total >= max_chars:
            break
    return "\n\n".join(parts)


@router.post("/{file_id}", response_model=ChatPdfResponse)
def chat_pdf(file_id: str, req: ChatPdfRequest, user: User = Depends(current_user)) -> ChatPdfResponse:
    db: OrmSession = SessionLocal()
    try:
        row = owned_file(db, user.id, file_id)
    finally:
        db.close()
    if row.kind != "pdf":
        raise HTTPException(status_code=400, detail="Not a PDF file")

    texts = page_texts(row.storage_path)
    if not any(t.strip() for t in texts):
        raise HTTPException(status_code=400, detail="PDF has no extractable text")

    if req.action == "eli5":
        page = min((req.page or 1), len(texts))
        ptext = texts[page - 1]
        if not ptext.strip():
            raise HTTPException(status_code=400, detail=f"Page {page} has no text")
        system = (
            "You are an explainer for students. Rewrite the page content given "
            "in the user message in plain, simple language (explain like I am "
            "5, but accurate). You may reference the page as [page N] where N "
            "is the page number given."
        )
        system, user_msg = guard_system_user(
            system, ptext[:6000], f"Page {page}: ")
        try:
            answer = asyncio.run(ilmu_chat([
                {"role": "system", "content": system},
                {"role": "user", "content": user_msg},
            ]))
        except Exception as e:  # ILMU down
            raise HTTPException(status_code=503, detail=f"ILMU unavailable: {type(e).__name__}")
        return ChatPdfResponse(answer=answer, citations=[
            Citation(page=page, text=ptext[:200].replace("\n", " ").strip())
        ])

    indices = top_pages(texts, req.question)
    context = _build_context(texts, indices)
    system = (
        "You are a research assistant answering questions about a PDF document. "
        "Answer ONLY using the document text in the user message. "
        "End your answer with a JSON array of citations, each {\"page\": <1-based page "
        "number from the PAGE markers>, \"text\": <short verbatim snippet from that page>}. "
        "Cite 1-3 pages. Do not cite pages that are not in the provided text."
    )
    untrusted = f"Question: {req.question[:1000]}\n\n{context}"
    system, user_msg = guard_system_user(system, untrusted)
    try:
        answer = asyncio.run(ilmu_chat([
            {"role": "system", "content": system},
            {"role": "user", "content": user_msg},
        ]))
    except Exception as e:  # ILMU down
        raise HTTPException(status_code=503, detail=f"ILMU unavailable: {type(e).__name__}")

    citations = _validate_citations(_extract_json_array(answer), texts)
    if not citations:
        # fallback: cite the top-scored page with a real snippet from it
        best = indices[0]
        snippet = _snippet(texts[best], req.question) or texts[best][:200].replace("\n", " ").strip()
        citations = [Citation(page=best + 1, text=snippet)]
    # strip the trailing JSON block from the displayed answer
    answer = re.sub(r"\s*\[[\s\S]*?\]\s*$", "", answer).strip() or answer
    return ChatPdfResponse(answer=answer, citations=citations)


def _extract_json_array(answer: str) -> Any:
    """Pull the last JSON array of {page,text} objects out of the answer text."""
    matches = re.findall(r"\[[\s\S]*?\]", answer)
    for m in reversed(matches):
        try:
            v = json.loads(m)
        except Exception:
            continue
        if isinstance(v, list):
            return v
    return None


@router.post("/{file_id}/translate", response_model=TranslateResponse)
def translate(file_id: str, req: TranslateRequest, user: User = Depends(current_user)) -> TranslateResponse:
    db: OrmSession = SessionLocal()
    try:
        row = owned_file(db, user.id, file_id)
    finally:
        db.close()
    if row.kind != "pdf":
        raise HTTPException(status_code=400, detail="Not a PDF file")
    texts = page_texts(row.storage_path)
    if req.page is not None:
        if req.page > len(texts):
            raise HTTPException(status_code=400, detail=f"Page {req.page} out of range ({len(texts)} pages)")
        source_text = texts[req.page - 1]
        src_desc = f"page {req.page}"
    else:
        source_text = "\n\n".join(texts)[:6000]
        src_desc = "the document (first pages)"

    if not source_text.strip():
        raise HTTPException(status_code=400, detail="No text to translate")

    pairs = {"en_id": ("English", "Indonesian"), "id_en": ("Indonesian", "English")}
    src, dst = pairs[req.direction]
    system = (
        f"You are an academic translator. Translate the text given in the user "
        f"message from {src} to {dst}, preserving the academic register, "
        "terminology, and structure. Output only the translation."
    )
    system, user_msg = guard_system_user(
        system, source_text[:6000], f"Translate {src_desc}: ")
    try:
        translation = asyncio.run(ilmu_chat([
            {"role": "system", "content": system},
            {"role": "user", "content": user_msg},
        ]))
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"ILMU unavailable: {type(e).__name__}")
    return TranslateResponse(translation=translation)
