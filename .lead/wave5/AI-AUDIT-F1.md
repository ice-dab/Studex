RUN_ID=2188b128-8dc3-4138-9be9-3e2b1f0b1ed1

# AI Audit — Wave 5 F1 (commit c36fae0, 9d03500, 6d6600d)

READ-ONLY: tidak ada file produksi yang diubah. Audit diff 3 commit wave5-f1 + baca file penuh (pdfstudio.py, main.py, workspace.py, models.py, api.ts, page.tsx, helpers.ts) + verifikasi runtime (probe PyMuPDF, pytest, tsc).

## Ringkasan eksekusi verifikasi

- pytest: backend/.venv/bin/python -m pytest tests/test_wave5_f1.py -q → 9 passed (semua test hijau, tapi test TIDAK menutup temuan di bawah).
- tsc --noEmit → 0 error.
- Probe `_markdown_to_pdf` lokal: input 122 kata, output PDF 1 kata, 2 halaman → TERKONFIRMASI bug truncation teks (temuan T2).
- fitz FutureWarning: `import fitz` deprecated, migrasi `import pymupdf` (low).

## Tabel temuan (worst-first)

| # | Severity | Lokasi | Temuan | Saran fix |
|---|----------|--------|--------|-----------|
| T1 | MEDIUM | backend/app/pdfstudio.py:486-492 | `POST /api/files/cleanup?ttl_hours=0` — user login dapat hapus SEMUA workspace file miliknya di luar TTL default (termasuk file baru-baru dibuat, source=generated dari wave4/5, termasuk file yang baru saja diupload/convert). `ttl_hours=0` valid (ge=0) → cutoff = now → mass delete per-user. Bukan lintasan antar-user (scoped user_id), tapi DoS data-dirlo terhadap own-data tanpa konfirmasi. | Batasi ttl_hours minimal = file_ttl_hours() (atau drop param), atau tolak nilai 0 / requires confirm. |
| T2 | HIGH (fungsional) | backend/app/pdfstudio.py:438-450 | `_markdown_to_pdf`: `insert_textbox` box height `size*2.6` menampung ±2 baris teks terwrap; baris panjang > 2 baris wrap → `rc<0` → retry di page baru di box SAMA (y=60, tinggi tetap size*2.6) → masih tidak muat → teks hilang senyap (PyMuPDF tidak menulis apa pun jika tidak fit). Diverifikasi: 122 kata → 1 kata di PDF. Semua roundtrip md→pdf user memotong konten. | Implement wrap manual: pecah teks jadi chunk per baris ukuran font (page.insert_textbox rc>0 sebagai ukuran, atau TextWriter/`fitz.Story`), atau pakai `fitz.Story` API langsung untuk layout text-flow. |
| T3 | MEDIUM | backend/app/pdfstudio.py:455-472 | `cleanup_expired_files` menghapus file `source=upload\|generated\|search_saved` TANPA filter source — file `search_saved` (paper hasil riset yang disimpan user, wave sebelumnya) ikut terhapus oleh thread hourly. Blast radius melebihi "ephemeral workspace" yang diklaim PRD. | Tambah `.where(WorkspaceFile.source.in_(("upload","generated")))` atau kolom `ephemeral` eksplisit. |
| T4 | MEDIUM | backend/app/main.py:97-112 | Thread cleanup `while not _cleanup_stop.wait(3600)` — delay pertama 1 jam, tapi JIKA cleanup_expired_files lambat/lelah lalu exception ditelan `except Exception: pass` tanpa logging → kegagalan cleanup tidak pernah terlihat di produksi (Render). Tanpa log = silent data retention (file expired menumpuk → disk penuh). | `logging.exception("cleanup failed")` dalam except; pertimbangkan lock antara thread dan endpoint manual (race delete: os.unlink + db.delete pada row yang sama → benign, sqlite bersifat serialized, tapi race dengan save_bytes commit bisa orphan file disk bila row belum commit — minor). |
| T5 | MEDIUM | backend/app/pdfstudio.py:293-299 (image→pdf, wave4 lama tapi diff menyentuh blok ini di c36fae0) | `open(src.storage_path,"rb").read()` tanpa close → ResourceWarning fd leak kecil; juga `fitz.open(src.storage_path)` untuk image, lalu `img[0].rect` — jika file image 0-byte/korup, `fitz.open` raise → unhandled → 500 (bukan 400). Error handling minim. | `with open(...) as f: page.insert_image(..., stream=f.read())`; bungkus try/except → 400. |
| T6 | MEDIUM | backend/app/pdfstudio.py:386-391 | `_read_text`: `open(...,"rb").read()` fd leak (tanpa with). Docx corrupt → `Document()` raise → 500. 25MB txt dibaca seluruhnya ke memori + `page.get_text()` selanjutnya → potensi memori Render (512MB) untuk file besar multi-page: docx→pdf dari 25MB docx + banyak paragraf → list `parts` string besar + PDF build → ok-ish tapi monitor. | `with open(...)`; try/except → 400. Pertimbangkan streaming untuk >10MB. |
| T7 | LOW | backend/app/main.py:107-115 | `@app.on_event("startup"/"shutdown")` deprecated FastAPI → lifespan. Juga jika reload/dupe startup (uvicorn workers>1 di Render) → N thread cleanup jalan (benign, sqlite serialized, tapi redundant). | Migrasi ke lifespan context manager. |
| T8 | LOW | backend/tests/test_wave5_f1.py:148-168 | Test "force recent zip mtimes" — blok `zipfile.ZipFile(path) as z: names = z.namelist()` TIDAK DIPAKAI (dead code, variabel `names` unused); `os.utime` hanya mengubah mtime file .docx di disk, TIDAK mempengaruhi `created_at` di DB — test ini hanya kebetulan lolos karena cleanup pakai `created_at` DB, bukan mtime. Menandakan misunderstanding implementasi oleh AI (klaim "force recent zip mtimes" tidak relevan). | Hapus blok zipfile/utime; jika ingin deterministik, backdate `created_at` DB langsung. |
| T9 | LOW | src/app/tools/pdf/helpers.ts:57-73 | `assert(...)` di module top-level — dieksekusi saat import di PRODUCTION build Next.js (bukan hanya test). Semua 14 assert jalan tiap page-load; gagal → crash halaman. Ini bukan unit test (komentar bilang "unit-tested with node --test" tapi tidak ada file test terpisah). | Pindah assert ke test file terpisah / hapus dari module production. |
| T10 | LOW | src/lib/api.ts:357-359 | `cleanupFiles()` return `Promise<unknown>` — frontend `doCleanup` tidak menampilkan hasil (jumlah file dihapus) ke user, tombol "Clean old files" tanpa feedback hasil. Kontrak response (`{deleted, ttl_hours}`) tidak dimanfaatkan. | Type response CleanupResponse + tampilkan "N files deleted". |

