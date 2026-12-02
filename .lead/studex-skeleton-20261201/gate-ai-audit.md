RUN_ID=studex-skeleton-20261201
AI_AUDIT: PASS

# Studex Skeleton — AI Code Audit (read-only)

Tanggal: 2026-12-01 · Auditor: ai-code-auditor · Scope: backend (app/main.py, app/credibility.py, app/models.py, tests/test_smoke.py) + frontend (src/lib, src/services, src/i18n, src/components, src/app) vs docs/PRD.md §2–7.

Verifikasi yang dijalankan (bukan klaim):
- `backend/.venv/bin/python -m pytest -q` → 8 passed (0.33s)
- `npm run typecheck` (tsc --noEmit) → 0 error
- `npm run build` (next build) → sukses, 7 route ter-render

## Ringkasan

Rubric F02 deterministik dan match PRD (4 sinyal: band sitasi relatif usia, retraction, predatory checklist, metadata completeness → score + reasons + narrative). Smoke tests meng-assert field nyata dan status code yang benar (422, 400, 501). Tidak ada import/dependency halusinasi — semua dependency di pyproject.toml terpasang dan terpakai. Tidak ada endpoint yang diinvent frontend (4 endpoint di api.ts semuanya ada di main.py). Tidak ada rahasia/credential di kode. Skeleton layak lanjut build; temuan di bawah untuk builder perbaiki sebelum demo.

## Findings (worst-first)

1. MEDIUM — src/lib/types.ts:5,10 — Mismatch TS vs Pydantic: `year: number` vs `year: int | None = None`; `credibility: CredibilityResult` (non-nullable) vs `credibility: CredibilityResult | None = None`. sample-003 mengirim `year: null` — runtime tidak crash (badge pakai guard `c &&`), tapi type berbohong; konsumen baru akan percaya field selalu ada. Fix: `year: number | null` dan `credibility: CredibilityResult | null`, sesuaikan guard di komponen.

2. MEDIUM — src/lib/types.ts:1-11 — TS `Paper` menghilangkan `journal` dan `publisher` yang ADA di Pydantic Paper (models.py:25-26) dan dipakai rubric (penalti -8 per flag + -10 metadata). Runtime selamat secara kebetulan: search page menyimpan JSON penuh ke localStorage, jadi key `journal`/`publisher` ikut terkirim saat POST /api/credibility. Kontrak typed menyembunyikan field yang mengubah skor — kontrak FE/BE harus eksplisit. Fix: tambah `journal: string | null; publisher: string | null` di TS Paper (dan di type inline di src/app/search/[id]/page.tsx:31-40).

3. MEDIUM — src/app/search/[id]/page.tsx:49-67 — Klik "Export PDF" (backend 501 di skeleton) → `setError` → seluruh halaman render view error (line 77-86) dan MENGHAPUS view credibility yang sudah termuat. Kegagalan export seharusnya pesan inline, bukan mengganti halaman. Fix: pakai state `exportError` terpisah, render di bawah tombol.

4. MEDIUM — backend/app/main.py:74-83 — `req.query` diabaikan total: search mengembalikan 3 sample papers untuk query apa pun. Sesuai niat stub (comment line 25 jujur), tapi test `test_search` memberi kesan pencarian berfungsi — padahal hasil identik untuk semua query. PRD F01 done criteria belum terpenuhi (query "machine learning in education" ≥10 hasil). Fix (saat integrasi nyata): filter/ranking minimal per query; tandai TODO eksplisit di route.

5. LOW — src/app/search/[id]/page.tsx:147 — `t("export.loading")` tidak ada di dict en/ms (src/i18n/index.tsx). Fallback `?? key` menampilkan literal "export.loading" ke pengguna saat export berjalan. Fix: tambah key "export.loading" di kedua bahasa.

6. LOW — src/components/CredibilityBadge.tsx:10 vs backend/app/credibility.py:120-125 — Threshold badge hijau `score >= 70`, backend verdict "Likely credible" `>= 75`. Paper skor 70-74 tampil hijau di UI padahal backend bilang "Mixed signals — verify before citing". Fix: samakan threshold (70 di kedua tempat, atau 75).

