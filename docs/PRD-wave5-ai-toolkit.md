# PRD mini — Studex AI Research Toolkit (Wave 5)

RUN_ID=2188b128-8dc3-4138-9be9-3e2b1f0b1ed1

| Field | Value |
|---|---|
| Product | Studex — AI Research Toolkit (4 tools) |
| Placement | App ter-autentikasi. Route app existing: /dashboard, /transcriber, /library; tool baru di /app/tools/pdf (kontrak). PM rekomendasi: konsisten penamaan, /tools/<nama-tool> tanpa duplikasi prefix. |
| Sumber kontrak | /Users/khalisalfaruq/workspace/org/tasks/TASK-2026-12-02-STUDEX-LAB.md |
| PRD induk | docs/PRD-v2.md (istilah konsisten: user, workspace file, ILMU) |
| Backend | FastAPI di backend/, deploy Render (tidak deploy tanpa approval) |

## 1. Tujuan & User

Mahasiswa riset (undergraduate/graduate, konsisten PRD-v2 §1.3) perlu toolkit untuk mengolah
materi riset (PDF, audio/video, gambar, tanya-jawab) dalam satu aplikasi login, tanpa alat
terpisah. Semua fitur di balik auth; data user terisolasi per akun.

Target outcome: user menyelesaikan "upload -> hasil -> unduh / tanya" per fitur tanpa
beralat keluar; file ephemeral otomatis terhapus (disk Render terbatas).

## 2. Fitur

### F1 — PDF <-> Everything

- **User story**: Sebagai mahasiswa, saya upload PDF dan memilih target format
  (md/docx/txt/html) lalu unduh hasilnya; dan sebaliknya upload md -> PDF (round-trip).
- **Acceptance criteria** (dari kontrak): upload pdf -> pilih target format -> unduh hasil;
  round-trip md->pdf juga. Test lulus. Security: size limit, mime whitelist, auth, no path
  traversal, file per-user, cleanup job.
- **Scope in**: konversi pdf->md/docx/txt/html; md->pdf; extract pdf->images (sudah ada).
- **Scope out**: pdf->xlsx/ppt, batch multi-file sekaligus, PDF hasil scan (butuh OCR -> F3),
  preservasi layout tabel/footnote sempurna.
- **Label sample/illustrative**: tidak ada bagian mock — konversi real (pypdf/PyMuPDF/python-docx).

### F2 — Audio/Video Transcription

- **User story**: Sebagai mahasiswa, saya upload rekaman wawancara/kuliah (mp3/wav/m4a/mp4)
  dan mendapatkan transcript teks ber-segmen (id/en), plus ringkasan opsional dan export.
- **Acceptance criteria** (dari kontrak): upload audio/video -> transcript teks (durasi
  terukur, bahasa id/en). Test lulus. Security: sama seperti F1.
- **Scope in**: transcribe, diarize 2-speaker heuristic (best-effort, terdokumentasi),
  summarize via ILMU, export docx/txt.
- **Scope out**: playback sync, >2 speaker akurat, diarisasi berbayar (pyannote), STT API.
- **Label sample/illustrative**: diarisasi heuristic = best-effort, bukan presisi (per
  docstring media.py). Transcript Whisper real.

### F3 — Image -> Text (OCR)

- **User story**: Sebagai mahasiswa, saya upload foto halaman buku/catatan (png/jpg)
  dan mendapatkan teks ter-extract yang bisa disalin/diunduh (txt).
- **Acceptance criteria** (dari kontrak): upload image (png/jpg) -> teks ter-extract.
  Test lulus. Security: sama seperti F1.
- **Scope in**: OCR png/jpg -> txt, id/en, simpan hasil sebagai workspace file.
- **Scope out**: multi-bahasa non-latin, layout preservation, tabel, PDF scanned
  (gabungan OCR + F1 = kandidat wave lanjut).
