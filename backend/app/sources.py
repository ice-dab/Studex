"""F01b guided intake: deterministic query composition from profile + parallel fetch.

Sources: Semantic Scholar + OpenAlex (httpx, parallel), dedup by DOI/title,
credibility rubric applied by caller. TTL cache ~15 min. Graceful degrade:
Semantic Scholar failure falls back to OpenAlex — never 500.
"""
from __future__ import annotations

import asyncio
import os
import re
import time
from typing import Any

import httpx

from .models import Paper

SEMANTIC_SCHOLAR_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
OPENALEX_URL = "https://api.openalex.org/works"

TTL_SECONDS = 900  # ~15 min, per PRD
_cache: dict[str, tuple[float, list[Paper]]] = {}
_cache_max = 128

LEVEL_SYNONYMS: dict[str, list[str]] = {
    "undergraduate": ["undergraduate", "introduction", "tutorial", "survey"],
    "high_school": ["introduction", "simple", "overview"],
    "masters": ["review", "survey", "advanced"],
    "phd": ["state-of-the-art", "advanced", "novel", "survey"],
    # unknown levels fall back to nothing (keep query short)
}

STOPWORDS = {"in", "of", "the", "and", "for", "a", "an", "on", "with", "to", "using", "use"}


def _tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-zA-Z0-9\-]+", (text or "").lower()) if t not in STOPWORDS]


def compose_query(profile: dict[str, Any]) -> str:
    """Deterministic: field keywords + topic terms + level synonyms (F01b)."""
    parts: list[str] = []
    topic = _tokens(profile.get("research_topic") or "")
    if topic:
        parts.append(" ".join(topic))
    field = _tokens(profile.get("field") or "")
    if field:
        parts.append(" ".join(field))
    synonyms = LEVEL_SYNONYMS.get((profile.get("level") or "").lower(), [])
    if synonyms:
        parts.append(synonyms[0])
    return " ".join(parts[:3]) or " ".join(topic) or "research"


def _get_cache(key: str) -> list[Paper] | None:
    hit = _cache.get(key)
    if hit and hit[0] > time.monotonic():
        return hit[1]
    return None


def _set_cache(key: str, papers: list[Paper]) -> None:
    if len(_cache) > _cache_max:  # simple reset — small local app
        _cache.clear()
    _cache[key] = (time.monotonic() + TTL_SECONDS, papers)


def _ss_headers() -> dict[str, str]:
    key = os.environ.get("SEMANTIC_SCHOLAR_API_KEY")
    return {"x-api-key": key} if key else {}


async def _fetch_semantic_scholar(query: str, limit: int) -> list[Paper]:
    params = {
        "query": query,
        "limit": min(limit, 100),
        "fields": "title,authors,year,citationCount,isRetracted,externalIds,venue,url,publicationVenue",
    }
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(SEMANTIC_SCHOLAR_URL, params=params, headers=_ss_headers())
        r.raise_for_status()
        data = r.json().get("data") or []
    out: list[Paper] = []
    for it in data:
        ext = it.get("externalIds") or {}
        doi = ext.get("DOI")
        venue = (it.get("publicationVenue") or {}).get("display_name") or it.get("venue")
        out.append(Paper(
            id=it.get("paperId") or "",
            title=it.get("title") or "",
            authors=[a.get("name") or "" for a in (it.get("authors") or [])],
            year=it.get("year"),
            citation_count=it.get("citationCount") or 0,
            is_retracted=bool(it.get("isRetracted")),
            doi=doi,
            source_url=(f"https://doi.org/{doi}" if doi else (it.get("url") or None)),
            journal=venue or None,
            publisher=(it.get("publicationVenue") or {}).get("publisher") or None,
        ))
    return out


