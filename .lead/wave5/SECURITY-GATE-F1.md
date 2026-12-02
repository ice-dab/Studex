RUN_ID=2188b128-8dc3-4138-9be9-3e2b1f0b1ed1
RUN_ID=26ac73ba-5984-46c8-9160-e61eb9f00275

# SECURITY GATE — Studex F1 (wave 5) — Laporan Audit Keamanan

- Auditor: appsec-engineer (IC Security division)
- Tanggal: 2026-12-02 (+08)
- Target: repo HEAD 9d03500, backend live http://127.0.0.1:8210 (PID 25719, tidak direstart selama audit)
- Scope: kode baru wave5-F1 saja — backend/app/pdfstudio.py (convert md/html, _markdown_to_pdf, _read_text, roundtrip, cleanup), backend/app/main.py (cleanup scheduler lifespan), backend/app/workspace.py (ALLOWED_EXTS + md), src/app/tools/pdf/page.tsx + helpers.ts, src/lib/api.ts.
- Metode: uji aktif (skrip /tmp/appsec-f1-2188b128-tests.py, /tmp/appsec-f1-2188b128-part2.py; log bukti /tmp/appsec-f1-2188b128-testlog.jsonl) + review statis. Akun uji dibuat sendiri via /api/auth/signup+login. Kode produksi tidak diubah. NO push/deploy.

## Ringkasan temuan

| # | Skenario | Hasil | Detail |
|---|----------|-------|--------|
| 1 | Path traversal (download & convert) | PASS | Semua payload traversal ("../", "..%2f", "/etc/passwd", "..\\..\\x", "....//") → 404 "File not found", tidak ada file bocor. file_id hanya dipakai sebagai primary-key lookup di ws.owned_file (workspace.py:118-122), bukan path. storage_path selalu server-generated (uuid hex). |
| 2 | Isolasi user (file B vs A, cleanup scoped) | PASS | Download file A dengan token B → 404; convert file A dengan token B → 404 (bukan 403 — konsisten desain anti-enumeration). cleanup ttl_hours=0 milik user B → deleted:1 (file B saja), file A masih bisa didownload (200, konten utuh). cleanup_expired_files memfilter user_id (pdfstudio.py:463). |
| 3a | Upload nama "../evil.md", "..%2fevil.md", null byte | PASS | Upload diterima 201 (nama hanya metadata DB), nama tersimpan di-sanitize (workspace.py:36-42 sanitize_name: basename + strip chars), file di-disk tetap <user_id>/<uuid>.md. Tidak ada file tertulis di luar workspace. |
| 3b | Upload > 25MB | PASS | 413 "File exceeds 25MB limit", file di-disk dihapus (save_file_handle unlink, workspace.py:101-104). |
| 3c | Ext .pdf isi bukan PDF | TEMUAN (Medium) | Upload fake.pdf diterima 201 (tidak ada magic-byte check di upload). POST /api/pdf/convert target=txt → 500 "Internal Server Error" (fitz.open gagal di pdfstudio.py:314, tidak di-handle). Sebelumnya juga teramati connection reset (uvicorn worker mati sesaat) — tidak dapat direproduksi deterministik; 500 terjadi sebelum reset. Info: 500 ini juga terjadi di route wave4 lama (_open_owned_pdf punya guard 400, tapi jalur convert→fitz.open(storage_path) di line 314 tidak). Tidak ada kebocoran data; dampak = unhandled exception + stack trace di log server. Fix disarankan: bungkus fitz.open di pdf_convert dengan try/except → 400 "Corrupt or invalid PDF". |
| 4 | XSS (script tag di source → convert html) | PASS | PDF berisi "<script>alert(1)</script>" → convert html: output ter-escape "&lt;script&gt;alert(1)&lt;/script&gt;" (html.escape di pdfstudio.py:338, terverifikasi di byte output yang didownload). md berisi script → convert pdf: menghasilkan PDF valid 1334 bytes, teks dirender sebagai teks, tidak ada eksekusi. CATATAN (Low/informational): target=html hanya berlaku untuk source PDF (md→html 400 "Source must be a PDF") — jadi path md→html yang di-task tidak ada; jalur yang ada sudah aman. |
| 5 | PDF 500 halaman → txt/md | PASS | Generate PDF 500 hal (~287KB, teks padat). convert txt: 1.85s, output 1.32MB; convert md: 2.54s, output 1.33MB. Selesai tanpa timeout/OOM. Tidak ada ZIP-bomb surface (tidak ada fitur unzip di scope). |
| 6 | Auth tanpa token | PASS | convert/cleanup/download/upload tanpa token → 401 "Missing bearer token"; token invalid → 401 "Invalid or expired token". |
| 7 | Rate/abuse: cleanup 50x | PASS (dengan catatan) | 50 panggilan berurutan: semua 200, 0.08s total, tidak ada efek samping (list file tetap, backend sehat). CATATAN (Low): tidak ada rate limit di endpoint mana pun; cleanup dengan ttl_hours=0 berguna untuk self-DoS cleanup file sendiri (hanya file milik sendiri — dampak terbatas pada data user sendiri). Rate limit global/reverse-proxy di luar scope kode ini. |
| 8 | Review statis scope | PASS | html.escape dipakai di jalur html (pdfstudio.py:338,345); ws.owned_file dipakai di download (pdfstudio.py:127), convert (pdfstudio.py:286), _open_owned_pdf (pdfstudio.py:76); storage_path tidak pernah berasal dari input client (selalu user_dir/<uuid>.<ext>); scheduler thread exception-safe (main.py:100-104, try/except di dalam loop, daemon thread, stop event saat shutdown). Frontend: tidak ada dangerouslySetInnerHTML/innerHTML di seluruh src/ (grep 0 hasil); download via blob; api.ts perubahan additive (convertPdf, cleanupFiles). |

