"""F07 pipeline: PRISMA stages from retrieved set + cross-journal summary via ILMU.

Honesty rule: model is asked to tag claims [Jn]; code binds [Jn] to real
topic_journal ids from the credibility-passed set. Unbindable markers are
replaced with [unsourced] — never a fabricated citation.
"""
from __future__ import annotations

import asyncio
import logging
import os
import re
import time
from typing import Any

import httpx

from .db import TopicJournal
from .models import CredibilityResult, Paper

CREDIBILITY_THRESHOLD = 50  # rubric score >= 50 -> eligible
MARKER_RE = re.compile(r"\[J(\d+)\]")


def relevance_tokens(profile: dict[str, Any]) -> set[str]:
    from .sources import STOPWORDS, _tokens

    text = " ".join([
        profile.get("research_topic") or "",
        profile.get("field") or "",
        profile.get("department") or "",
    ])
    return {t for t in _tokens(text) if t not in STOPWORDS} or {"research"}


def is_relevant(paper: Paper, tokens: set[str]) -> bool:
    blob = f"{paper.title or ''} {paper.journal or ''}".lower()
    return any(t in blob for t in tokens)


def _topic_match_ratio(paper: Paper, tokens: set[str]) -> float:
    """QA-040: rasio token topik yang benar-benar muncul di judul/jurnal.

    Screening lama 'any single token' meloloskan hampir semua paper (119/119
    included). Screening baru: paper relevan bila >= 50% token topik ada di
    judul/jurnal (token tunggal -> 100% match tetap lolos).
    """
    if not tokens:
        return 1.0
    blob = f"{paper.title or ''} {paper.journal or ''}".lower()
    hit = sum(1 for t in tokens if t in blob)
    return hit / len(tokens)


def prisma_pipeline(
    papers: list[Paper],
    profile: dict[str, Any],
    rubric: dict[str, CredibilityResult],
) -> list[tuple[Paper, str, list[str]]]:
    """Compute PRISMA stage per paper: identified -> duplicates_removed ->
    screened -> eligible -> included. Returns (paper, stage, exclude_reasons)."""
    tokens = relevance_tokens(profile)
    out: list[tuple[Paper, str, list[str]]] = []
    for p in papers:
        reasons: list[str] = []
        c = rubric.get(p.id)
        score = c.score if c else 0
        if c and c.retracted:
            stage, reasons = "screened", ["retracted"]
        elif _topic_match_ratio(p, tokens) < 0.5:
            stage, reasons = "screened", [
                "not relevant to profile (<50% of topic terms in title/journal)"]
        elif score < CREDIBILITY_THRESHOLD:
            stage, reasons = "eligible", [f"credibility score {score} < {CREDIBILITY_THRESHOLD}"]
        else:
            stage = "included"
        out.append((p, stage, reasons))
    return out


def prisma_counts(rows: list[tuple[Paper, str, list[str]]], duplicates_removed: int,
                   identified: int | None = None) -> dict[str, dict[str, Any]]:
    """QA-040: hitungan PRISMA harus koheren (monoton menurun).

    identified: jumlah record SEBELUM dedup (pre-merge). Default len(rows)
    untuk caller lama (rows sudah post-dedup dan duplicates_removed=0).
    screened = identified - duplicates - screened_out; eligible = screened -
    eligible_out. PRISMA flow: records identified -> duplicates removed ->
    records screened -> records assessed for eligibility -> studies included.
    """
    identified_n = len(rows) if identified is None else identified
    screened_out = sum(1 for _, s, _ in rows if s == "screened")
    eligible_out = sum(1 for _, s, _ in rows if s == "eligible")
    included = sum(1 for _, s, _ in rows if s == "included")
    screened = identified_n - duplicates_removed - screened_out
    eligible = screened - eligible_out
    stages = [
        {"stage": "identified", "count": identified_n, "exclude_reasons": []},
        {"stage": "duplicates_removed", "count": duplicates_removed, "exclude_reasons": []},
        {"stage": "screened", "count": screened, "exclude_reasons": [r for _, s, rs in rows if s == "screened" for r in rs]},
        {"stage": "eligible", "count": eligible, "exclude_reasons": [r for _, s, rs in rows if s == "eligible" for r in rs]},
        {"stage": "included", "count": included, "exclude_reasons": []},
    ]
    return {s["stage"]: s for s in stages}


def papers_per_year(journals: list[TopicJournal]) -> dict[str, int]:
    hist: dict[int, int] = {}
    for j in journals:
        if j.prisma_stage == "included" and j.year:
            hist[j.year] = hist.get(j.year, 0) + 1
    return {str(y): hist[y] for y in sorted(hist)}


