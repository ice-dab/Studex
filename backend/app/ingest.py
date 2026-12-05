# RUN_ID=473942a4-1576-460d-9f7e-a040601354e1
"""M8b B8: ingest URL server-side untuk chat.

fetch URL (SSRF-guard https+public, pola pdfstudio) -> extract teks
(readability sederhana: <article>/<main>/<p> terpanjang; fallback meta
description) -> deteksi bahasa -> terjemah bila perlu -> ringkasan
(ekstraktif deterministik; LLM hanya bila aktif). Cache per URL (TTL).

Jawaban jujur bila ekstraksi gagal — bukan 'belum ada dokumen' generik.
ponytail: html.parser stdlib (tanpa dependensi baru); readability
penuh (readability-lxml) bila halaman nyata prod terbukti buruk.
"""
from __future__ import annotations

import asyncio
import ipaddress
import re
import socket
import time
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx

from .langdetect import detect_language, translate_text

INGEST_TIMEOUT = httpx.Timeout(15.0, connect=5.0)
MAX_PAGE_BYTES = 2 * 1024 * 1024
MAX_REDIRECTS = 3
CACHE_TTL_SECONDS = float(
    __import__("os").environ.get("M8B_INGEST_CACHE_TTL_S", "3600"))
_cache: dict[str, tuple[float, dict[str, Any]]] = {}

_NOISY = re.compile(r"bibtex|cite|citation|export|nav|menu|breadcrumb", re.I)
# Label UI portal riset Pure (FI/EN) — dibuang SETELAH fallback body (RUN_ID=859b64a3)
# RUN_ID=54093c80: ejaan nyata prod 'Tutkimustuotos' (bukan 'Tutkimustuodos') dan
# 'käännös:' (tanpa 'e'); frasa tipe = segmen '›' (lazy {0,120}? lama tidak pernah
# memakan frasa -> sisa 'Artikkeli › ...' bocor).
_PURE_LABEL = re.compile(
    r"(?:Julkaisun otsikon käännös(?:en)?)\s*:"  # FI: label terjemahan judul ('käännös:' nyata, 'käännöksen' varian)
    r"|(?:Translation of the (?:publication|work) title)\s*:"  # EN
    # FI: "Tutkimustuotos: Artikkeli › Tieteellinen › vertaisarvioitu" (frasa panjang)
    r"|Tutkimustuo[td]os?(?::\s?[^\n.›,]{1,40}(?:\s*›\s*[^\n.›,]{1,40}){1,3}(?=\s|$|,)|(?=\s|$))"
    # EN: "Research output: Scientific › Article › peer reviewed"
    r"|Research outputs?(?::\s?[^\n.›,]{1,40}(?:\s*›\s*[^\n.›,]{1,40}){1,3}(?=\s|$|,)|(?=\s|$))",
    re.I)
_VOID = {"meta", "br", "img", "input", "link", "hr", "source", "wbr"}
_BLOCK_TAGS = {"script", "style", "noscript", "nav", "header", "footer",
               "aside", "form", "svg", "iframe"}


