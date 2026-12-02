"""F01b guided intake: deterministic query composition from profile + parallel fetch.

Sources: Semantic Scholar + OpenAlex + Crossref + CORE (W13, httpx, parallel),
dedup by DOI/title (+ fuzzy title+year+first-author W13), credibility rubric
applied by caller. TTL cache ~15 min. Graceful degrade: any source failure is
skipped — never 500. Timeouts + 1 retry per source.
"""
from __future__ import annotations

import asyncio
import difflib
import os
import re
import time
from typing import Any

import httpx

from .models import Paper

SEMANTIC_SCHOLAR_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
OPENALEX_URL = "https://api.openalex.org/works"
CROSSREF_URL = "https://api.crossref.org/works"
CORE_API_URL = "https://api.core.ac.uk/v3/search/works"
UNPAYWALL_URL = "https://api.unpaywall.org/v2"

TTL_SECONDS = 900  # ~15 min, per PRD
_cache: dict[str, tuple[float, list[Paper]]] = {}
_cache_max = 128

FETCH_TIMEOUT = 15  # per attempt, W13 (was 10)
RETRIES = 1  # one retry per source, W13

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


async def _fetch_with_retry(fetcher, *args):
    """One retry per source (W13); caller handles final failure gracefully."""
    last: Exception | None = None
    for _ in range(RETRIES + 1):
        try:
            return await fetcher(*args)
        except Exception as e:  # noqa: BLE001 — degrade, never raise
            last = e
            await asyncio.sleep(0.5)
    raise last or RuntimeError("fetch failed")


async def _fetch_semantic_scholar(query: str, limit: int) -> list[Paper]:
    params = {
        "query": query,
        "limit": min(limit, 100),
        "fields": "title,authors,year,citationCount,isRetracted,externalIds,venue,url,publicationVenue,publicationTypes,abstract,openAccessPdf",
    }
    async with httpx.AsyncClient(timeout=FETCH_TIMEOUT) as client:
        r = await client.get(SEMANTIC_SCHOLAR_URL, params=params, headers=_ss_headers())
        r.raise_for_status()
        data = r.json().get("data") or []
    out: list[Paper] = []
    for it in data:
        ext = it.get("externalIds") or {}
        doi = ext.get("DOI")
        venue = (it.get("publicationVenue") or {}).get("display_name") or it.get("venue")
        pub_types = it.get("publicationTypes") or []
        doc_type = _ss_doc_type(pub_types)
        oa_pdf = (it.get("openAccessPdf") or {}).get("url")
        abstract = (it.get("abstract") or "").strip()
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
            doc_type=doc_type,
            has_abstract=bool(abstract),
            oa_url=oa_pdf or None,
            abstract=abstract or None,
        ))
    return out


_SS_TYPE_MAP = {
    "JournalArticle": "article", "Review": "review", "Conference": "conference",
    "BookChapter": "book-chapter", "Preprint": "preprint",
}


def _ss_doc_type(pub_types: list) -> str | None:
    for t in (pub_types or []):
        if t in _SS_TYPE_MAP:
            return _SS_TYPE_MAP[t]
    return None


OA_SELECT = ",".join([
    "id", "title", "authorships", "publication_year", "cited_by_count", "doi",
    "primary_location", "type", "language", "is_retracted", "abstract_inverted_index",
    "fwci", "open_access",
])

_OA_TYPE_MAP = {
    "article": "article", "review": "review", "book-chapter": "book-chapter",
    "proceedings-article": "conference", "report": "other", "preprint": "preprint",
}


def _oa_abstract_present(inv: dict | None) -> bool:
    return bool(inv) and len(inv) > 20


def _oa_abstract(inv: dict | None) -> str | None:
    """W14 F5: rebuild abstract text from OpenAlex abstract_inverted_index."""
    if not inv or len(inv) <= 20:
        return None
    try:
        pos: list[tuple[int, str]] = []
        for word, idxs in inv.items():
            for i in idxs:
                pos.append((int(i), word))
        pos.sort()
        return " ".join(w for _, w in pos) or None
    except Exception:  # noqa: BLE001 — malformed index, degrade to None
        return None


