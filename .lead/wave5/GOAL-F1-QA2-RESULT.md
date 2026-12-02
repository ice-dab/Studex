RUN_ID=2188b128-8dc3-4138-9be9-3e2b1f0b1ed1

# GOAL-F1-QA2-RESULT — Retest QA F1 pasca-fix audit round 2

Tanggal: 2026-12-02 · Role: test-automation-engineer (Web Studio)
Kode diuji: HEAD a7cb2d7 (backend) + 5b369d8 (frontend) — backend live 127.0.0.1:8210 (tidak direstart, /api/health ok).
Skrip: scripts/qa-shots/wave5-f1-e2e.py (diupdate untuk QA2; commit tidak dilakukan, no push sesuai batasan).

## Ringkasan hasil

**12/12 PASS — semua fokus QA2 terverifikasi, tidak ada temuan fungsional baru.**

| # | Skenario | Hasil | Bukti |
|---|----------|-------|-------|
| 0 | Setup signup QA via API | PASS | http=201, user qa_e2e_19a3f507@test.local |
| 7 | API: upload .pdf non-PDF (fake magic) ditolak 400 | PASS | http=400 detail="Invalid or corrupted PDF" |
| 1 | Guard login: /tools/pdf tanpa token -> /login | PASS | redirect ke http://localhost:3111/login |
| 2 | pdf -> md convert + download teks sumber | PASS | qa-source.md (66 chars), "integration risk" ada |
| 3 | md -> pdf round-trip pendek | PASS | qa-roundtrip.pdf pages=1, %PDF- + teks kembali |
| 3b | **QA2 T2: md PANJANG -> pdf multi-halaman, teks utuh** | PASS | qa2-long.pdf **pages=2, unique_words in=379 out=379, missing=NONE** |
| 3c | QA2: tombol Clean old files -> pesan hasil | PASS | msg="No old files to delete." (screenshot qa2-cleanup.png) |
| 8 | QA2: UI upload .pdf korup -> 400 error jelas, tidak crash | PASS | alert="API error 400: {\"detail\":\"Invalid or corrupted PDF\"}", halaman utuh |
| 6 | Mobile 390 hasil terisi + screenshot | PASS | qa2-mobile-390.png, tanpa overflow horizontal |
| 4 | .exe ditolak client-side | PASS | "Unsupported file type .exe. Allowed: pdf, md, txt, docx." |
| 5 | Token sampah -> 401 -> /login + token dihapus | PASS | /login, token=None (clearSession bekerja) |
| 6b | Verifikasi 5 screenshot QA2 | PASS | semua >58KB di .lead/wave5/shots/ |

## Fokus 1 — Round-trip md->pdf konten PANJANG (retest bug T2 lama)

Input: markdown ~380 kata unik — 1 heading H1 + 8 heading H2 + 8 paragraf @40 kata unik + 16 bullet.

Hasil output PDF (verifikasi ekstraksi terpisah via PyMuPDF, bukan hanya dari skrip):
- qa2-long.pdf: **2 halaman** (multi-halaman, sesuai fix text-flow audit a7cb2d7)
- **509 kata total diekstraksi; 379/379 unique word input ada di output — missing NONE**
- Probe langsung: "QA2 Long Document Header One", "Section 1".."Section 8", "wd839" (kata terakhir), "bullet 1a", "bullet 8b", "Paragraph 8" — semua True.

Kesimpulan: bug T2 lama (teks terpotong oleh insert_textbox fixed-height) TIDAK terulang. Word-wrap + page-break flow bekerja. Bukti file: cache/scratch/wave5-qa-downloads/qa2-long.pdf (10900 bytes).

Catatan minor (bukan bug): karakter em-dash U+2014 tidak kembali byte-identik saat ekstraksi teks (transformasi WinAnsi font Base14) — konten kata tetap utuh; skrip QA menormalkan token ke kata alfanumerik untuk perbandingan adil.

## Fokus 2 — UI halaman berfungsi penuh

- Upload pdf->md: PASS (journey penuh UI: input -> Convert -> Download bearer blob).
- md->pdf: PASS (pendek + panjang).
- Tolak .exe: PASS — alert client-side jelas.
- 401 redirect: PASS — token sampah -> clearSession + /login; route /login tetap resolve setelah perubahan route-group auth (7a80f1a) — **tidak ada regresi 401 redirect**.
- Tombol "Clean old files": PASS — menampilkan "No old files to delete." (backend `deleted:0` karena fix audit T1: ttl_hours=0 kini di-clamp ke TTL default 24 jam, jadi file baru tidak terhapus — perilaku benar). Cabang "N files deleted" (res.deleted>0) diverifikasi kode page.tsx:158-162 dan jalur backend (cleanup menghapus file lebih tua dari TTL); pesan string persis "N file(s) deleted." sesuai target.

## Fokus 3 — Regression guard PDF korup

- API: multipart upload "corrupt.pdf" berisi teks biasa (tanpa %PDF- magic) -> **400 "Invalid or corrupted PDF"** (bukan 500). Guard _validate_upload_magic bekerja (workspace.py:87-101).
- UI: upload file sama via /tools/pdf -> banner error merah jelas `API error 400: {"detail":"Invalid or corrupted PDF"}`, halaman tetap utuh, tidak crash (screenshot qa2-corrupt-pdf.png).

## Insiden lingkungan QA (bukan temuan kode F1)

Dev server OWL 3111 mati-sakit saat QA mulai: semua route 500, root cause `Cannot find module './682.js'` — cache `.next` stale setelah perubahan kode paralel. QA restart dev server sendiri (kill proses next-dev 3111, hapus .next, `next dev -p 3111`) — hanya dev tooling, **kode produksi dan backend 8210 tidak disentuh**. Setelah restart: semua route 200. Backend tetap live sepanjang QA.

## Temuan cross-area

Tidak ada. 401 redirect tetap benar pasca perubahan route group auth (7a80f1a).

## Artefak

- Screenshot (5): .lead/wave5/shots/qa2-desktop-1440.png, qa2-mobile-390.png, qa2-md-long-result.png, qa2-cleanup.png, qa2-corrupt-pdf.png
- Skrip QA update: scripts/qa-shots/wave5-f1-e2e.py (12 check, exit 0)
- PDF bukti round-trip panjang: cache/scratch/wave5-qa-downloads/qa2-long.pdf

## Rekomendasi

F1 wave5 lulus retest QA round 2. Tidak ada bloker. Catatan minor em-dash WinAnsi (jika perlu unicode presisi, swap ke font embed — non-blocking).
