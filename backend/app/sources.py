"""F01b guided intake: deterministic query composition from profile + parallel fetch.

Sources: Semantic Scholar + OpenAlex + Crossref + CORE (W13, httpx, parallel),
dedup by DOI/title (+ fuzzy title+year+first-author W13), credibility rubric
applied by caller. TTL cache ~15 min. Graceful degrade: any source failure is
skipped — never 500. Timeouts + 1 retry per source.
"""
from __future__ import annotations

import asyncio
import difflib
import html
import os
import re
import time
from datetime import datetime, timezone
from typing import Any

import httpx

from .models import Paper

SEMANTIC_SCHOLAR_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
OPENALEX_URL = "https://api.openalex.org/works"
CROSSREF_URL = "https://api.crossref.org/works"

# ---- s2ui8 (RUN_ID=s2uifinal-20261207-owl): default 5 tahun terakhir ----
# Helper tahun dipakai guided_fetch + jalur ask (projects.literature_search).
# Override eksplisit user ("papers from 2015", dsb.) diparse dari pertanyaan;
# tanpa itu default = tahun berjalan - 4.
_RE_YEAR_RANGE = re.compile(
    r"\b(1[89]\d\d|20\d\d)\s*(?:-|–|—|to|hingga|sampai|s\/d)\s*"
    r"(1[89]\d\d|20\d\d)\b")
_RE_YEAR_FROM = re.compile(
    r"\b(?:from|since|sejak|dari|tahun)\s+(1[89]\d\d|20\d\d)\b")
_RE_YEAR_BARE = re.compile(r"\b(1[89]\d\d|20\d\d)\b")
DEFAULT_YEARS = 5


def _current_year() -> int:
    return datetime.now(timezone.utc).year


def recent_years_cutoff() -> int:
    """Batas bawah tahun default (5 tahun terakhir, inklusif tahun berjalan)."""
    return _current_year() - DEFAULT_YEARS + 1


def parse_year_range(text: str) -> tuple[int | None, int | None]:
    """(min, max) tahun eksplisit di teks user; (None, None) bila tidak ada.
    Pola: "2015-2020", "from 2015", "since 2015", "sejak 2015", "dari 2015",
    atau tahun telanjang. Rentang terbalik dinormalkan (min<=max)."""
    t = (text or "").lower()
    m = _RE_YEAR_RANGE.search(t)
    if m:
        y1, y2 = int(m.group(1)), int(m.group(2))
        return min(y1, y2), max(y1, y2)
    m = _RE_YEAR_FROM.search(t)
    if m:
        return int(m.group(1)), None
    m = _RE_YEAR_BARE.search(t)
    if m:
        return int(m.group(1)), None
    return None, None
CORE_API_URL = "https://api.core.ac.uk/v3/search/works/"  # trailing slash: CORE 301-redirect tanpa ini, httpx default tidak follow
UNPAYWALL_URL = "https://api.unpaywall.org/v2"

TTL_SECONDS = 900  # ~15 min, per PRD
_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_cache_max = 128

FETCH_TIMEOUT = 15  # per attempt, W13 (was 10)
RETRIES = 1  # one retry per source, W13
RETRY_AFTER_DEFAULT = 30.0  # 429 tanpa header Retry-After
RETRY_AFTER_CAP = 60.0  # cap jeda tunggu 429 utk dev UX — jangan blok request lebih
RATE_LIMIT_COOLDOWN = 90  # negative cache 429 per sumber, 60–120s (anti burst)
_neg_cache: dict[str, float] = {}  # source -> cooldown deadline (time.monotonic())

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


def _get_cache(key: str) -> dict[str, Any] | None:
    hit = _cache.get(key)
    if hit and hit[0] > time.monotonic():
        return hit[1]
    return None


def _set_cache(key: str, payload: dict[str, Any]) -> None:
    if len(_cache) > _cache_max:  # simple reset — small local app
        _cache.clear()
    _cache[key] = (time.monotonic() + TTL_SECONDS, payload)


def _ss_headers() -> dict[str, str]:
    key = os.environ.get("SEMANTIC_SCHOLAR_API_KEY")
    return {"x-api-key": key} if key else {}


def _retry_after_seconds(exc: Exception) -> float:
    """429: baca header Retry-After (default 30s), cap 60s utk dev UX."""
    resp = getattr(exc, "response", None)
    raw = resp.headers.get("Retry-After") if resp is not None else None
    try:
        val = float(raw) if raw else RETRY_AFTER_DEFAULT
    except ValueError:
        val = RETRY_AFTER_DEFAULT
    return max(0.0, min(val, RETRY_AFTER_CAP))


