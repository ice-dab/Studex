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

    # --- start/end helpers ---
    def handle_starttag(self, tag, attrs):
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
            d = {k: (v or "") for k, v in attrs}
            name = (d.get("name") or "").lower()
            content = d.get("content") or ""
            if name == "description" and content.strip():
                self.meta_desc.append(content.strip())

    def handle_endtag(self, tag):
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


def extract_main_text(html: str) -> dict[str, Any]:
    """-> {text, language, title, meta_description}.

    Prioritas: gabungan blok <article>/<main>/<p> terpanjang; fallback
    meta description (bila tidak ada blok cukup panjang).
    """
    p = _TextExtract()
    try:
        p.feed(html)
    except Exception:  # noqa: BLE001 — halaman cacat -> meta fallback
        pass
    body = " ".join(p.blocks)
    if len(body) < 120:
        body = " ".join(p.meta_desc)
    text = body[:20000]
    lang = detect_language(p.title + " " + text)
    return {"text": text, "language": lang, "title": p.title,
            "meta_description": " ".join(p.meta_desc)}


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
    summary = extractive_summary(ex["text"])
    translated = None
    if ex["language"] != target_lang:
        translated = translate_text(ex["text"][:2000], target_lang)
    out = {"ok": True, "url": url, "title": ex["title"] or None,
           "text": ex["text"], "summary": summary,
           "language": ex["language"], "translated": translated,
           "cached": False}
    _cache[url] = (time.monotonic() + CACHE_TTL_SECONDS, out)
    return out


def find_urls(question: str) -> list[str]:
    """URL https di pertanyaan chat (maks 3, sisakan chat singkat)."""
    return re.findall(r"https://[^\s)\]<>\"']+", question or "")[:3]
