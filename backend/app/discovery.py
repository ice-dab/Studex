"""W13 F2: query understanding — expand_keywords(query) -> EN+BM keywords.

LLM (ilmu_chat) bila ILMU_API_KEY ada; heuristic sinonim + tabel BM->EN
sebagai fallback non-LLM. Never hard-fails: LLM down -> heuristic.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
from typing import Any

from .research import ilmu_chat  # noqa: F401 — patched in tests; no cycle (research imports db/models only)

MAX_KEYWORDS = 8

# ponytail: tabel kecil BM->EN + sinonim bidang umum. Upgrade: file istilah
# per-bidang atau stemming BM saat coverage dirasa kurang.
BM_TO_EN: dict[str, str] = {
    "pembelajaran": "learning",
    "mesin": "machine",
    "pendidikan": "education",
    "kesan": "impact",
    "penyelidikan": "research",
    "kajian": "study",
    "universiti": "university",
    "pelajar": "student",
    "guru": "teacher",
    "pengajaran": "teaching",
    "teknologi": "technology",
    "maklumat": "information",
    "sains": "science",
    "komputer": "computer",
    "data": "data",
    "analisis": "analysis",
    "kesihatan": "health",
    "persekitaran": "environment",
    "ekonomi": "economics",
    "pengurusan": "management",
    "tingkah": "behavior",
    "laku": "behavior",
    "kaedah": "method",
    "keberkesanan": "effectiveness",
    "kecerdasan": "intelligence",
    "buatan": "artificial",
}

SYNONYMS: dict[str, list[str]] = {
    "ml": ["machine learning"],
    "machine": ["machine learning"],
    "learning": ["education"],
    "ai": ["artificial intelligence"],
    "dl": ["deep learning"],
    "deep": ["deep learning"],
    "nlp": ["natural language processing"],
    "education": ["pedagogy", "teaching"],
    "student": ["learner"],
    "survey": ["review", "systematic review"],
    "kesan": ["impact"],
}

STOP = {"dan", "di", "ke", "dari", "untuk", "yang", "dalam", "the", "of",
        "in", "for", "a", "an", "on", "and", "to", "with"}


def _tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-zA-Z0-9\-]+", (text or "").lower()) if t not in STOP]


def _heuristik(query: str) -> list[str]:
    toks = _tokens(query)[:6]
    out: list[str] = []
    # 1) original (normalized) query first
    if toks:
        out.append(" ".join(toks))
    # 2) BM->EN translation tokens
    translated = [BM_TO_EN.get(t, t) for t in toks]
    if translated != toks and " ".join(translated) not in out:
        out.append(" ".join(translated))
    # 3) synonym expansion per token + bigrams
    for t in toks:
        for syn in SYNONYMS.get(t, [])[:1]:
            if syn not in out:
                out.append(syn)
    # 4) combinations like "machine learning education"
    if len(toks) >= 2:
        combo = " ".join(translated[:3])
        if combo not in out:
            out.append(combo)
    return out[:MAX_KEYWORDS]


def _parse_llm_json(text: str) -> list[str] | None:
    m = re.search(r"\[.*\]", text or "", re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    if not isinstance(data, list):
        return None
    out = [str(k).strip().lower() for k in data if str(k).strip()][:MAX_KEYWORDS]
    return out or None


async def _llm_keywords(query: str) -> list[str] | None:
    if not os.environ.get("ILMU_API_KEY"):
        return None
    system = (
        "You expand research queries into search keywords. Reply ONLY with a JSON "
        "array of 3-8 keyword phrases (English + Bahasa Melayu where natural): "
        'synonyms, related terms, broader/narrower terms. Example: ["machine '
        'learning education", "AI pedagogy", "pembelajaran mesin pendidikan"].'
    )
    from .prompt_guard import guard_system_user

    system, user = guard_system_user(system, query[:300])
    try:
        text = await ilmu_chat([
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ], max_tokens=200)
    except Exception:  # noqa: BLE001 — LLM down is expected, degrade silently
        return None
    return _parse_llm_json(text)


def expand_keywords(query: str) -> list[str]:
    """Sync facade: LLM bila aktif, else heuristic. Bounded, never raises."""
    query = (query or "").strip()
    if not query:
        return []
    llm: list[str] | None = None
    try:
        llm = asyncio.run(_llm_keywords(query))
    except Exception:  # noqa: BLE001 — event-loop edge cases fall back
        llm = None
    base = llm or _heuristik(query)
    # heuristic as supplement when LLM returns too little
    if llm and len(llm) < 3:
        for extra in _heuristik(query):
            if extra not in base:
                base.append(extra)
    return base[:MAX_KEYWORDS]


def primary_query(keywords: list[str]) -> str:
    return keywords[0] if keywords else "research"


def merged_queries(keywords: list[str]) -> list[str]:
    """Query list for parallel fetch: primary + at most 2 alternates."""
    return keywords[:3]