async def _fetch_with_retry(fetcher, *args, **kwargs):
    """One retry per source (W13); caller handles final failure gracefully.

    429 khusus (bug rl-20261205): tunggu sesuai Retry-After (cap 60s) sekali,
    lalu retry. Non-429 tetap jeda 0.5s seperti sebelumnya.
    """
    last: Exception | None = None
    for _ in range(RETRIES + 1):
        try:
            return await fetcher(*args, **kwargs)
        except Exception as e:  # noqa: BLE001 — degrade, never raise
            last = e
            if _is_429(e):
                # retry terakhir 429: jangan tidur lagi, langsung lempar
                if _ == RETRIES:
                    break
                await asyncio.sleep(_retry_after_seconds(e))
            else:
                await asyncio.sleep(0.5)
    raise last or RuntimeError("fetch failed")


def _is_429(exc: Exception) -> bool:
    resp = getattr(exc, "response", None)
    return getattr(resp, "status_code", None) == 429


async def _fetch_semantic_scholar(query: str, limit: int,
                                  year_min: int | None = None,
                                  year_max: int | None = None) -> list[Paper]:
    params = {
        "query": query,
        "limit": min(limit, 100),
        "fields": "title,authors,year,citationCount,externalIds,venue,url,publicationVenue,publicationTypes,abstract,openAccessPdf",
    }
    if year_min is not None or year_max is not None:
        # s2ui8: rentang tahun S2 (min bila ada; max di-clamp ke min utk
        # sintaks rentang tunggal pubYearRange S2).
        lo = year_min if year_min is not None else recent_years_cutoff()
        hi = year_max if year_max is not None else max(lo, _current_year())
        params["year"] = f"{min(lo, hi)}-{max(lo, hi)}"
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
            title=_clean_text(it.get("title")),
            authors=_clean_authors([a.get("name") or "" for a in (it.get("authors") or [])]),
            year=it.get("year"),
            citation_count=it.get("citationCount") or 0,
            is_retracted=False,  # ponytail: S2 API tidak dukung field isRetracted (400); retraction flag via Crossref update_to
            doi=doi,
            source_url=(f"https://doi.org/{doi}" if doi else (it.get("url") or None)),
            journal=_clean_text(venue) or None,
            publisher=_clean_text((it.get("publicationVenue") or {}).get("publisher")) or None,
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


def _clean_text(raw: str | None) -> str:
    """QA-041: normalisasi teks provider di boundary ingest.

    Crossref (kadang OpenAlex) mengirim JATS/micro-markup plus entity HTML
    ('&lt;b&gt;', '&amp;') yang tersimpan mentah lalu bocor ke judul, abstrak,
    nama jurnal, sitasi. html.unescape DULU (entity bisa membungkus tag:
    '&lt;b&gt;'), lalu strip tag, lalu rapikan whitespace. Untuk teks polos
    tanpa entity/tag hasil identik — jadi aman dipakai untuk semua provider.
    """
    if not raw:
        return ""
    text = html.unescape(raw)
    # loop: unescape bisa memunculkan entity baru ('&amp;amp;')
    prev = None
    while text != prev:
        prev = text
        text = html.unescape(text)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _clean_authors(authors: list[str]) -> list[str]:
    return [a for a in (_clean_text(a) for a in authors) if a]


def _oa_doc_type(t: str | None) -> str | None:
    return _OA_TYPE_MAP.get((t or "").lower())