def _clean_jats(abstract: str) -> str:
    """W14 F5: Crossref abstracts carry JATS XML tags — strip them."""
    text = re.sub(r"<[^>]+>", " ", abstract or "")
    return re.sub(r"\s+", " ", text).strip()


def _oa_doc_type(t: str | None) -> str | None:
    return _OA_TYPE_MAP.get((t or "").lower())


async def _fetch_openalex(query: str, limit: int) -> list[Paper]:
    """OpenAlex search. Cursor pagination when limit > 100 (mailto pool helps)."""
    collected: list[Paper] = []
    cursor: str | None = "*"
    remaining = limit
    async with httpx.AsyncClient(timeout=FETCH_TIMEOUT) as client:
        while remaining > 0:
            per_page = min(remaining, 200)
            params: dict[str, Any] = {
                "search": query,
                "per-page": per_page,
                "select": OA_SELECT,
                "cursor": cursor,
            }
            key = os.environ.get("OPENALEX_API_KEY")
            headers = {"api_key": key} if key else {}  # keyless works; mailto improves pool
            email = os.environ.get("OPENALEX_EMAIL", "team@studex.app")  # polite placeholder
            params["mailto"] = email
            r = await client.get(OPENALEX_URL, params=params, headers=headers)
            r.raise_for_status()
            body = r.json()
            data = body.get("results") or []
            for it in data:
                loc = (it.get("primary_location") or {})
                source = loc.get("source") or {}
                doi = it.get("doi")
                doi = doi.replace("https://doi.org/", "") if isinstance(doi, str) else None
                oa_info = it.get("open_access") or {}
                collected.append(Paper(
                    id=(it.get("id") or "").replace("https://openalex.org/", ""),
                    title=(it.get("title") or it.get("display_name") or ""),
                    authors=[a.get("author", {}).get("display_name") or "" for a in (it.get("authorships") or [])],
                    year=it.get("publication_year"),
                    citation_count=it.get("cited_by_count") or 0,
                    is_retracted=bool(it.get("is_retracted")),
                    doi=doi,
                    source_url=doi and f"https://doi.org/{doi}" or (it.get("id") or None),
                    journal=source.get("display_name") or None,
                    publisher=(source.get("host_organization_name") if isinstance(source.get("host_organization_name"), str) else None),
                    doc_type=_oa_doc_type(it.get("type")),
                    language=(it.get("language") or None),
                    fwci=it.get("fwci"),
                    has_abstract=_oa_abstract_present(it.get("abstract_inverted_index")),
                    abstract=_oa_abstract(it.get("abstract_inverted_index")),
                    oa_url=oa_info.get("oa_url"),
                    is_doaj=bool(source.get("is_in_doaj")),
                    venue_h_index=source.get("h_index") if isinstance(source.get("h_index"), int) else None,
                    venue_citedness=source.get("2yr_mean_citedness") if isinstance(source.get("2yr_mean_citedness"), (int, float)) else None,
                ))
            remaining -= len(data)
            cursor = (body.get("meta") or {}).get("next_cursor")
            if not cursor or not data:
                break
    return collected


async def _fetch_crossref(query: str, limit: int) -> list[Paper]:
    params = {
        "query.bibliographic": query,
        "rows": min(limit, 100),
        "select": "DOI,title,author,issued,container-title,publisher,is-referenced-by-count,type,abstract,update-to,language",
    }
    async with httpx.AsyncClient(timeout=FETCH_TIMEOUT) as client:
        r = await client.get(CROSSREF_URL, params=params)
        r.raise_for_status()
        items = ((r.json() or {}).get("message") or {}).get("items") or []
    out: list[Paper] = []
    for it in items:
        doi = (it.get("DOI") or "").lower()
        if not doi:
            continue
        title = " ".join(it.get("title") or [])
        year = None
        issued = (it.get("issued") or {}).get("date-parts") or []
        if issued and isinstance(issued[0], list) and issued[0]:
            year = issued[0][0]
        authors = [(a.get("family", "") + " " + a.get("given", "")).strip()
                   for a in (it.get("author") or [])]
        journal = " ".join(it.get("container-title") or []) or None
        update_to = it.get("update-to") or {}
        is_retracted = str((update_to.get("type") or "")).lower() == "retraction"
        doc_type = "article" if (it.get("type") or "") in ("journal-article", "proceedings-article") else None
        if (it.get("type") or "") == "proceedings-article":
            doc_type = "conference"
        out.append(Paper(
            id=doi.replace("/", "_"),
            title=title,
            authors=[a for a in authors if a],
            year=year,
            citation_count=it.get("is-referenced-by-count") or 0,
            is_retracted=is_retracted,
            doi=doi,
            source_url=f"https://doi.org/{doi}",
            journal=journal,
            publisher=it.get("publisher") or None,
            doc_type=doc_type,
            has_abstract=bool((it.get("abstract") or "").strip()),
            abstract=_clean_jats(it.get("abstract") or "") or None,
            language=it.get("language") or None,
        ))
    return out


