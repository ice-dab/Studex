# Wave 6 — pptx ingest + rule-based research advisor

## 1. PPTX support (backend)

- `.pptx` ditambahkan ke whitelist ext/kind backend: `app/workspace.py`
  (`ALLOWED_EXTS`, `EXT_TO_KIND` — kind baru `"pptx"`).
- Ekstraksi teks per slide di `app/research_assistant.py::doc_chunks`:
  setiap slide menjadi segment dengan penanda `Slide N` + semua text-frame
  digabung; `page` = nomor slide sehingga sitasi F4 (`/api/research/ask`)
  menunjuk slide yang benar.
- `python-pptx>=1.0` ditambahkan ke `backend/requirements.txt`.
- Upload berkas `.pptx` korup → 400, slide tanpa teks → 400
  ("pptx has no extractable text").

### CATATAN UNTUK FRONTEND (area F4, engineer lain):

Whitelist upload frontend perlu menambah ext `pptx`
(mime `application/vnd.openxmlformats-officedocument.presentationml.presentation`).
Backend sudah menerima; TIDAK ada file frontend yang diedit di wave ini.

## 2. Research advisor (rule-based)

Endpoint: `POST /api/research/advisor` body `{"file_id": "..."}` (auth Bearer).

- Label/jawaban: `mode: "rule-based advisor"` — bukan AI, deterministik.
- Rubrik 6 kriteria (Leedy & Ormrod, *Practical Research*):
  1. Research problem clear & feasible (CH02)
  2. RQ / hypothesis measurable (CH12)
  3. Literature review relevant (CH03)
  4. Methodology fits quant/qual/mixed/experimental (CH06–CH09)
  5. Data analysis matches design (CH10)
  6. Report structure complete (CH11)
- Mekanisme: probe per kriteria di-retrieve via BM25 (reuser dari F4)
  ke dokumen user; hit jika ≥2 term probe muncul di chunk teratas.
  Output per kriteria: `present`, `score` (0/1), `quote` (bukti verbatim),
  `document_citation` (slide/page), `corpus_citations` (CH + slide corpus),
  `guidance`. `total_score` = jumlah kriteria hadir (0–6).
- Korpus 13 md (300 slide) disalin ke `backend/app/advisor_corpus/`
  (self-contained repo).

## 3. Tests

`backend/tests/test_wave6.py` — 11 test: pptx buatan python-pptx di-test
(sitasi slide, penanda `Slide N`, korup/empty 400), advisor good vs bad
dummy (skor 6 vs 0), flip kriteria RQ, label rule-based, 401/404.

RUN_ID=ca987f3b-4a91-4630-a377-4676a3e146f9
