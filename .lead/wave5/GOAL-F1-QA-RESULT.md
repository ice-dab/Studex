RUN_ID=2188b128-8dc3-4138-9be9-3e2b1f0b1ed1
RUN_ID=2fc2eada-d127-4aa7-9543-2530ffe0e2c0

# GOAL-F1-QA-RESULT — E2E QA PDF Converter (wave 5, F1)

Tanggal: 2026-12-02. Runner: test-automation-engineer (IC Web Studio).
Skrip: `scripts/qa-shots/wave5-f1-e2e.py` — Playwright (chromium for-testing) + PyMuPDF, dijalankan `/usr/local/bin/python3`.
Lingkungan: backend live http://127.0.0.1:8210 (uvicorn lead, tidak direstart) + UI live http://localhost:3111 (dev OWL, route /tools/pdf, tidak disentuh).
Data uji di-generate sendiri per run (PDF 1 halaman via PyMuPDF, .md inline, akun via POST /api/auth/signup) — tidak ada data seed.

## Hasil: 8/8 PASS (dijalankan 2x berturut-turut, deterministik)

| # | Skenario | Hasil | Bukti |
|---|----------|-------|-------|
| 0 | Signup QA via API (backend live) | PASS | http=201, token diterima |
| 1 | Guard login: /tools/pdf tanpa token | PASS | redirect ke /login |
| 2 | PDF nyata -> md, unduh via klik Download | PASS | qa-source.md, 66 chars, teks sumber ada |
| 3 | Round-trip .md -> pdf | PASS | qa-roundtrip.pdf, %PDF-, 1 halaman, "Title"/"paragraph"/"bullet" kembali |
| 4 | File .exe ditolak client-side | PASS | alert: "Unsupported file type .exe. Allowed: pdf, md, txt, docx." |
| 5 | Token sampah -> 401 | PASS | redirect /login, token localStorage dihapus (None) |
| 6 | Screenshot desktop 1440 + mobile 390 (state hasil terisi) | PASS | file ada + terverifikasi visual: section Result + tombol Download terlihat |

Output run (kedua run identik):
```
[PASS] 0 setup: signup QA via API (backend 8210 live)
[PASS] 1 guard login: /tools/pdf tanpa token -> /login
[PASS] 2 pdf -> md convert + download teks sumber
[PASS] 3 md -> pdf round-trip (%PDF- + teks kembali)
[PASS] 6 mobile 390 hasil terisi + screenshot
[PASS] 4 .exe ditolak client-side
[PASS] 5 token sampah -> 401 -> /login
[PASS] 6 verifikasi screenshot desktop 1440 + mobile 390
SUMMARY: 8/8 PASS
```

## Artefak
- Skrip: `scripts/qa-shots/wave5-f1-e2e.py`
- Screenshot desktop: `.lead/wave5/shots/qa-desktop-1440.png` (75987 bytes)
- Screenshot mobile: `.lead/wave5/shots/qa-mobile-390.png` (58142 bytes)

## Catatan transport QA (temuan konfigurasi, bukan bug kode)
UI dev 3111 di-bake `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000` (dari `.env.local`) dan backend (8210 maupun 8000) hanya mengizinkan CORS origin `http://localhost:3000` (default CORS_ORIGINS). Kombinasi ini memblok fetch dari halaman 3111: preflight OPTIONS ditolak (400 Disallowed CORS origin), dan backend 8000 adalah build lama tanpa wave5 (upload .md -> 400 "Unsupported file type: .md"). Backend 8210 punya wave5 lengkap (probe API: md->pdf 200).
Workaround QA (tanpa sentuh kode produksi, tanpa restart server): Playwright `page.route` proxy transparan — rewrite request UI `localhost:8000 -> 127.0.0.1:8210` + header CORS sintetis pada preflight. Semua request adalah HTTP nyata ke backend live 8210 dengan respons byte-asli; tidak ada mock.
ESKALASI ke lead: agar UI dan backend selaras (set `NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8210` di env dev + `CORS_ORIGINS` sertakan origin UI), supaya integrasi jalan tanpa proxy QA. Perubahan env/konfigurasi bukan scope QA — tidak diubah.

## Batasan yang dihormati
- Tidak ada perubahan kode produksi (git status: hanya skrip QA baru, untracked).
- Backend 8210 dan dev 3111 tidak direstart/dimatikan; landing tidak disentuh.
- Tidak ada commit, tidak ada push.