## Verifikasi klaim keamanan CONTEXT (security gate)

- `ws.owned_file` user_id filter → dipakai di upload/convert/download/cleanup: VERIFIED (pdfstudio.py:286-289, 486-492; workspace.py:107-111). Isolasi antar-user OK.
- `storage_path` tidak dari client: VERIFIED (workspace.py:70-71, uuid + ext allowlist; sanitize_name untuk metadata).
- `html.escape` di convert html: VERIFIED (pdfstudio.py:335-336, 343) — tiap line dan title di-escape. Perhatian kecil: baris dengan `if line.strip()` menghilangkan blank line (formatting), bukan security.
- Token di localStorage: konsisten dengan pattern existing (bukan best practice, tapi out of scope wave lama).
- `dangerouslySetInnerHTML`: TIDAK ADA di page.tsx baru → VERIFIED (grep tidak menemukan).
- Backend token TTL 7 hari (login) — sesuai wave lama, bukan temuan baru.

## Catatan CWE-mapped

- T1: CWE-284 (improper access control — parameter yang memperluas hak hapus di luar TTL kontrak) / data destruction.
- T2: CWE-628 (fungsi tidak memenuhi kontrak — silent truncation).
- T5/T6: CWE-770 (alokasi resource tanpa batas/error) + fd leak CWE-404.
- T4: CWE-754 (improper exception handling — swallow exception).

## Konsistensi kontrak API frontend-backend

- `convertPdf` target "md\|txt\|docx\|html\|images\|pdf" ↔ backend `ConvertRequest._target` sama: OK.
- `file_ids` hanya untuk images, `file_id` untuk lainnya: frontend handle keduanya: OK.
- `extForTarget` "images"→"png": OK.
- `cleanupFiles` body `"{}"` + Content-Type application/json: OK.
- BASE_URL di-duplicate antara page.tsx dan api.ts (kecil, DRY, tapi tidak bug).

## Kesimpulan

Wave 5 F1 secara umum solid: isolation user_id, path handling, escaping HTML, whitelist ext — semua klaim keamanan CONTEXT terverifikasi. Masalah utama BUKAN security, tapi kualitas: (1) `_markdown_to_pdf` silently truncates konten — bug fungsional paling serius karena fitur utama F1 (roundtrip md→pdf) kehilangan teks pada baris panjang; (2) `ttl_hours=0` di cleanup memungkinkan mass delete per-user di luar TTL kontrak; (3) cleanup thread menelan exception tanpa logging. Tidak ada temuan CRITICAL. Rekomendasi: fix T2 sebelum gate merge wave5; T1/T3/T4 sebagai follow-up commit kecil.