async def _fetch_openalex(query: str, limit: int, language: str | None = None,
                          year_min: int | None = None,
                          year_max: int | None = None) -> list[Paper]:
    """OpenAlex search. Cursor pagination when limit > 100 (mailto pool helps).
    M8b B7: param language (default EN) — filter hasil non-EN sejak sumber.
    s2ui8: year_min/year_max -> filter from_publication_date."""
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
            if language or year_min is not None or year_max is not None:
                # srcfix-20261206-owl: param 'language' tidak valid lagi (400);
                # filter language:en terbukti 200 via curl.
                # s2ui8: year filter digabung di filter yang sama.
                parts: list[str] = []
                if language:
                    parts.append(f"language:{language}")
                if year_min is not None:
                    parts.append(f"from_publication_date:{year_min}-01-01")
                if year_max is not None:
                    parts.append(f"to_publication_date:{year_max}-12-31")
                params["filter"] = ",".join(parts)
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
                    title=_clean_text(it.get("title") or it.get("display_name")),
                    authors=_clean_authors([a.get("author", {}).get("display_name") or "" for a in (it.get("authorships") or [])]),
                    year=it.get("publication_year"),
                    citation_count=it.get("cited_by_count") or 0,
                    is_retracted=bool(it.get("is_retracted")),
                    doi=doi,
                    source_url=doi and f"https://doi.org/{doi}" or (it.get("id") or None),
                    journal=_clean_text(source.get("display_name")) or None,
                    publisher=(_clean_text(source.get("host_organization_name"))
                               if isinstance(source.get("host_organization_name"), str) else None),
                    doc_type=_oa_doc_type(it.get("type")),
                    language=(it.get("language") or None),
                    fwci=it.get("fwci"),
                    has_abstract=_oa_abstract_present(it.get("abstract_inverted_index")),
                    abstract=_clean_text(_oa_abstract(it.get("abstract_inverted_index"))) or None,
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


async def _fetch_crossref(query: str, limit: int,
                          year_min: int | None = None,
                          year_max: int | None = None) -> list[Paper]:
    params = {
        "query.bibliographic": query,
        "rows": min(limit, 100),
        # ponytail: 'language' tidak valid lagi di select Crossref (API kini
        # 400 "select-not-available") — kolom Paper.language jadi None dari
        # sumber ini; upgrade: pakai field 'language' non-select bila API
        # menyediakannya kembali.
        "select": "DOI,title,author,issued,container-title,publisher,is-referenced-by-count,type,abstract,update-to",
    }
    if year_min is not None or year_max is not None:
        # s2ui8: filter tahun eksplisit (bukan select) — support API Crossref.
        ff = params.get("filter") or ""
        if year_min is not None:
            ff = f"from-pub-date:{year_min}-01-01"
        if year_max is not None:
            ff = f"{ff}," if ff else ""
            ff += f"until-pub-date:{year_max}-12-31"
        params["filter"] = ff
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
        # QA-041: Crossref kirim entity + JATS di title/abstract/journal
        title = _clean_text(title)
        year = None
        issued = (it.get("issued") or {}).get("date-parts") or []
        if issued and isinstance(issued[0], list) and issued[0]:
            year = issued[0][0]
        # QA-039: Crossref family/given terbalik konvensi penyimpanan.
        # Provider lain memberi 'Given Family'; APA/IEEE formatter di
        # citations.py/drafts.py mengasumsikan 'Given Family'. Simpan
        # normal yang sama supaya 'Marianus, D.' (family=Dabingaya,
        # given=Marianus) benar, bukan 'Dabingaya, M.'.
        authors = _clean_authors([
            ((a.get("given", "") + " " + a.get("family", "")) if (a.get("given") or a.get("family"))
             else (a.get("name") or ""))  # QA-041: entity di nama org juga dibersihkan
            for a in (it.get("author") or [])])
        journal = _clean_text(" ".join(it.get("container-title") or [])) or None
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
            publisher=_clean_text(it.get("publisher")) or None,
            doc_type=doc_type,
            has_abstract=bool((it.get("abstract") or "").strip()),
            abstract=_clean_text(_clean_jats(it.get("abstract") or "")) or None,
            language=it.get("language") or None,
        ))
    return out