async def _fetch_core(query: str, limit: int) -> list[Paper]:
    key = os.environ.get("CORE_API_KEY")
    if not key:
        return []  # optional source: skip silently without key
    params = {"q": query, "limit": min(limit, 100)}
    headers = {"Authorization": f"Bearer {key}"}
    async with httpx.AsyncClient(timeout=FETCH_TIMEOUT) as client:
        r = await client.get(CORE_API_URL, params=params, headers=headers)
        r.raise_for_status()
        body = r.json() or {}
    results = body.get("results") if isinstance(body, dict) else body
    if isinstance(results, dict):  # some CORE versions wrap in {"results": [...]}
        results = results.get("results")
    out: list[Paper] = []
    for it in (results or []):
        out.append(Paper(
            id=str(it.get("id") or ""),
            title=it.get("title") or "",
            authors=[a.get("name") or "" for a in (it.get("authors") or [])],
            year=it.get("yearPublished") or it.get("publicationYear"),
            citation_count=it.get("citationCount") or 0,
            doi=it.get("doi") or None,
            source_url=(it.get("downloadUrl") or it.get("fullTextUrl") or None),
            journal=(it.get("journals") or [{}])[0].get("title") if it.get("journals") else None,
            doc_type=_oa_doc_type(it.get("documentType") or it.get("document_type")),
            language=it.get("language") or None,
            oa_url=it.get("downloadUrl") or None,
        ))
    return out


def _norm_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (title or "").lower())


FUZZY_RATIO_THRESHOLD = 0.92


def _first_author_key(p: Paper) -> str:
    a = (p.authors or [""])[0] or ""
    return re.sub(r"[^a-z]", "", a.lower())[:12]


def _is_fuzzy_dup(a: Paper, b: Paper) -> bool:
    """Title similarity >= 0.92 + same year + same first-author key.

    ponytail: difflib ratio on normalized titles over-matches 'Paper 1 ...' vs
    'Paper 2 ...' (differing by one digit but same length). Guard: differing
    digits in the titles => distinct numbered records (paper families, test
    fixtures). Remove the digit guard when titles are pre-verified unique.
    """
    if not a.title or not b.title:
        return False
    if a.year is not None and b.year is not None and a.year != b.year:
        return False
    ka, kb = _first_author_key(a), _first_author_key(b)
    if ka and kb and ka != kb:
        return False
    ra, rb = _norm_title(a.title), _norm_title(b.title)
    ratio = difflib.SequenceMatcher(None, ra, rb).ratio()
    if ratio < FUZZY_RATIO_THRESHOLD:
        return False
    da = set(re.findall(r"\d", a.title))
    db = set(re.findall(r"\d", b.title))
    if da != db:  # numbered-record guard (see docstring)
        return False
    return True