## Detail temuan yang perlu ditindaklanjuti

### T-1 (Medium): Unhandled exception 500 saat convert PDF korup
- Lokasi: backend/app/pdfstudio.py:314 (pdf_convert, `doc = fitz.open(src.storage_path)`) — tanpa try/except. (Bandingkan: _open_owned_pdf line 83-86 sudah punya guard 400 untuk merge/split/compress.)
- Repro: upload file .pdf berisi teks biasa → POST /api/pdf/convert {"file_id":..., "target":"txt"} → 500.
- Dampak: DoS ringan per-request, stack trace di log, pelanggaran kontrak "4xx bukan 500". Tidak bocor data, tidak cross-user.
- Fix: try/except di sekitar fitz.open di pdf_convert → HTTPException 400 "Corrupt or invalid PDF". (Satu baris; konsisten dengan guard _open_owned_pdf yang sudah ada.)
- Catatan: skenario task 1 traversal TIDAK memicu 500 (semua 404) — temuan 500 ini muncul dari skenario 3c (mime mismatch), terpisah dari traversal.

### T-2 (Low): Upload tidak memverifikasi isi file (magic bytes / content-type)
- Upload .pdf berisi teks diterima (kind=pdf). Input validation di trust boundary hanya cek ekstensi. Untuk payload yang dipakai server (dibuka ulang oleh fitz) ini menyebabkan T-1. Disarankan validasi %PDF- header saat upload untuk ext=pdf, atau minimal saat convert (fix T-1 sudah cukup meredam).

### T-3 (Low/observasi): Tidak ada rate limit pada cleanup/convert/upload
- 50x cleanup berjalan tanpa hambatan (200 semua, 0.08s). Skrg single-user lokal, dampak kecil. Untuk paparan publik, rate limit per-user di API gateway/reverse proxy direkomendasikan (di luar scope kode ini).

## Bukti
- Log uji: /tmp/appsec-f1-2188b128-testlog.jsonl (event-per-event, status code + body respons).
- Skrip: /tmp/appsec-f1-2188b128-tests.py, /tmp/appsec-f1-2188b128-part2.py.
- Backend PID 25719 tetap hidup sepanjang audit (health 200 sebelum dan sesudah).

## Kesimpulan
Temuan tidak mencakup kebocoran data, bypass auth, traversal, atau cross-user access. Satu temuan Medium (500 pada input korup) adalah robustness/error-handling, bukan eksploitasi data. 

SECURITY_GATE: FAIL
Daftar temuan:
- T-1 (Medium): pdf_convert 500 unhandled exception pada file PDF korup (pdfstudio.py:314) — wajib fix sebelum gate lulus; fix satu baris (guard 400 ala _open_owned_pdf).
- T-2 (Low): upload tanpa verifikasi isi file (magic bytes) — hardening, fix bersama T-1.
- T-3 (Low/observasi): tidak ada rate limit endpoint — hardening layer infra, di luar scope kode ini.
Alasan FAIL: kontrak task menyatakan response harus 4xx bukan 500 pada input berbahaya; skenario 3c (file bukan PDF berekstensi .pdf) menghasilkan 500. Setelah T-1 diperbaiki dan diuji ulang, gate dapat lulus.

---

# RETEST — gate F1 setelah fix bad7d65 (2026-12-02)

- Retester: appsec-engineer (IC Security division)
- Target: repo HEAD bad7d65 (fix(wave5-f1): guard corrupted PDF -> 400 + pdf magic-byte upload check), backend live http://127.0.0.1:8210 dijalankan lead dengan kode terbaru. /api/health 200 sebelum dan sesudah retest (backend tidak direstart oleh auditor).
- Fix diverifikasi di kode: pdfstudio.py _open_pdf_safe (try/except → HTTPException 400) dipakai di pdf_convert line 322 dan _open_owned_pdf; workspace.py _validate_upload_magic menolak upload ext=pdf tanpa header b"%PDF-" (400 "Invalid or corrupted PDF"). Test baru tests/test_wave5_f1.py 11 passed.
- Metode retest: uji aktif ulang semua skenario gate. Skrip: /tmp/appsec-f1-retest-2188b128.py (31 check), /tmp/appsec-f1-iso2-2188b128.py, /tmp/appsec-f1-iso3-2188b128.py, /tmp/appsec-f1-cleanup-2188b128.py. Log: /tmp/appsec-f1-retest-2188b128-testlog.jsonl.