async def _fetch_openalex(query: str, limit: int) -> list[Paper]:
    params: dict[str, Any] = {
        "search": query,
        "per-page": min(limit, 100),
        "select": "id,title,authorships,publication_year,cited_by_count,doi,primary_location",
    }
    key = os.environ.get("OPENALEX_API_KEY")
    headers = {"api_key": key} if key else {}  # keyless works; mailto improves pool
    email = os.environ.get("OPENALEX_EMAIL")
    if email:
        params["mailto"] = email
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(OPENALEX_URL, params=params, headers=headers)
        r.raise_for_status()
        data = r.json().get("results") or []
    out: list[Paper] = []
    for it in data:
        loc = (it.get("primary_location") or {})
        source = loc.get("source") or {}
        doi = it.get("doi")
        doi = doi.replace("https://doi.org/", "") if isinstance(doi, str) else None
        out.append(Paper(
            id=(it.get("id") or "").replace("https://openalex.org/", ""),
            title=(it.get("title") or it.get("display_name") or ""),
            authors=[a.get("author", {}).get("display_name") or "" for a in (it.get("authorships") or [])],
            year=it.get("publication_year"),
            citation_count=it.get("cited_by_count") or 0,
            is_retracted=False,  # OpenAlex has no isRetracted flag in this select
            doi=doi,
            source_url=doi and f"https://doi.org/{doi}" or (it.get("id") or None),
            journal=source.get("display_name") or None,
            publisher=(source.get("host_organization_name") if isinstance(source.get("host_organization_name"), str) else None),
        ))
    return out


def _norm_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (title or "").lower())


def dedup(papers: list[Paper]) -> tuple[list[Paper], int]:
    """Dedup by DOI then normalized title. Returns (unique, duplicates_removed)."""
    seen_doi: set[str] = set()
    seen_title: set[str] = set()
    unique: list[Paper] = []
    removed = 0
    for p in papers:
        if p.doi:
            if p.doi.lower() in seen_doi:
                removed += 1
                continue
            seen_doi.add(p.doi.lower())
        t = _norm_title(p.title)
        if t and t in seen_title:
            removed += 1
            continue
        if t:
            seen_title.add(t)
        unique.append(p)
    return unique, removed


async def guided_fetch(profile: dict[str, Any], limit: int = 20) -> dict[str, Any]:
    """F01b: compose query, fetch both sources in parallel, dedup.

    Never raises on source failure — degrades gracefully. Returns
    {query, papers, sources_used, errors}.
    """
    query = compose_query(profile)
    cache_key = f"{query}:{limit}"
    cached = _get_cache(cache_key)
    if cached is not None:
        return {"query": query, "papers": cached, "sources_used": ["cache"], "errors": []}

    tasks = [_fetch_semantic_scholar(query, limit), _fetch_openalex(query, limit)]
    ss_task, oa_task = asyncio.ensure_future(tasks[0]), asyncio.ensure_future(tasks[1])
    errors: list[str] = []
    results: dict[str, list[Paper]] = {}
    done, pending = await asyncio.wait(
        [ss_task, oa_task], timeout=15, return_when=asyncio.ALL_COMPLETED
    )
    for name, task in (("semantic_scholar", ss_task), ("openalex", oa_task)):
        if task in done and task.exception() is None:
            results[name] = task.result()
        else:
            msg = f"{name}: unavailable"
            if task in done and task.exception() is not None:
                msg = f"{name}: {type(task.exception()).__name__}"
            errors.append(msg)
    # If wait timed out, tasks still running — await non-blocking leftovers
    for name, task in (("semantic_scholar", ss_task), ("openalex", oa_task)):
        if task not in results and not task.done():
            task.cancel()

    if not results:  # both dead
        return {"query": query, "papers": [], "sources_used": [], "errors": errors}

    merged: list[Paper] = []
    sources_used: list[str] = []
    for name in ("semantic_scholar", "openalex"):
        if name in results:
            sources_used.append(name)
            for p in results[name]:
                merged.append(p.model_copy(update={"source": name}))

    unique, removed = dedup(merged)
    _set_cache(cache_key, unique)
    return {"query": query, "papers": unique, "sources_used": sources_used, "errors": errors, "duplicates_removed": removed}