def dedup(papers: list[Paper]) -> tuple[list[Paper], int]:
    """Dedup by DOI, then exact normalized title, then fuzzy title+year+first author.

    Fuzzy dup keeps the richer record (more non-None metadata fields wins).
    Returns (unique, duplicates_removed).
    """
    seen_doi: set[str] = set()
    unique: list[Paper] = []
    removed = 0

    def _richness(p: Paper) -> int:
        return sum(1 for f in (p.doi, p.journal, p.publisher, p.doc_type, p.oa_url, p.fwci, p.abstract) if f) \
            + (1 if p.has_abstract else 0) + (1 if p.authors else 0)

    for p in papers:
        if p.doi:
            if p.doi.lower() in seen_doi:
                removed += 1
                continue
            seen_doi.add(p.doi.lower())
        # exact title match (same title + compatible year)
        t = _norm_title(p.title)
        exact = next((u for u in unique
                      if t and _norm_title(u.title) == t
                      and (p.year is None or u.year is None or p.year == u.year)), None)
        if exact is not None:
            removed += 1
            if _richness(p) > _richness(exact):
                unique[unique.index(exact)] = p
            continue
        # fuzzy
        if t:
            fuzzy = next((u for u in unique if _is_fuzzy_dup(u, p)), None)
            if fuzzy is not None:
                removed += 1
                if _richness(p) > _richness(fuzzy):
                    unique[unique.index(fuzzy)] = p
                continue
        unique.append(p)
    return unique, removed


async def unpaywall_enrich(papers: list[Paper]) -> list[str]:
    """Add OA PDF links via Unpaywall. Skips silently without email env or on error.

    Returns list of DOIs that got an oa_url (for progress reporting).
    """
    email = os.environ.get("UNPAYWALL_EMAIL")
    enriched: list[str] = []
    if not email:
        return enriched
    async with httpx.AsyncClient(timeout=FETCH_TIMEOUT) as client:
        for p in papers[:40]:  # ponytail: cap 40 lookups per run — rate friendly
            if not p.doi or p.oa_url:
                continue
            try:
                r = await client.get(f"{UNPAYWALL_URL}/{p.doi}", params={"email": email})
                r.raise_for_status()
                best = (r.json() or {}).get("best_oa_location") or {}
                if best.get("url_for_pdf") or best.get("url"):
                    p.oa_url = best.get("url_for_pdf") or best.get("url")
                    enriched.append(p.doi)
            except Exception:  # noqa: BLE001 — enrich is best-effort
                continue
    return enriched


OPENALEX_WORK_URL = "https://api.openalex.org/works"


async def citation_chain_expansion(seeds: list[Paper], max_extra: int = 30) -> list[Paper]:
    """Depth-1: references + cited-by for top-3 seeds via OpenAlex works/{id}.

    Best-effort: OpenAlex failure or non-OpenAlex ids -> returns [] silently.
    """
    out: list[Paper] = []
    seeds = [s for s in seeds[:3] if s.id and s.id.startswith("W")]
    if not seeds:
        return out
    email = os.environ.get("OPENALEX_EMAIL", "team@studex.app")
    select = OA_SELECT + ",referenced_works"
    async with httpx.AsyncClient(timeout=FETCH_TIMEOUT) as client:
        for s in seeds:
            try:
                r = await client.get(f"{OPENALEX_WORK_URL}/{s.id}",
                                     params={"select": select, "mailto": email})
                r.raise_for_status()
                work = r.json()
            except Exception:  # noqa: BLE001
                continue
            ref_ids = (work.get("referenced_works") or [])[:20]
            cited_ids: list[str] = []
            try:
                r2 = await client.get(f"{OPENALEX_WORK_URL}", params={
                    "filter": f"cites:{s.id}", "per-page": 20, "select": OA_SELECT,
                    "mailto": email,
                })
                r2.raise_for_status()
                cited_ids = [w.get("id", "").replace("https://openalex.org/", "")
                             for w in (r2.json().get("results") or [])]
            except Exception:  # noqa: BLE001
                pass
            for wid in (ref_ids + cited_ids)[:max_extra]:
                if not wid:
                    continue
                try:
                    rw = await client.get(f"{OPENALEX_WORK_URL}/{wid}",
                                          params={"select": OA_SELECT, "mailto": email})
                    rw.raise_for_status()
                    it = rw.json()
                except Exception:  # noqa: BLE001
                    continue
                source = ((it.get("primary_location") or {}).get("source") or {})
                doi = it.get("doi")
                doi = doi.replace("https://doi.org/", "") if isinstance(doi, str) else None
                oa_info = it.get("open_access") or {}
                out.append(Paper(
                    id=(it.get("id") or "").replace("https://openalex.org/", ""),
                    title=(it.get("title") or ""),
                    authors=[a.get("author", {}).get("display_name") or "" for a in (it.get("authorships") or [])],
                    year=it.get("publication_year"),
                    citation_count=it.get("cited_by_count") or 0,
                    is_retracted=bool(it.get("is_retracted")),
                    doi=doi,
                    source_url=doi and f"https://doi.org/{doi}" or (it.get("id") or None),
                    journal=source.get("display_name") or None,
                    publisher=source.get("host_organization_name") if isinstance(source.get("host_organization_name"), str) else None,
                    doc_type=_oa_doc_type(it.get("type")),
                    language=it.get("language") or None,
                    fwci=it.get("fwci"),
                    has_abstract=_oa_abstract_present(it.get("abstract_inverted_index")),
                    abstract=_oa_abstract(it.get("abstract_inverted_index")),
                    oa_url=oa_info.get("oa_url"),
                    is_doaj=bool(source.get("is_in_doaj")),
                    venue_h_index=source.get("h_index") if isinstance(source.get("h_index"), int) else None,
                    venue_citedness=source.get("2yr_mean_citedness") if isinstance(source.get("2yr_mean_citedness"), (int, float)) else None,
                    source="openalex_citation_chain",
                ))
                if len(out) >= max_extra:
                    return out
    return out