## Hasil retest per skenario

| # | Skenario | Hasil | Detail |
|---|----------|-------|--------|
| 1 | Path traversal (download & convert) | PASS | 6 payload traversal ("../<id>", "..%2f<id>", "/etc/passwd", "..\\..\\x", "....//<id>", "..%2e%2e") → 404 semua; convert traversal → 404. file_id tetap primary-key lookup via ws.owned_file. |
| 2 | Isolasi 2 user + cleanup scoped | PASS | download/convert file A dgn token B → 404 (dua arah). cleanup?ttl_hours=0 milik B → deleted:1, file B → 404, file A tetap 200 (konten diverifikasi via ekstraksi teks fitz "fileA-v3"), convert file A masih 200 setelah cleanup B. Cleanup A sendiri → file A 404. (Catatan metode: ttl_hours adalah query param, bukan JSON body — skrip pertama kirim body sehingga TTL default 24 dipakai; koreksi ke query param menghasilkan delete nyata. Perilaku API benar.) |
| 3a | Upload nama jahat ("../evil.md", "..%2fevil.md", null byte) | PASS | Diterima 201/400 tanpa file di luar workspace; storage_path server-generated <user_id>/<uuid>.<ext>. |
| 3b | Upload > 25MB | PASS | 413 "File exceeds 25MB limit". |
| 3c | MIME mismatch .pdf non-PDF | PASS (fix T-2) | Upload "fake.pdf" isi teks biasa → 400 "Invalid or corrupted PDF" saat upload (magic-byte check aktif). |
| FIX T-1 | PDF korup convert → 400 bukan 500 | PASS | Upload "corrupt.pdf" (header %PDF-1.4 + garbage, lolos magic check 5 byte pertama) diterima 201; convert target=txt → 400; convert target=html → 400. Tidak ada 500. (File korup warisan DB lama tidak ada — jalur upload baru sudah diblokir; jalur konversi kini diguard _open_pdf_safe sehingga PDF korup apa pun 400.) |
| 4 | XSS escape | PASS | PDF berisi <script>alert(1)</script> → convert html 200, output terverifikasi berisi "&lt;script&gt;alert(1)&lt;/script&gt;" (escaped), tidak ada <script> mentah. md berisi script → convert pdf 200, teks dirender sebagai teks. |
| 5 | PDF 500 halaman | PASS | convert txt → 200 (±2s, output ~1.3MB), tanpa timeout/OOM. |
| 6 | Auth 401 | PASS | convert/cleanup/download/upload tanpa token → 401 "Missing bearer token"; token invalid → 401. |
| 7 | Cleanup 50x | PASS | 50 panggilan berurutan: semua 200, tanpa efek samping, health tetap 200. |
| 8 | Statis | PASS | grep dangerouslySetInnerHTML/innerHTML di src/ → 0 hasil. Test suite fix: pytest tests/test_wave5_f1.py → 11 passed. |

## Verifikasi perbaikan temuan

- T-1 (Medium): FIXED. _open_pdf_safe dipakai di semua jalur fitz.open pada file user (pdf_convert pdfstudio.py:322, _open_owned_pdf). Retest: PDF korup → 400, bukan 500.
- T-2 (Low): FIXED. _validate_upload_magic (workspace.py:87-105) menolak upload .pdf tanpa header %PDF- → 400. Retest: fake.pdf → 400 saat upload. Catatan minor (informational, bukan blocker): check hanya 5 byte pertama — file dengan header %PDF-1.4 + isi garbage tetap lolos upload, tapi kena guard T-1 (400) saat convert. Sudah sesuai ancaman yang dimodelkan (input korup gagal 4xx di semua jalur).
- T-3 (Low/observasi): tetap terbuka, sesuai catatan awal — hardening layer infra (rate limit di reverse proxy/gateway), di luar scope kode ini, bukan blocker gate.

## Kebersihan uji

- Semua file milik akun uji retest dihapus via cleanup API sendiri (deleted:11+1+1); sisa file di workspace/ adalah milik user lain/audit sebelumnya (bukan milik retest ini), dibiarkan.

## Kesimpulan retest

Semua skenario gate lulus. Tidak ada 500 pada input berbahaya; input korup ditolak 400 di upload maupun convert. Isolasi user, traversal, XSS escape, auth, dan batas ukuran terverifikasi ulang pada kode bad7d65.

SECURITY_GATE: PASS