log = logging.getLogger(__name__)

# s2ui3: header rate-limit/quota ILMU yang relevan (case-insensitive saat dibaca)
_RATELIMIT_HEADERS = (
    "x-ratelimit-limit", "x-ratelimit-remaining", "x-ratelimit-reset-after",
    "x-quota-remaining",
)


def _ratelimit_info(r: httpx.Response) -> dict[str, str] | None:
    """Ambil header rate-limit/quota yang ADA saja (case-insensitive). None bila kosong."""
    out: dict[str, str] = {}
    for name in _RATELIMIT_HEADERS:
        v = r.headers.get(name)  # httpx headers case-insensitive
        if v is not None:
            out[name] = v
    return out or None


def _log_ilmu_chat(event: dict[str, Any], warning: bool, exc: BaseException | None = None) -> None:
    # s2ui3: satu baris json-ish; TIDAK ada teks user / Authorization / key.
    if exc is not None:
        event["error"] = type(exc).__name__
    if warning:
        log.warning("ilmu_chat %s", event)
    else:
        log.info("ilmu_chat %s", event)


async def ilmu_chat(messages: list[dict[str, str]], max_tokens: int = 600) -> str:
    """Call OpenAI-compatible ILMU endpoint. Raises on failure (caller handles)."""
    base = os.environ.get("ILMU_BASE_URL", "http://localhost:20128/v1").rstrip("/")
    key = os.environ.get("ILMU_API_KEY", "")
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    payload = {
        "model": os.environ.get("ILMU_MODEL", "il/ilmu-glm-5.3"),
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0.2,
    }
    t0 = time.monotonic()
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post(f"{base}/chat/completions", headers=headers, json=payload)
            latency_ms = round((time.monotonic() - t0) * 1000)
            rl = _ratelimit_info(r)
            _log_ilmu_chat(
                {"event": "ilmu_chat", "status": r.status_code, "model": payload["model"],
                 "latency_ms": latency_ms, "ratelimit": rl},
                warning=r.status_code == 429,
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]
    except Exception as e:  # noqa: BLE001 — log WARNING, tetap raise (kontrak caller tidak berubah)
        latency_ms = round((time.monotonic() - t0) * 1000)
        resp = getattr(e, "response", None)
        status = resp.status_code if resp is not None else None
        _log_ilmu_chat(
            {"event": "ilmu_chat", "status": status, "model": payload["model"],
             "latency_ms": latency_ms, "ratelimit": None},
            warning=True, exc=e,
        )
        raise


def _source_list(journals: list[TopicJournal]) -> str:
    lines = []
    for i, j in enumerate(journals, 1):
        authors = ", ".join(j.authors or []) or "Unknown"
        lines.append(f"[J{i}] {authors} ({j.year or 'n.d.'}). {j.title}. DOI: {j.doi or 'none'}.")
    return "\n".join(lines)


async def summarize(journals: list[TopicJournal], topic: str) -> dict[str, Any] | None:
    """Cross-journal summary with claim binding. Failure -> None (caller returns 200 + reason).

    M-5: instructions live in the system role; user role carries only data
    (topic + sources) so injected text cannot override the instructions.
    """
    if not journals:
        return None
    system = (
        "You are a research assistant that writes cross-journal literature summaries. "
        "Write a summary of 5-8 sentences. EVERY factual claim must be attributed "
        "to a source with a [Jn] marker matching the source list given by the user. "
        "Do not cite anything not in that list. Do not invent citations."
    )
    capped_topic = topic[:200]
    from .prompt_guard import guard_system_user

    untrusted = (f"Research topic: {capped_topic}\n\n"
                 f"Sources (only these are valid, cite as [Jn]):\n"
                 f"{_source_list(journals)}")
    system, user = guard_system_user(system, untrusted)
    try:
        text = await ilmu_chat([
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ])
    except Exception as e:  # noqa: BLE001 — any ILMU failure degrades gracefully
        return {"summary": None, "reason": f"ilmu_unavailable: {type(e).__name__}", "claims": []}

    # Bind markers to real journal ids; unbindable -> [unsourced]
    ids = [j.id for j in journals]
    seen: set[int] = set()
    claims: list[dict[str, Any]] = []

    def bind(m: re.Match[str]) -> str:
        n = int(m.group(1))
        if 1 <= n <= len(ids):
            seen.add(n)
            return m.group(0)
        return "[unsourced]"

    bound = MARKER_RE.sub(bind, text)
    for n in sorted(seen):
        claims.append({"marker": f"[J{n}]", "journal_id": ids[n - 1]})
    return {"summary": bound, "reason": None, "claims": claims}
