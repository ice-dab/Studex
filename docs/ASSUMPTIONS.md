# ASSUMPTIONS.md — Keputusan desain & gap yang ditunda

## Wave 13 — AI Research Module (backend, M2+M3, hackathon 8 Des)

Basis: docs/AI-RESEARCH-MODULE-SPEC.md (spec IDEAL Next.js+Supabase+pgvector+Inngest)
diadaptasi ke stack nyata Studex: FastAPI+SQLite+SQLAlchemy+BM25. Tidak ada rewrite stack.

### Keputusan (W13)

1. **Scoring v2 modul baru `app/scoring.py`** — `credibility.score_paper` lama tetap
   utuh; endpoint lama kompatibel (field lama tetap ada, hanya TAMBAH `score_v2`).
   Adapter di `main.py` (`/api/credibility`), bukan rewrite.
2. **Bobot default 25/25/15/10/10/15** sesuai spec; alias input diterima
   (`doc_type`/`doc_type_peer_review`, `author`/`author_institution`), dinormalisasi
   largest-remainder ke total 100. Unknown/negatif → 422. Weight slider TIDAK persist —
   hanya memengaruhi response POST /api/credibility saat itu (skor default tetap tersimpan).
3. **Retracted hard rule** diterapkan di scoring v2 (score 0 + badge + hidden:true)
   DAN tetap dipertahankan di rubric lama (−50) agar response lama tidak berubah bentuk.
4. **FWCI dipakai bila ada** (OpenAlex), fallback percentile citation_count vs umur
   (band high/medium/low-mid/low). Venue: 2yr_mean_citedness + h_index + is_doaj,
   predatory sign dari QUESTIONABLE_TITLE_TOKENS lama.
5. **Persistensi**: kolom baru `topic_journals.score_breakdown` (JSON) + `score_tier`
   (VARCHAR) + `doc_type`/`language`/`oa_url` — pola migrasi manual wave7/w11
   (create_all + ALTER idempoten di `db.py::_ensure_columns`). Nullable, backward compatible.
6. **Query understanding** `app/discovery.py::expand_keywords` — ILMU LLM hanya bila
   `ILMU_API_KEY` ada; fallback heuristik non-LLM (tabel BM→EN ~25 kata + sinonim +
   bigram). LLM down → heuristik, tidak pernah hard-fail.
7. **Sumber**: OpenAlex + Semantic Scholar (existing) + Crossref baru + CORE opsional
   (`CORE_API_KEY`, tanpa key task CORE tidak dibuat sama sekali). OpenAlex mailto
   param dengan default polite placeholder `team@studex.app` (env OPENALEX_EMAIL).
   Timeout 15s + 1 retry per sumber (`_fetch_with_retry`); fail-graceful dipertahankan
   (satu sumber mati → sources_used minus sumber itu, tetap 200).
8. **OpenAlex cursor pagination** untuk limit > 100 (guided_fetch run riset kini limit=100).
9. **Dedupe 3 lapis**: DOI → exact normalized title (+year kompatibel) → fuzzy
   difflib ratio >= 0.92 + year sama + first-author key sama. Guard digit: judul
   dengan set digit berbeda ('Paper 1' vs 'Paper 2') tidak dianggap dup —
   difflib over-match pada judul sepanjang yang sama beda 1 digit.
   Dup mempertahankan record terkaya (metadata terbanyak).
10. **Citation-chain depth-1**: top-3 seed by citation_count, references
    (referenced_works) + cited-by (filter cites:Wxxx) via OpenAlex, max 30 extra,
    digabung lalu dedup ulang via prisma_pipeline. Best-effort (gagal → pool tanpa chain).
11. **Unpaywall enrich**: hanya bila env `UNPAYWALL_EMAIL` ada (tanpa env skip diam),
    cap 40 DOI per run (rate-friendly), best-effort.
12. **Retraction flag**: OpenAlex is_retracted + Crossref update-to type=retraction.
    Field `is_retracted` sudah ada di Paper/TopicJournal.
13. **Progress indicator**: dipilih endpoint SYNC dengan field `progress` (list langkah:
    query_expansion / source_done|failed / merged / deduped) karena pipeline live
    terukur ~5-60s dan stack tidak punya job runner; polling ringan dianggap lebih
    mahal (state tambahan + endpoint baru). CATAT: bila pipeline > ~20s konsisten
    di produksi, upgrade ke run_id + GET run-status.
14. **Paper schema**: field optional baru di pydantic Paper (doc_type, language, oa_url,
    fwci, has_abstract, is_doaj, venue_h_index, venue_citedness, expression_of_concern,
    score_v2) — default None/False, backward compatible.

### Gap ditunda (dengan alasan)

- **pgvector / embeddings RAG** — spec ideal pakai Supabase pgvector; Studex SQLite.
  Ditunda: butuh migration Postgres penuh; BM25 existing memenuhi kebutuhan M2/M3.
- **Inngest/job runner background + SSE penuh** — tidak ada job runner di stack;
  endpoint sync + progress array dipilih (keputusan 13). SSE/WebSocket ditunda.
- **SerpAPI Google Scholar** (env flag ENABLE_SCHOLAR_SERPAPI) — tidak diimplementasi
  W13 (butuh key berbayar); OpenAlex+SS+Crossref(+CORE) memenuhi target 100+.
- **SJR quartile CSV import** — venue metrics pakai OpenAlex only; CSV import opsional
  ditunda (tidak ada sumber CSV di repo).
- **Authorship institutions parse** (OpenAlex authorships[].institutions) — komponen
  author pakai heuristik (jumlah author + journal/publisher); upgrade saat venue
  metrics dirasa kurang.
- **Serper/CORE di pipeline bila tanpa key** — CORE skip tanpa key (by design);
  live test 2026-12-02: CORE tanpa key, Semantic Scholar 429 (rate-limit publik),
  Crossref HTTP error — run tetap 200 dengan 128 paper dari OpenAlex saja
  (fail-graceful terbukti).
- **Rate limiting / API response caching untuk /api/search** (audit R8) — tetap
  terbuka dari audit; cache TTL sources.py hanya untuk fetch upstream.
- **Frontend kartu per-paper (F4)** — divisi lain (src/ tidak disentuh W13 backend).