- **Label sample/illustrative**: tidak ada — OCR real (implementasi tergantung Open Question #3).

### F4 — AI Research Assistant

- **User story**: Sebagai mahasiswa, saya tanya pertanyaan tentang PDF yang sudah saya
  upload dan mendapat jawaban grounded + sitasi ke halaman/segmen.
- **Acceptance criteria** (dari kontrak): tanya dokumen yang diupload -> jawaban grounded
  + sitasi ke halaman/segmen. Test lulus. Security: sama seperti F1.
- **Scope in**: chat per file PDF, retrieval halaman (keyword-overlap top-k), jawaban ILMU
  dengan sitasi halaman + post-validasi snippet, translate EN<->ID.
- **Scope out**: chat multi-file sekaligus, sitasi segmen/sentence-level presisi,
  cross-document agent, RAG embedding/semantic.
- **Label sample/illustrative**: sitasi snippet = verifikasi substring best-effort
  (chatpdf.py post-validation); bukan guarantee akurasi retrieval.

## 3. Arsitektur ringkas

Semua endpoint di bawah auth bearer (POST /api/auth/login, session 7 hari);
storage per-user di STUDX_WORKSPACE_DIR, row DB WorkspaceFile (kind, created_at),
isolasi via ws.owned_file; cleanup ephemeral TTL default 24 jam (sedang ditambah
backend-engineer). Render disk terbatas -> file ephemeral.

| Fitur | Endpoint | Lib (gratis) | Batas |
|---|---|---|---|
| F1 | POST /api/files/upload, POST /api/pdf/convert (target: pdf/images/txt/docx/md/html), md->pdf, GET /api/files/download/{file_id} | PyMuPDF (fitz), python-docx, markdown lib | 25 MB (MAX_PAPER_BYTES), mime whitelist pdf/md/image |
| F2 | POST /api/media/transcribe, POST /api/media/{transcript_id}/summarize, POST /api/media/{transcript_id}/export | mlx_whisper (fallback openai-whisper), ILMU (env ILMU_BASE_URL/KEY/MODEL, OpenAI-compatible) | ekstensi mp3/wav/m4a/mp4, durasi max ~disepakati lead (default 60 menit) |
| F3 | POST /api/ocr (baru), hasil disimpan workspace + GET /api/files/download/{file_id} | kandidat: tesseract/pytesseract (risiko binary di Render — open question) atau alternatif yang dipilih sir | png/jpg, ~10 MB |
| F4 | POST /api/chat/pdf/{file_id}, POST /api/chat/pdf/{file_id}/translate | PyMuPDF extract + keyword-overlap retrieval, ILMU ilmu_chat, cache .pages.json sidecar | PDF owned per-user, max ~50 halaman efektif untuk retrieval top-k |

Kontrak security berlaku semua fitur: file size limit, mime whitelist, auth required,
no path traversal, file per-user, cleanup job.

## 4. Status eksisting vs gap (inspeksi lead + baca kode)

| Fitur | Sudah ada | Gap yang dibangun wave ini |
|---|---|---|
| F1 | pdf->docx/txt/images + image->pdf (pdfstudio.py /api/pdf/convert); merge/split/compress | pdf->md/html + md->pdf round-trip (dibangun backend-engineer, wave 1) |
| F2 | POST /api/media/transcribe (whisper local mlx fallback openai-whisper), diarize heuristic, summarize ILMU, export docx/txt; halaman /transcriber ada | verifikasi end-to-end di server + batas durasi (wave 2) |
| F3 | TIDAK ADA | endpoint /api/ocr + pilihan engine OCR (wave 2) |
| F4 | POST /api/chat/pdf/{file_id} grounded + sitasi halaman + post-validasi snippet; translate | verifikasi sitasi; kandidat upgrade segmen-level = optional |
| Storage | workspace per-user, row DB, isolasi | cleanup TTL 24 jam (sedang ditambah backend-engineer) |

## 5. Open Questions — keputusan sir

1. **LLM provider F4**: lanjut ILMU (env existing, internal/gratis) atau API berbayar?
   Estimasi berbayar: OpenAI gpt-4o-mini ~$0.15/1M input + $0.60/1M output token;
   untuk MVP ratusan pertanyaan/bulan = <$5/bulan. Tripwire: jangan aktifkan sebelum "lanjut".
2. **STT F2**: whisper local mlx = gratis tapi hanya jalan di Mac dev (single-user,
   tidak jalan di Render Linux tanpa model besar). Server-side API berbayar
   (mis. OpenAI Whisper API ~$0.006/menit audio; 1 jam rekaman = $0.36).
   Rekomendasi PM: MVP verifikasi local dulu, API = keputusan terpisah.
3. **F3 OCR engine**: tesseract/pytesseract perlu binary di image Render (risiko deploy);
   alternatif berbayar (mis. cloud OCR) dilarah kontrak NO spending. Perlu arahan sir:
   tesseract di image (dev-ops effort) vs defer OCR.
4. **Storage ephemeral**: TTL 24 jam default (cleanup sedang dibangun) — perlu konfirmasi
   sir: 24 jam cukup, atau lebih panjang/pendek untuk user riset?
5. **Duran max F2**: batas durasi audio (usulan 60 menit) perlu sign-off karena memakan
   waktu CPU server.

## 6. Roadmap wave

- **Wave 1 — F1**: pdf->md/html + md->pdf round-trip (backend-engineer, berjalan), UI /app/tools/pdf. TDD.
- **Wave 2 — F3 OCR + F2 verifikasi**: endpoint /api/ocr (setelah keputusan sir),
  verifikasi transcriber end-to-end + batas durasi.
- **Wave 3 — F4**: verifikasi chatpdf sitasi, UI assistant; kandidat upgrade segmen-level.

Setiap wave: test lulus + evidence (curl + screenshot) sebelum lanjut.

## 7. Non-goal

Landing page (terlarang), deploy produksi, API berbayar baru, mock data tanpa label
"sample/illustrative", pencampuran data antar akun.
