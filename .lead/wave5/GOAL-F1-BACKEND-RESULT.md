RUN_ID=2188b128-8dc3-4138-9be9-3e2b1f0b1ed1

# GOAL-F1-BACKEND-RESULT — Studex PDF Converter (wave 1)

Status: SELESAI (TDD penuh: merah -> hijau). Backend/ bersih setelah commit.

## Ringkasan implementasi
1. Target "md" dan "html" pada POST /api/pdf/convert:
   - md: teks per halaman via fitz, dipisah `\n\n---\n\n` (page-break markdown), heading `## Page N` — konsisten pola docx.
   - html: dokumen valid satu `<section>` per halaman, teks di-escape `html.escape` (user text tidak dievaluasi), `<meta charset="utf-8">`, tanpa dependensi baru.
2. Round-trip md -> pdf: target "pdf" kini menerima source kind txt/docx (markdown) selain image. Renderer mini `_markdown_to_pdf` di pdfstudio.py: heading #/##/### (font hebo), bullet list, paragraph, page-break pada `---`. ponytail-comment ceiling terpasang.
3. Cleanup ephemeral:
   - POST /api/files/cleanup (auth current_user, query `ttl_hours` opsional; default dari STUDX_FILE_TTL_HOURS=24) — hapus DB row + file disk, scoped user_id (file user lain tidak tersentuh).
   - Scheduler: thread daemon tiap 1 jam via startup event, best-effort (exception ditelan), off via STUDX_CLEANUP_DISABLED=1. Stop event pada shutdown.

## File
- Baru: backend/tests/test_wave5_f1.py (9 test)
- Ubah: backend/app/pdfstudio.py (md/html branch, _read_text, _markdown_to_pdf, cleanup_expired_files, files_cleanup)
- Ubah: backend/app/models.py (ConvertRequest._target + md/html; CleanupResponse)
- Ubah: backend/app/main.py (threading import, _cleanup_loop, shutdown handler)

## Bukti TDD
- Merah (commit 750a30e, test-only): 7 failed, 1 passed — target md/html 422 (validator), md->pdf 400 (kind check), cleanup 404 (endpoint belum ada).
- Hijau (commit c36fae0, implementasi): `pytest backend/tests -q` = 71 passed, 1 skipped (wave lama tetap hijau).

## Bukti eksekusi pytest (hijau)
$ cd backend && source .venv/bin/activate && python -m pytest tests -q
71 passed, 1 skipped, 255 warnings in 17.85s

## Git
$ git log --oneline -3
c36fae0 feat(wave5-f1): pdf convert md/html + md->pdf roundtrip + ephemeral cleanup (TDD)
b93da26 docs(wave5): PRD mini AI toolkit 4 fitur
750a30e test(wave5-f1): red — md/html targets, md->pdf roundtrip, ephemeral cleanup

$ git status --short backend/
(kosong — bersih)

## Diff stat
$ git show c36fae0 --stat
 backend/app/main.py            |  24 ++++++
 backend/app/models.py          |   9 ++-
 backend/app/pdfstudio.py       | 179 +++++++++++++++++...---
 backend/tests/test_wave5_f1.py |  15 +++-
 4 files changed, 207 insertions(+), 20 deletions(-)

## Catatan
- Output md/html disimpan sebagai kind=txt (ext .txt; nama converted.md/converted.html) — ext "md"/"html" tidak di allowlist workspace; display name tetap benar.
- pytest di-install ke .venv lokal (test runner butuh; bukan dependensi runtime; requirements.txt tidak diubah).
- Cakupan test wave5: pdf->md, pdf->html (escape terverifikasi literal), md->pdf round-trip (txt + docx source; teks asli kembali), cleanup (tua terhapus, muda & milik user lain utuh, DB + disk, custom ttl, unauth 401), target pdf pada input pdf tetap 400.
- Scheduler thread di-disable di test via STUDX_CLEANUP_DISABLED=1 (fixture).
- Catatan env dev: .venv python 3.14, fitz "he:bold" fontname tidak tersedia -> pakai "hebo".
