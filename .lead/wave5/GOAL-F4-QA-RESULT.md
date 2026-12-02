RUN_ID=78b1da8f-01bb-4680-8928-00db83ef064a

# GOAL F4 QA — Putaran 2 (final)

Peran: test-automation-engineer, Web Studio. Repo: Studex @ main (lokal).
Tanggal: 2026-12-02. Skrip: `scripts/qa-shots/wave5-f4-e2e.py` (diperbaiki putaran ini).

## Hasil

**E2E: 27/27 PASS.** Log lengkap: `.lead/wave5/f4qa-run.log`.
**Backend pytest:** `tests/test_wave5_f4.py` = **16 passed**; full regression `tests` = **127 passed, 1 skipped**.
Backend live 127.0.0.1:8210 (tidak direstart). UI dev QA port 3113 (distDir `.next-qa314`, start/stop oleh skrip). ILMU :20128 hidup.

## Perbaikan putaran 2 (root cause kegagalan putaran 1)

Putaran 1: 25/27 — dua FAIL: (a) skenario 7 E2E token sampah stuck; (b) pytest backend belum dijalankan.

1. **Skenario 7 (token sampah -> 401 -> /login) — root cause BUKAN produk, tapi harness.**
   Kegagalan pertama: fetch dari Origin http://localhost:3113 ke 8210 diblokir preflight CORS —
   `DEFAULT_CORS` backend (main.py:68-74) hanya mengizinkan 3000/3111; console capture (ditambahkan
   di putaran ini sebagai bukti): `Access to fetch at 'http://127.0.0.1:8210/api/files/upload' from
   origin 'http://localhost:3113' has been blocked by CORS policy ... No 'Access-Control-Allow-Origin'
   header` + `net::ERR_FAILED`. Semua skenario E2E lain di skrip memakai `attach_proxy(page)`
   (intercept fetch -> forward HTTP nyata ke 8210 + header CORS sintetis; respons TIDAK dimock);
   skenario 7 lupa memasangnya. Fix: `attach_proxy(page)` di context skenario 7 (line ~503).
   Bukti kini PASS: `[PASS] 7 E2E token sampah -> 401 -> /login — url=http://localhost:3113/login`
   + screenshot `.lead/wave5/shots/f4qa-auth-redirect.png`. 401 terverifikasi juga di API level:
   `[PASS] 7-API token sampah -> 401 — http=401`.
   Catatan stabilitas: patch tambahan tetap dipertahankan — expect heading `Research Assistant`
   visible SEBELUM `set_input_files`, wait `get_by_text("f4-auth.md")` (memastikan state file
   ter-set sebelum klik Ask), retry 2x + console listener, screenshot sukses/gagal. Dev server QA
   share repo dengan tugas paralel yang mengedit `src/` — pernah terlihat `Fast Refresh full
   reload` yang dapat abort fetch in-flight; retry loop menutup risiko itu.
2. **Hardening wait selector** (dipatch putaran 1, dipertahankan): `text=Answer`/`text=Citations`
   diganti `section[aria-labelledby="answer-heading"]` / `h3:has-text("Citations")` — deterministik
   terhadap teks jawaban yang mengandung kata "Answer"/"Citations".
3. **Backend pytest dijalankan** (putaran 1 belum): 16 passed (F4), 127 passed + 1 skipped (full).

## Tabel skenario (27/27)

| # | Skenario | Hasil | Bukti (log `.lead/wave5/f4qa-run.log`) |
|---|----------|-------|------------------------------------------|
| 0 | signup QA user A + B via API (backend live) | PASS | `http=201` x2 |
| 0 | upload md + pdf 4 hal (data milik test, dibuat via API) | PASS | `md_file=cb99b9d1... pdf_file=3b0c428a...` |
| 0 | dev server QA 3113 (distDir terpisah) ready | PASS | `http://localhost:3113/login` |
| 1 | login UI -> token tersimpan, redirect dashboard | PASS | `token_len=64 url=.../dashboard` |
| 1 | nav /tools/research reachable (heading terlihat) | PASS | `url=http://localhost:3113/tools/research`; shot `f4qa-desktop-1280.png` |
| 1 | link /tools/research ada di AppShell authenticated | PASS | `anchor ada` |
| 2 | guard: /tools/research tanpa token -> /login | PASS | `url=http://localhost:3113/login` |
| 3 | API ask md -> 200 + mode + >=1 sitasi | PASS | `http=200 mode=extractive n_cit=3` |
| 3 | E2E ask md -> jawaban + badge mode + sitasi | PASS | `badge='extractive mode (no AI)' n_cit=3`; shot `f4qa-answer-desktop-1280.png` |
| 3 | E2E badge mode valid | PASS | `extractive mode (no AI)` |
| 4 | E2E klik sitasi -> snippet ter-highlight (mark) | PASS | `mark='## Siklus Calvin...' region='Citation 1 snippet'`; shot `f4qa-citation-click-desktop.png` |
| 4 | mobile 390: answer + klik sitasi highlight | PASS | shot `f4qa-mobile-390.png` |
| 5 | API grounding md: snippet = konten sumber | PASS | snippet rubisco/stroma/Calvin verbatim |
| 5 | API snippet verbatim dari file sumber | PASS | `verbatim prefix-80` |
| 5 | E2E grounding jawaban dari konten sumber | PASS | answer memuat konten md sumber |
| 6 | API pdf: sitasi page dalam rentang 1..4 | PASS | `pages=[4, 1, 2] mode=extractive` |
| 6 | API grounding pdf: snippet = konten halaman 4 | PASS | snippet `Page 4: ... C4 dan CAM` |
| 6 | E2E pdf: sitasi page dalam rentang nyata | PASS | `pages=[4, 1, 2]`; shot `f4qa-pdf-desktop-1280.png` |
| 7 | API token sampah -> 401 | PASS | `http=401` |
| 7 | E2E token sampah -> 401 -> redirect /login | PASS | `url=http://localhost:3113/login`; shot `f4qa-auth-redirect.png` |
| 7 | API file milik user lain: 403/404 jelas | PASS | `http=404 {"detail":"File not found"}` |
| 7 | E2E file milik user lain: 403/404, bukan crash | PASS | `http=404`; shot `f4qa-error-state.png` |
| 7 | API upload .exe ditolak (bukan crash) | PASS | `http=400 Unsupported file type: .exe` |
| 7 | E2E .exe ditolak client-side (error jelas) | PASS | `Unsupported file type .exe. Allowed: pdf, md, txt, docx.`; shot `f4qa-exe-rejected.png` |
| 9 | regression /tools/pdf: upload -> convert -> Download | PASS | `url=.../tools/pdf`; shot `f4qa-regression-pdf-tool.png` |
| — | verifikasi artefak screenshot (desktop+mobile+citation+error) | PASS | semua file ada di `.lead/wave5/shots/` |