async def _fetch_core(query: str, limit: int,
                      year_min: int | None = None,
                      year_max: int | None = None) -> list[Paper]:
    key = os.environ.get("CORE_API_KEY")
    if not key:
        return []  # optional source: skip silently without key
    params = {"q": query, "limit": min(limit, 100)}
    if year_min is not None or year_max is not None:
        # s2ui8: CORE v3 pakai yearPublished range di q (+ filter lokal).
        lo = year_min if year_min is not None else recent_years_cutoff()
        hi = year_max if year_max is not None else _current_year()
        lo, hi = min(lo, hi), max(lo, hi)
        params["q"] = f"{query} yearPublished:[{lo} TO {hi}]"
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
        y = it.get("yearPublished") or it.get("publicationYear")
        if (year_min is not None and isinstance(y, int) and y < year_min) \
                or (year_max is not None and isinstance(y, int) and y > year_max):
            continue  # s2ui8: filter tahun lokal (q-range CORE best-effort)
        out.append(Paper(
            id=str(it.get("id") or ""),
            title=_clean_text(it.get("title")),
            authors=_clean_authors([a.get("name") or "" for a in (it.get("authors") or [])]),
            year=it.get("yearPublished") or it.get("publicationYear"),
            citation_count=it.get("citationCount") or 0,
            doi=it.get("doi") or None,
            source_url=(it.get("downloadUrl") or it.get("fullTextUrl") or None),
            journal=_clean_text((it.get("journals") or [{}])[0].get("title")) if it.get("journals") else None,
            doc_type=_oa_doc_type(it.get("documentType") or it.get("document_type")),
            # srcfix-20261206-owl: CORE v3 kirim language sebagai dict
            # {'code': 'en', 'name': 'English'} -> ambil 'code'.
            language=(it.get("language") or {}).get("code")
            if isinstance(it.get("language"), dict) else (it.get("language") or None),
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
                    title=_clean_text(it.get("title")),
                    authors=_clean_authors([a.get("author", {}).get("display_name") or "" for a in (it.get("authorships") or [])]),
                    year=it.get("publication_year"),
                    citation_count=it.get("cited_by_count") or 0,
                    is_retracted=bool(it.get("is_retracted")),
                    doi=doi,
                    source_url=doi and f"https://doi.org/{doi}" or (it.get("id") or None),
                    journal=_clean_text(source.get("display_name")) or None,
                    publisher=(_clean_text(source.get("host_organization_name"))
                               if isinstance(source.get("host_organization_name"), str) else None),
                    doc_type=_oa_doc_type(it.get("type")),
                    language=it.get("language") or None,
                    fwci=it.get("fwci"),
                    has_abstract=_oa_abstract_present(it.get("abstract_inverted_index")),
                    abstract=_clean_text(_oa_abstract(it.get("abstract_inverted_index"))) or None,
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


def source_errors_of(fetched: dict[str, Any]) -> list[dict[str, str]]:
    """M8b: {source, reason} untuk FE 'sumber X tidak tersedia'."""
    out: list[dict[str, str]] = []
    for e in fetched.get("source_errors") or []:
        if isinstance(e, dict):
            out.append({"source": e.get("source", ""), "reason": e.get("reason", "")})
        else:  # legacy "name: reason" string
            name, _, reason = str(e).partition(":")
            out.append({"source": name.strip(), "reason": reason.strip()})
    return out


async def guided_fetch(profile: dict[str, Any], limit: int = 20) -> dict[str, Any]:
    """M8b B4: dua query (frasa + kata kunci) fetch paralel per sumber,
    dedup, rerank relevansi. Never raises on source failure.

    Returns {query, queries, papers, sources_used, source_errors, errors,
    duplicates_removed, relevance_dropped, progress, per_source}.
    """
    from .credibility import score_paper
    from .relevance import expand_query, rerank

    query = compose_query(profile)
    context = (profile.get("context") or profile.get("project_context") or "")
    expansion = expand_query(query, context)
    queries = expansion["queries"][:2]
    cache_key = f"{query}|{context}|{limit}"
    cached = _get_cache(cache_key)
    if cached is not None:
        return dict(cached, query=query, cache_hit=True)

    now = time.monotonic()
    # negative cache 429: sumber dalam cooldown -> skip task (graceful), tanpa
    # memukul ulang API yang sudah throttle (bug rl-20261205)
    rate_limited = [name for name, dl in _neg_cache.items() if dl > now]

    progress: list[str] = [f"query_expansion:{query}"]
    tasks: dict[str, asyncio.Task] = {}
    source_errors: list[dict[str, str]] = []
    errors: list[str] = []
    per_source: dict[str, dict[str, Any]] = {}
    # S1 B1: filter bahasa TIDAK lagi default 'en' (bug recall query non-EN);
    # hanya dipakai bila profile.language eksplisit di-set user.
    target_lang = (profile.get("language") or "").strip().lower() or None
    # s2ui8 (RUN_ID=s2uifinal-20261207-owl): default 5 tahun terakhir untuk
    # semua search; override eksplisit user (parse dari query/teks) dipatuhi.
    # Konvensi kunci: 'year_min'/'year_max' ADA di profile = eksplisit;
    # tidak ada -> default cutoff; None eksplisit = tanpa filter.
    if "year_min" in profile or "year_max" in profile:
        q_min = profile.get("year_min")
        q_max = profile.get("year_max")
    else:
        q_min, q_max = parse_year_range(f"{query} {context}")
        if q_min is None and q_max is None:
            q_min = recent_years_cutoff()  # default 5 tahun
    for name, attr in _SOURCE_FETCHERS.items():
        if name == "core" and not os.environ.get("CORE_API_KEY"):
            progress.append("source_skipped:core:no_key")
            continue  # optional source: no task at all without key
        if name in rate_limited:
            progress.append(f"source_skipped:{name}:rate_limited")
            per_source.setdefault(name, {"query": None, "count": 0})["error"] = "rate limited (cooldown)"
            source_errors_entry = {"source": name, "reason": "rate limited (cooldown)"}
            source_errors.append(source_errors_entry)
            errors.append(f"{name}: rate limited (cooldown)")
            continue
        fetcher = globals()[attr]
        for q in queries:
            fq = name + ":" + q
            # S1 B1: kw language hanya bila target_lang eksplisit (profile
            # user memilih bahasa); tanpa itu -> tanpa filter bahasa.
            # s2ui8: kw year_min/year_max utk sumber yang mendukung.
            kw = ({k: v for k, v in {
                "language": target_lang if name == "openalex" else None,
                "year_min": q_min,
                "year_max": q_max,
            }.items() if v is not None})
            tasks[fq] = asyncio.ensure_future(
                _fetch_with_retry(fetcher, q, limit, **kw))
    done, pending = await asyncio.wait(
        tasks.values(), timeout=30, return_when=asyncio.ALL_COMPLETED,
    )
    for fq, task in tasks.items():
        name, q = fq.split(":", 1)
        src = per_source.setdefault(name, {"query": None, "count": 0})
        if task in done and task.exception() is None:
            n = len(task.result())
            src["count"] += n
            if src["query"] is None or (src["query"] != queries[0] and q == queries[0]):
                src["query"] = q
            progress.append(f"source_done:{name}:{n}")
        else:
            exc = task.exception() if task in done else None
            resp = getattr(exc, "response", None) if exc is not None else None
            status = getattr(resp, "status_code", None) if resp is not None else None
            if task not in done or exc is None:
                reason = "timeout"
            elif status is not None:
                reason = f"HTTP {status}"
            else:
                reason = f"error: {type(exc).__name__}"
            if status == 429:
                # negative cache: burst user tidak spam sumber yang throttle
                _neg_cache[name] = time.monotonic() + RATE_LIMIT_COOLDOWN
                reason = "rate limited (429)"
            src["error"] = reason
            source_errors.append({"source": name, "reason": reason})
            errors.append(f"{name}: {reason}")
            progress.append(f"source_failed:{name}:{reason}")
    for fq, task in tasks.items():
        if not task.done():
            task.cancel()

    if not any(v.get("count") for v in per_source.values()):
        return {"query": query, "queries": queries, "papers": [], "sources_used": [],
                "source_errors": source_errors, "errors": errors,
                "duplicates_removed": 0, "relevance_dropped": [], "progress": progress,
                "per_source": per_source}

    merged: list[Paper] = []
    sources_used: list[str] = []
    for name in ("semantic_scholar", "openalex", "crossref", "core"):
        if per_source.get(name, {}).get("count"):
            sources_used.append(name)
            for q in queries:
                fq = name + ":" + q
                task = tasks.get(fq)
                if task and task in done and task.exception() is None:
                    for p in task.result():
                        merged.append(p.model_copy(update={"source": name}))

    progress.append(f"merged:{len(merged)}")
    unique, removed = dedup(merged)
    progress.append(f"deduped:{len(unique)}:-{removed}")
    # M8b B7: paper non-EN yang lolos filter -> terjemahan judul+abstrak
    # (label bahasa asli tetap; fallback jujur bila LLM tidak aktif).
    from .langdetect import translate_text

    for p in unique:
        if (p.language or "").lower() in ("", "en") or not target_lang:
            continue
        p.translated_title = translate_text(p.title or "", target_lang)
        if (p.abstract or "").strip():
            p.translated_abstract = translate_text(p.abstract or "", target_lang)
    # B4 rerank: relevansi dulu lalu kredibilitas; paper relevansi rendah dibuang
    kept, relevance_dropped = rerank(unique, query, context,
                                     credibility_of=lambda p: score_paper(p).score)
    progress.append(f"reranked:{len(kept)}:-{len(relevance_dropped)}")
    out = {"query": query, "queries": queries, "papers": kept,
           "sources_used": sources_used, "source_errors": source_errors,
           "errors": errors, "duplicates_removed": removed,
           "relevance_dropped": [d["title"] for d in relevance_dropped],
           "progress": progress, "per_source": per_source}
    _set_cache(cache_key, out)
    return out