7. LOW — backend/app/main.py:18-23 + PRD §2.2 — CORS `allow_origins=["*"]` dan tidak ada auth di endpoint AI/export. PRD mensyaratkan "AI & export endpoints authenticated" — belum ada sama sekali. Ada comment ponytail "lock to Vercel domain before demo" (jujur, bukti kesadaran), tapi ini WAJIB sebelum deploy 3-5 Des. Fix: restrict origin ke domain Vercel + token sederhana pada /api/export dan endpoint AI nanti.

8. LOW — backend/app/main.py:65-66,97 — `_last_search` global: GET /api/export mengandalkan state modul, bukan request. Multi-user (demo DIA + juri bersamaan) bisa men-download hasil query orang lain. Privacy PRD §2.2. Fix minimal: POST /export menerima payload papers; atau key cache per-query. Sekarang: catat sebagai batasan skeleton.

9. LOW — backend/app/credibility.py:50 — `title = (paper.journal or "").lower() or (paper.title or "").lower()`: bila journal kosong, QUESTIONABLE_TITLE_TOKENS ("international journal of", dll.) dicocokkan ke JUDUL PAPER, bukan nama jurnal. Nama variabel `title` menyesatkan; logika memangsa fallback ke field yang bukan indikator jurnal. Fix: hanya cek token bila `paper.journal` ada (token jurnal tidak pernah valid di judul paper).

10. LOW — backend/app/models.py:39-40 — `CredibilityRequest` dead code: route /api/credibility memakai `Paper` langsung (main.py:87). Hapus atau pakai.

11. INFO — PRD F03 gaps: export md tidak memuat tanggal, filename `studex-report.md` bukan `studex-<slug>-<date>.md`, PDF 501 (dinyatakan stub, jujur). PRD done criteria F03 belum terpenuhi — bukan bug, tapi PR-gap yang harus ditutup sebelum demo.

12. INFO — src/app/search/page.tsx:74-76 — Empty state `results.length === 0` unreachable di skeleton (backend selalu kembalikan 3). Loading dan error state reachable (backend mati → catch → error view ✓). Setelah integrasi nyata, pastikan backend benar-benar bisa kirim list kosong.

13. INFO — backend/app/main.py:92 — parameter `format` men-shadow builtin Python. Nitpick; ganti `fmt` saat menyentuh file ini.

## Hal yang benar (anti-halusinasi checks)

- Endpoint FE↔BE: getHealth→GET /api/health, postSearch→POST /api/search, postCredibility→POST /api/credibility, getExport→GET /api/export — semua ada, tidak ada endpoint fiktif. Method + shape body cocok.
- Status code: FE `request()` hanya cek `res.ok` (generik, tidak berasumsi kode spesifik — aman); tests meng-assert 200/422/400/501 sesuai perilaku route nyata.
- Exception handling: FE pakai try/catch + state error (tidak menelan diam-diam); BE pakai HTTPException eksplisit. Tidak ditemukan silent swallowing.
- Determinisme rubric: tidak ada RNG, tidak ada clock selain `date.today()` untuk usia paper (deterministik per hari, wajar).
- i18n: semua key terpakai konsisten kecuali "export.loading" (finding 5); fallback en→key rapi; localStorage persist + hydrate benar.
- Smoke tests: assert field nyata (`score`, `citation_band`, `metadata_complete`, `predatory_flags`), bukan hanya status 200.
- Verifikasi build/test/typecheck semua lulus (lihat atas) — bukti tidak ada import/dep halusinasi.

## Denominator & disclaimer

Diverifikasi: 4 file backend + 13 file frontend (semua file TS/TSX + py di luar venv/node_modules). Static review + test/build run lokal; tidak ada analisis dinamik terhadap layanan eksternal (belum ada). Temuan heuristik (mis. #9) diverifikasi dengan membaca alur, bukan eksekusi exploit. Tidak ada rahasia ter-commit; tidak ada rotasi kunci diperlukan.