Screenshot bukti (`.lead/wave5/shots/f4qa-*.png`): `f4qa-desktop-1280.png`, `f4qa-answer-desktop-1280.png`, `f4qa-citation-click-desktop.png`, `f4qa-mobile-390.png`, `f4qa-pdf-desktop-1280.png`, `f4qa-auth-redirect.png`, `f4qa-error-state.png`, `f4qa-exe-rejected.png`, `f4qa-regression-pdf-tool.png`.
(`f4qa-auth-redirect-fail.png` = artefak kegagalan attempt pertama putaran ini, bukti debugging, tidak dihapus.)

## Temuan bug

| ID | Severity | Lokasi | Deskripsi | Status |
|----|----------|--------|-----------|--------|
| QA-F4-01 | LOW (env/harness, bukan produk) | `backend/app/main.py:68-74` DEFAULT_CORS; skrip QA | Origin QA dev port (3113, dan 3112 milik sesi lain) tidak ada di allowlist CORS backend -> semua browser E2E QA WAJIB pakai fetch-proxy route. Kandidat fix permanen: tambahkan port QA ke DEFAULT_CORS atau start uvicorn QA dengan `CORS_ORIGINS` env — keputusan lead (server 8210 lead-owned, tidak saya sentuh). | Dilaporkan, tidak dieksekusi |
| QA-F4-02 | INFO | `scripts/qa-shots/wave5-f4-e2e.py` skenario 7 | Lupa `attach_proxy(page)` di context skenario 7 (bug harness putaran 1) -> preflight CORS ditolak -> "Failed to fetch" salah terbaca sebagai produk gagal redirect. | FIXED putaran 2 (27/27) |

Tidak ada temuan bug produk baru di putaran 2. Semua negative path (401, 403/404, 400 .exe, client-side reject) berperilaku benar.

## Mode jawaban (extractive vs ilmu)

Mode aktual server: **`extractive`** pada semua ask putaran ini (`mode=extractive`, badge UI
`extractive mode (no AI)`), padahal ILMU :20128 hidup — konsisten dengan laporan F4-BACKEND:
uvicorn 8210 adalah proses lead yang TIDAK direstart, jadi env `RESEARCH_LLM_PROVIDER` /
ILMU wiring versi baru tidak termuat di memorinya (fallback extractive, 200, tanpa 503 — sesuai
kontrak goal backend). Perilaku UI tetap jujur menampilkan mode aktual. ILMU end-to-end TIDAK
teruji di server live ini; teruji via pytest (test provider ilmu + fallback) = 16 passed.

## Batasan terpenuhi

- Tidak membunuh/merestart: uvicorn 8210, ILMU 20128, node 3111. (Dev 3113 hidup sesaat, dimatikan skrip.)
- Semua request HTTP nyata ke backend live 8210; proxy QA hanya transport CORS, respons tidak dimock.
- Test data milik sendiri (user QA + file QA dibuat per-run via API), tidak menyentuh data user lain kecuali negative-test ownership (file milik QA user B -> 404).
- Tidak ada file milik tugas paralel (wave6/wave7/onboarding) yang disentuh atau di-commit.

## Commit

Lokal, hanya file milik tugas ini: `scripts/qa-shots/wave5-f4-e2e.py`, `.lead/wave5/GOAL-F4-QA-RESULT.md`, `.lead/wave5/f4qa-run.log`, `.lead/wave5/shots/f4qa-*.png`. Tidak push.