_SOURCE_FETCHERS = {
    "semantic_scholar": "_fetch_semantic_scholar",
    "openalex": "_fetch_openalex",
    "crossref": "_fetch_crossref",
    "core": "_fetch_core",
}


async def guided_fetch(profile: dict[str, Any], limit: int = 20) -> dict[str, Any]:
    """F01b/W13: compose query, fetch all sources in parallel (retry x1 each),
    dedup (DOI + exact title + fuzzy). Target: raise limit for dedup >= 100.

    Never raises on source failure — degrades gracefully. Returns
    {query, papers, sources_used, errors, duplicates_removed, progress}.
    """
    query = compose_query(profile)
    cache_key = f"{query}:{limit}"
    cached = _get_cache(cache_key)
    if cached is not None:
        return {"query": query, "papers": cached, "sources_used": ["cache"], "errors": [],
                "duplicates_removed": 0, "progress": ["cache_hit"]}

    progress: list[str] = [f"query_expansion:{query}"]
    tasks: dict[str, Any] = {}
    for name, attr in _SOURCE_FETCHERS.items():
        if name == "core" and not os.environ.get("CORE_API_KEY"):
            progress.append("source_skipped:core:no_key")
            continue  # optional source: no task at all without key
        fetcher = globals()[attr]
        tasks[name] = asyncio.ensure_future(_fetch_with_retry(fetcher, query, limit))
    errors: list[str] = []
    results: dict[str, list[Paper]] = {}
    done, pending = await asyncio.wait(
        tasks.values(), timeout=30, return_when=asyncio.ALL_COMPLETED,
    )
    for name, task in tasks.items():
        if task in done and task.exception() is None:
            results[name] = task.result()
            progress.append(f"source_done:{name}:{len(results[name])}")
        else:
            msg = f"{name}: unavailable"
            if task in done and task.exception() is not None:
                msg = f"{name}: {type(task.exception()).__name__}"
            errors.append(msg)
            progress.append(f"source_failed:{name}")
    for name, task in tasks.items():
        if name not in results and not task.done():
            task.cancel()

    if not results:  # all dead
        return {"query": query, "papers": [], "sources_used": [], "errors": errors,
                "duplicates_removed": 0, "progress": progress}

    merged: list[Paper] = []
    sources_used: list[str] = []
    for name in ("semantic_scholar", "openalex", "crossref", "core"):
        if name in results:
            sources_used.append(name)
            for p in results[name]:
                merged.append(p.model_copy(update={"source": name}))

    progress.append(f"merged:{len(merged)}")
    unique, removed = dedup(merged)
    progress.append(f"deduped:{len(unique)}:-{removed}")
    _set_cache(cache_key, unique)
    return {"query": query, "papers": unique, "sources_used": sources_used, "errors": errors,
            "duplicates_removed": removed, "progress": progress}
