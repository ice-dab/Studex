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

## Wave 14 — AI Research Module F5/F6/F7 (backend)

### Keputusan (W14)

1. **Library = WorkspaceFile(source='search_saved')** — paper dari hasil
   pencarian yang di-save (wave10 `/api/projects/{pid}/documents/from-paper`)
   adalah "Library" Studex nyata. Tidak dibuat tabel library baru; workspace-
   level library = semua search_saved milik user (paper di-share lintas
   workspace lewat user_id). Endpoint F5/F6/F7 query set ini.
2. **F5 per-paper AI** (`app/paper_ai.py`, POST `/api/library/papers/{file_id}/ai`):
   ringkasan terstruktur (objective/method/findings/limitations), skor
   relevansi + alasan vs `project_context`, key data extraction (persen,
   n sampel, statistik, tahun) — semuanya dari abstract/teks tersimpan.
   Sumber hanya abstract + OA link; TIDAK ada fetch full-text paywall.
   Cache: tabel `paper_ai_cache` (key paper_file_id, idempoten, refresh=1
   untuk recompute). Mode 'ilmu' hanya bila env ILMU_API_KEY ada + respons
   JSON valid; selain itu mode='extractive' (rule-based, kalimat verbatim
   dari abstract + marker "Not stated in the available abstract." — tidak
   pernah mengarang).
3. **Abstract kini dipersist**: Paper.abstract (SS) + OpenAlex
   abstract_inverted_index direkonstruksi (`_oa_abstract`) + Crossref
   abstract JATS di-strip (`_clean_jats`); kolom `topic_journals.abstract`
   via ALTER idempoten. Dedup `_richness` menghitung abstract (record
   terkaya menang).
4. **F6 grounding** (`POST /api/research/advisor/grounded` di advisor.py):
   BM25 over blob library (title+authors+year+venue+teks). Jawaban ekstraktif
   mengutip paper nyata dengan [n] = index library; klaim tanpa dukungan ->
   jawaban "No support ... run a new search" + offer_search=true. Bahasa UI
   en|ms (422 untuk lainnya). DOI diverifikasi via Crossref sebelum
   ditampilkan (doi_status verified|unverified); Crossref down -> tetap
   dikutip, flag unverified (fail-graceful). Label disclaimer
   "AI-assisted draft - review before use" selalu ada (ms: "Draf dibantu
   AI - semak sebelum digunakan"). Jalur LLM (ILMU) hanya dengan env key;
   marker [n] divalidasi ke range library nyata — marker liar dibuang.
5. **F7 export** (`app/synthesis.py`, POST `/api/library/export`): APA 7 /
   IEEE / Harvard (list string) + BibTeX + RIS — fungsi murni
   (`format_*`, `to_bibtex`, `to_ris`) + endpoint; 422 untuk style lain.
6. **F7 comparison table** (`POST /api/library/compare`): kolom
   n/title/year/venue/method/findings/citation — method+findings pakai
   extractive_summary dari paper_ai (deterministik), row citation pakai
   style terpilih. Tidak reuse matrix.py karena matrix terikat
   ResearchTopic+PRISMA stage sedangkan compare bekerja atas file_ids
   library; bentuk row dijaga mirip (paper_id/title/authors-like fields).
7. **F7 thematic review + gap** (`POST /api/library/review`): draf tematik
   (extractive deterministik: daftar paper bernomor + paragraf limitasi
   berulang + references) + research_gap (limitasi stated per paper +
   rentang tahun). LLM path bila ILMU_API_KEY ada; fallback extractive.
   Disclaimer AI-assisted selalu disertakan.
8. **F7 existence check** (`POST /api/library/references/check`): DOI ->
   Crossref works/{doi}; status verified|missing|error; cache tabel
   `doi_ref_checks` (verified/missing tidak diulang; error di-retry).
   Fail-graceful: network error -> status error, tetap 200.
9. **Tidak ada dependensi baru, tidak scrape paywall, tidak ada referensi
   dikarang** — semua sitasi/sumber dari data tersimpan.

### Gap ditunda (W14)

- **Workspace-level vs project-level library terpisah** — Library adalah
  user-level (semua search_saved); spec ideal punya workspace_papers
  terpisah. Upgrade: tabel link workspace_files<->workspaces bila UI
  butuh library per-workspace.
  **W15 (backend selesai):** tabel `workspace_papers` + POST/GET/DELETE
  `/api/workspaces/{id}/papers` + `?workspace_id=` di GET `/api/files`
  (alias `/api/library`). Tanpa filter = perilaku lama. FE belum dipakai.
- **RAG embeddings (pgvector)** — masih BM25 (keputusan W13 tetap).
- **Streaming responses advisor** — sync endpoint; SSE ditunda (W13 gap 13).
- **Advisor threads persist** — /advisor/grounded stateless; AskSession
  (wave7) sudah ada untuk ask umum bila frontend butuh history.
- **Full-text OA fetch** — hanya abstract + link; OA PDF fetch ditunda
  (butuh pipeline dokumen + lisensi per-paper).
