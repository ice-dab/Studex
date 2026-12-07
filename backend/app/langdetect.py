# RUN_ID=cd8a80a2-59d0-4158-ac4c-415a12a4849b
"""M8b B7: deteksi bahasa ringan (charset deterministik) + terjemahan.

Deteksi: distribusi karakter khusus per bahasa + heuristik ASCII.
Terjemahan: ILMU LLM bila aktif; fallback jujur (label bahasa + teks asli).
M8b-3 F5: teks yang diterjemahkan dibungkus delimiter
BEGIN/END_UNTRUSTED_DATA + instruksi sistem mengabaikan instruksi di
dalam data (mitigasi prompt-injection dari halaman ter-ingest).
Tanpa dependensi baru (ponytail) — akurasi cukup untuk label + routing.
Upgrade: fasttext lid.176 bila misklasifikasi jadi masalah.
"""
from __future__ import annotations

import asyncio
import logging
import os
from typing import Any

log = logging.getLogger(__name__)

# rentang karakter khas (satu bahasa paling spesifik menang)
# ponytail: 6 bahasa yang muncul di OpenAlex paling sering di Eropa/Asia;
# tambah tabel bila temuan sir menunjukkan bahasa lain lolos sebagai 'en'.
_CHARSET = {
    "fi": set("åäöÅÄÖ"),
    "tr": set("çğıöşüÇĞİÖŞÜ"),
    "de": set("äöüßÄÖÜ"),
    "fr": set("àâçéèêëîïôùûœÀÂÇÉÈÊËÎÏÔÙÛŒ"),
    "es": set("áéíóúñ¿¡ÁÉÍÓÚÑ"),
    "id": set(),  # ASCII murni — ditangani heuristik
}


# Kata penanda ID/BM sebagai kata utuh (tokenize sederhana, bukan substring).
# Query topik polos ID/BM ('pengaruh media sosial terhadap prestasi
# belajar mahasiswa', 'kesan media sosial terhadap pelajar') TIDAK
# mengandung kata khas lama (yang/dan/adalah/dst) -> dulu "en", translate
# tak pernah jalan (gate RE-VERIFY W4 FAIL, s1-20261206-owl).
# ponytail: "media" SENGAJA dikeluarkan — identik di kata EN; kalau
# dimasukkan, query EN murni ('social media impact ...') ikut "id".
# Tradeoff diterima: false-positive kecil karena jalur translate punya
# fallback query asli bila LLM down/yang diterjemahkan bukan EN.
# BM ("kesan", "daripada", "kolej", "universiti", "tinjauan") dipetakan
# label "id" — FE hanya butuh non-en, jalur translate sama.
_ID_MARKERS = frozenset("""
pengaruh terhadap prestasi belajar mahasiswa pelajar dapat melalui
dengan untuk yang dan adalah tidak juga kajian penelitian siswa
sekolah universitas pendidikan sosial kesan daripada tinjauan
kolej universiti
""".split())


def detect_language(text: str) -> str:
    t = text or ""
    best, best_hits = "en", 0
    for lang, chars in _CHARSET.items():
        if not chars:
            continue
        hits = sum(1 for c in t if c in chars)
        if hits > best_hits:
            best, best_hits = lang, hits
    if best_hits == 0 and t:
        # ASCII murni: 'id' bila >=1 kata penanda ID/BM sebagai kata utuh
        # (boundary spasi/tanda baca via tokenize alnum), selain itu 'en'.
        tokens = [w for w in "".join(
            c if c.isalnum() else " " for c in t.lower()).split()]
        if any(w in _ID_MARKERS for w in tokens):
            return "id"
    return best


async def _ilmu_translate(text: str, target: str) -> str | None:
    from .research import ilmu_chat
    from .prompt_guard import guard_system_user

    # M8b-3 F5 + QA-011 r2: bungkus dalam delimiter ACAK per-request dan
    # netralkan marker delimiter DI DALAM payload (breakout tertutup).
    system = f"Translate the text in the fenced UNTRUSTED_DATA block to {target}. " \
             "Output only the translation, nothing else."
    system, user = guard_system_user(system, text[:4000])
    answer = await ilmu_chat(
        [{"role": "system", "content": system},
         {"role": "user", "content": user}],
        max_tokens=600)
    answer = (answer or "").strip()
    return answer or None


def translate_text(text: str, target: str = "en",
                   timeout_s: float | None = None) -> dict[str, Any]:
    """-> {text, language, mode: 'llm'|'fallback'}.

    LLM bila aktif; kegagalan/timeout -> fallback jujur: teks asli +
    label bahasa (pemanggil menampilkan label, bukan berpura-pura EN).
    """
    from .general_ask import _is_timeout

    lang = detect_language(text)
    if not (text or "").strip() or lang == target:
        return {"text": text or "", "language": lang, "mode": "fallback"}
    provider = os.environ.get("RESEARCH_LLM_PROVIDER", "auto").strip().lower()
    if provider in ("ilmu", "auto") and os.environ.get("ILMU_API_KEY"):
        # 8s dasar + 1s per 400 char, maks 25s
        base = float(os.environ.get("M8B_TRANSLATE_TIMEOUT_S", "8"))
        budget = timeout_s or min(25.0, base + len(text) // 400)
        try:
            out = asyncio.run(asyncio.wait_for(
                _ilmu_translate(text, target), timeout=budget))
            if out:
                return {"text": out, "language": lang, "mode": "llm"}
        except Exception as ex:  # noqa: BLE001 — fallback jujur, never raise
            # s2ui3: WARNING structured — teks user TIDAK di-log (hanya panjang)
            if _is_timeout(ex):
                log.warning("translate_fallback %s", {
                    "event": "translate_fallback", "reason": "llm_timeout",
                    "language": lang, "text_len": len(text or "")})
            else:
                log.warning("translate_fallback %s", {
                    "event": "translate_fallback", "reason": "llm_unavailable",
                    "language": lang, "text_len": len(text or ""),
                    "error": type(ex).__name__})
    return {"text": text, "language": lang, "mode": "fallback"}


def translate_paper_fields(title: str, abstract: str | None,
                           language: str | None = None,
                           target: str = "en") -> dict[str, Any] | None:
    """-> {title, abstract, language, mode} atau None bila paper EN.

    Hanya paper non-target-language yang diterjemahkan (biaya minim).
    """
    lang = (language or detect_language((title or "") + " " + (abstract or "")))
    if lang == target:
        return None
    t = translate_text(title or "", target)
    a = translate_text(abstract or "", target) if (abstract or "").strip() else None
    return {"title": t, "abstract": a, "language": lang, "mode": t["mode"]}