class _TextExtract(HTMLParser):
    """Kumpulkan teks <article>/<main>/<p>; buang block-tag + nav/footer."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.meta_desc: list[str] = []
        self.title: str = ""
        self._in_title = False
        self._title_buf: list[str] = []
        self._cur_meta: dict[str, str] = {}
        self._in_meta = False
        self.blocks: list[str] = []
        self._buf: list[str] = []
        self._depth = 0          # di dalam <article>/<main>/<p>
        self._block_depth = 0    # di dalam tag buangan
        self.meta: dict[str, list[str]] = {}
        self.jsonld: list[str] = []
        self._in_ld = False
        self._noisy_tag = ""     # tag pembuka blok class/id bibtex|cite|nav...
        self._noisy_n = 0

    # --- start/end helpers ---
    def _meta(self, attrs) -> None:
        d = {k: (v or "") for k, v in attrs}
        name = (d.get("name") or d.get("property") or "").lower()
        content = (d.get("content") or "").strip()
        if name and content:
            self.meta.setdefault(name, []).append(content)

    def handle_starttag(self, tag, attrs):
        if tag == "script" and (dict(attrs).get("type") or "").lower() == "application/ld+json":
            self._in_ld = True
            self.jsonld.append("")
        if self._noisy_tag:
            if tag == self._noisy_tag:
                self._noisy_n += 1
            return
        if tag not in _VOID and tag not in _BLOCK_TAGS:
            d = {k: (v or "") for k, v in attrs}
            if _NOISY.search((d.get("class") or "") + " " + (d.get("id") or "")):
                self._noisy_tag, self._noisy_n = tag, 1
                self._buf = []
                return
        if tag == "meta":
            self._meta(attrs)
        if tag in _BLOCK_TAGS:
            self._block_depth += 1
            return
        if tag == "title":
            self._in_title = True
            self._title_buf = []
        if tag == "meta":
            d = {k: (v or "") for k, v in attrs}
            name = (d.get("name") or "").lower()
            content = d.get("content") or ""
            if name == "description" and content.strip():
                self.meta_desc.append(content.strip())
            return  # void element
        if tag in ("article", "main", "p"):
            self._depth += 1
            if tag == "p":
                self._flush_p()

    def handle_startendtag(self, tag, attrs):
        if tag == "meta":
            self._meta(attrs)
            d = {k: (v or "") for k, v in attrs}
            name = (d.get("name") or "").lower()
            content = d.get("content") or ""
            if name == "description" and content.strip():
                self.meta_desc.append(content.strip())

    def handle_endtag(self, tag):
        if tag == "script":
            self._in_ld = False
        if self._noisy_tag:
            if tag == self._noisy_tag:
                self._noisy_n -= 1
                if self._noisy_n == 0:
                    self._noisy_tag = ""
                    self._buf = []
            return
        if tag in _BLOCK_TAGS:
            self._block_depth = max(0, self._block_depth - 1)
            return
        if tag == "title":
            self._in_title = False
            self.title = "".join(self._title_buf).strip()
        if tag in ("article", "main", "p"):
            self._depth = max(0, self._depth - 1)
            if tag == "p":
                self._flush_p()

    def handle_data(self, data):
        if self._in_ld and self.jsonld:
            self.jsonld[-1] += data
        if self._noisy_tag:
            return
        if self._block_depth:
            return
        if self._in_title:
            self._title_buf.append(data)
            return
        if self._depth:
            self._buf.append(data)

    def _flush_p(self) -> None:
        text = re.sub(r"\s+", " ", "".join(self._buf)).strip()
        self._buf = []
        if len(text) >= 40:  # blok sangat pendek = navigasi/keterangan
            self.blocks.append(text)


def _first(p: _TextExtract, *names: str) -> str:
    for n in names:
        if p.meta.get(n):
            return p.meta[n][0]
    return ""


def _ld_article(p: _TextExtract) -> dict[str, Any]:
    """JSON-LD Article/ScholarlyArticle pertama (headline/author/description)."""
    import json
    for raw in p.jsonld:
        try:
            data = json.loads(raw)
        except ValueError:
            continue
        for node in (data if isinstance(data, list) else [data]):
            if isinstance(node, dict) and str(node.get("@type", "")).endswith("Article"):
                return node
    return {}


def _strip_pure_labels(text: str) -> str:
    """Buang label UI portal Pure + rapikan spasi/urutan pemisah sisa strip."""
    cleaned = _PURE_LABEL.sub(" ", text or "")
    cleaned = re.sub(r"\s*›\s*(?= ›|\s*$)", "", cleaned)  # › menggantung setelah strip
    return re.sub(r"\s+", " ", cleaned).strip(" :›")


def extract_main_text(html: str) -> dict[str, Any]:
    """-> {text, language, title, meta_description, authors, abstract, date}.

    Prioritas: meta citation_*/dc.*/og:*, JSON-LD Article; baru blok
    <article>/<main>/<p> (tanpa blok bibtex/cite/nav); fallback meta description.
    Abstrak dipisah dari metadata: `text` = abstrak bila cukup panjang.
    """
    p = _TextExtract()
    try:
        p.feed(html)
    except Exception:  # noqa: BLE001 — halaman cacat -> meta fallback
        pass
    ld = _ld_article(p)
    title = (_first(p, "citation_title", "dc.title", "og:title")
             or str(ld.get("headline") or "") or p.title)
    authors = p.meta.get("citation_author") or p.meta.get("dc.creator") or []
    if not authors:
        la = ld.get("author") or []
        la = la if isinstance(la, list) else [la]
        authors = [a.get("name") if isinstance(a, dict) else str(a) for a in la]
        authors = [a for a in authors if a]
    date = (_first(p, "citation_publication_date", "citation_date", "dc.date")
            or str(ld.get("datePublished") or ""))
    abstract = re.sub(r"\s+", " ", _first(
        p, "citation_abstract", "dc.description", "og:description")
        or str(ld.get("description") or "")).strip()
    meta_desc = " ".join(p.meta_desc)
    body = abstract
    if len(body) < 120:
        # fallback: 1-3 blok <p> terpanjang yang bersih, bukan gabungan semua
        blocks = [b for b in p.blocks if len(b.strip()) >= 40]
        body = " ".join(sorted(blocks, key=len, reverse=True)[:3])
    if len(body) < 120:
        body = abstract or meta_desc
    text = _strip_pure_labels(body)[:20000]  # label portal Pure di sini, sebelum detect_language
    lang = detect_language(title + " " + text)
    return {"text": text, "language": lang, "title": title,
            "meta_description": meta_desc, "authors": authors,
            "abstract": abstract, "date": date}


def core_text(ex: dict[str, Any], limit: int = 1200) -> str:
    """Judul + abstrak/inti, dipotong di batas kalimat (maks `limit`)."""
    title = ex.get("title") or ""
    body = (ex.get("abstract") or ex.get("text") or "").strip()
    body = _strip_pure_labels(body)
    room = limit - len(title) - 2
    if len(body) > room:
        cut = body[:max(room, 0)]
        m = list(re.finditer(r"[.!?](?=\s|$)", cut))
        body = cut[:m[-1].end()] if m else cut
    return (title + ". " + body).strip()[:limit]


def _check_public_https(url: str) -> str:
    """SA-04 pattern: https ke host dengan semua IP publik."""
    u = urlparse(url)
    host = (u.hostname or "").lower()
    if u.scheme != "https" or not host or u.username or u.password:
        raise ValueError("URL harus https publik")
    try:
        infos = socket.getaddrinfo(host, u.port or 443, proto=socket.IPPROTO_TCP)
    except (socket.gaierror, UnicodeError) as e:
        raise ValueError("host tidak resolve") from e
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        ip = getattr(ip, "ipv4_mapped", None) or ip
        if not ip.is_global or ip.is_multicast:
            raise ValueError("host tidak diizinkan")
    return host


async def _fetch_html(url: str) -> str:
    """Fetch dengan SSRF guard + cap ukuran. Raise ValueError/HTTPError."""
    host = _check_public_https(url)
    async with httpx.AsyncClient(timeout=INGEST_TIMEOUT, follow_redirects=False) as client:
        for _ in range(MAX_REDIRECTS + 1):
            r = await client.get(url)
            if r.is_redirect:
                nxt = urljoin(url, r.headers.get("location", ""))
                if _check_public_https(nxt) != host:
                    raise ValueError("redirect host lain ditolak")
                url = nxt
                continue
            r.raise_for_status()
            ctype = (r.headers.get("content-type") or "").lower()
            if "html" not in ctype and "text" not in ctype:
                raise ValueError(f"tipe konten bukan HTML: {ctype or 'unknown'}")
            buf = bytearray()
            async for chunk in r.aiter_bytes():
                buf += chunk
                if len(buf) > MAX_PAGE_BYTES:
                    break
            return bytes(buf[:MAX_PAGE_BYTES]).decode("utf-8", errors="replace")
    raise ValueError("terlalu banyak redirect")


_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")


def extractive_summary(text: str, max_sentences: int = 3) -> str:
    """Ringkasan ekstraktif: kalimat pertama + 2 kalimat paling 'informative'
    (kata unik terbanyak, bobot panjang). Deterministik, tanpa LLM.
    """
    sents = [s.strip() for s in _SENT_SPLIT.split(text or "") if len(s.strip()) > 30]
    if not sents:
        return (text or "").strip()[:300]
    scored = []
    for i, s in enumerate(sents[:40]):
        words = set(s.lower().split())
        scored.append((len(words), -i, s))
    scored.sort(reverse=True)
    keep = [s for _, _, s in scored[:max_sentences - 1]]
    first = sents[0]
    out = [first] + [k for k in keep if k != first]
    return " ".join(out)[:1200]


async def ingest_url(url: str, target_lang: str = "en") -> dict[str, Any]:
    """-> {ok, url, title, text, summary, language, translated, cached,
    error?}. Jawaban jujur bila gagal (ok=False + error manusiawi)."""
    cached = _cache.get(url)
    if cached and cached[0] > time.monotonic():
        return dict(cached[1], cached=True)
    try:
        html = await _fetch_html(url)
        ex = extract_main_text(html)
    except Exception as e:  # noqa: BLE001 — jawaban jujur, never raise
        name = type(e).__name__
        hint = ""
        if "404" in str(e):
            hint = " Halaman tidak ditemukan (404) — coba periksa link."
        elif "403" in str(e) or "401" in str(e):
            hint = " Situs memblokir akses otomatis — coba buka di browser dan salin teksnya."
        elif name in ("ConnectTimeout", "ReadTimeout", "TimeoutError"):
            hint = " Situs lambat merespons — coba lagi nanti."
        elif "resolve" in str(e) or "GaiError" in name:
            hint = " Host tidak dikenal — coba periksa link."
        out = {"ok": False, "url": url, "title": None, "text": None,
               "summary": None, "language": None, "translated": None,
               "cached": False,
               "error": f"Halaman tidak bisa dibaca ({name}).{hint} "
                        "Coba salin-tempel teksnya langsung ke chat."}
        return out
    if len((ex["text"] or "").strip()) < 80:
        out = {"ok": False, "url": url, "title": ex["title"] or None,
               "text": None, "summary": None,
               "language": ex["language"], "translated": None, "cached": False,
               "error": "Halaman tidak bisa dibaca — hanya berisi "
                        "navigasi/konten dinamis, teks utama tidak ditemukan. "
                        "Coba buka link-nya dan salin-tempel teks yang relevan."}
        return out
    head = ex["title"] or ""
    if ex.get("authors"):
        head += f" — {', '.join(ex['authors'][:6])}"
    if ex.get("date"):
        head += f" ({ex['date']})"
    summary = (head + ". " if head else "") + extractive_summary(ex["text"])
    translated = None
    if ex["language"] != target_lang:
        # translate_text pakai asyncio.run -> harus di thread (loop sudah jalan)
        translated = await asyncio.to_thread(translate_text, core_text(ex), target_lang)
    out = {"ok": True, "url": url, "title": ex["title"] or None,
           "text": ex["text"], "summary": summary,
           "authors": ex.get("authors"), "language": ex["language"],
           "translated": translated,
           "cached": False}
    _cache[url] = (time.monotonic() + CACHE_TTL_SECONDS, out)
    return out


def find_urls(question: str) -> list[str]:
    """URL https di pertanyaan chat (maks 3, sisakan chat singkat)."""
    return re.findall(r"https://[^\s)\]<>\"']+", question or "")[:3]
