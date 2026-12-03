# W12b fix — QA batch B (wave 12b)

Basis: HEAD a2cd294. Sumber bug: .lead/w12/qa-b-report.md. Data uji PANJANG (seed: 14 jurnal judul/DOI panjang, draf dengan URL tanpa spasi 216 char, 14 marker).
Verifikasi: tsc exit 0 (tsc.txt), next build exit 0 di $TMPDIR/qab-build (build.txt; src salinan = src repo, `diff -rq` identik),
Playwright /usr/local/bin/python3, backend QA 8297 (sqlite temp), FE next start 3117. Data mentah: verify.json, shots/.

| bug# | status | bukti angka | file:baris |
|---|---|---|---|
| 1 overflow 360 draft | PASS | draft@360 main 345/345 doc 345/360; drafts-id@360 345/345; 768 753/753; 1280 1017/1017 (sebelumnya 544>345) | src/components/DraftEditor.tsx:207; src/styles/design-tokens.css:35,105 |
| 2 AdvisorPanel i18n | PASS | EN "Proposal advisor… 0 / 6 criteria met"; BM "Penasihat cadangan… 0 / 6 kriteria dipenuhi", aria "Jumlah skor penasihat" | src/components/AdvisorPanel.tsx:43-195; src/i18n/w12b.ts |
| 3 marker hit-area | PASS | a.v2-marker ::after 44x44; 0 elemen <44 di draft/drafts-id@360 | src/styles/design-tokens.css:96-97 |
| 4 checkbox ResultsList | PASS | label min-h 44, .v2-hit 44x44; 0 elemen <44 research-id@360 | src/components/ResultsList.tsx:225,231,252,332; design-tokens.css:109 |
| 5 tombol ↻ AskPanel | PASS | .v2-hit-sm 44x44 + aria-label i18n; 0 elemen <44 workspace/project@360 | src/components/AskPanel.tsx:263; design-tokens.css:110 |
| 6 loading state | PASS | API ditunda 2.5s: research-id/draft/drafts-id aria-busy=1, skeleton=8, flash "Summary is not available" = false | src/app/research/[id]/page.tsx:175-181 (draft/drafts sudah punya skeleton: research/[id]/draft/page.tsx:100) |
| 7 research/new offline | PASS | API di-abort: UI tampil "Cannot reach the server. Check your connection and try again." | src/app/research/new/page.tsx:27-30,47 |
| 8 link My Library | PASS | .v2-link-hit min-h 44; 0 elemen <44 tools-pdf/tools-research@360 | src/app/tools/pdf/page.tsx:284; src/app/tools/research/page.tsx:293 |
| 9 sidebar item | PASS | min-h 44 semua item; drawer@360 0 elemen <44; dot ada, aside top 0 tinggi 700=vh (sticky utuh) | src/components/dashboard-v2/Sidebar.tsx:161,184,204,241,253 |
| 10 aria 'Citation n' | PASS | aria-label pakai x("ask.cite") (EN Citation / BM Petikan) | src/components/AskPanel.tsx:185 |
| 11 transcriber 503 | PASS | 503 mock: "Transcription service is unavailable right now. Please try again later." (bukan JSON) | src/app/transcriber/page.tsx:68,108; src/i18n/w12b.ts (tr.unavail EN+BM) |
| 12 font Newsreader | PASS | adjustFontFallback:false; build.txt tanpa warning Newsreader/capsize | src/app/layout.tsx:12 |
| 13 | SKIP (INFO, BLOCKED lingkungan) | — | — |

Overflow 360/768/1280 di 9 rute (research-new, research-id, draft, drafts-id, transcriber, tools-pdf, tools-research, workspace-id, project): 27/27 ok.
Hit-area <44px di 360 dan 1280: 0. Console error: 0 di 27 halaman×viewport.

Sisa risiko:
- Teks konten dari backend (judul kriteria advisor, guidance, mode "RULE-BASED ADVISOR") tetap EN — data backend, di luar scope FE.
- adjustFontFallback:false: fallback Newsreader tanpa metric override, potensi CLS kecil saat swap di halaman auth (kosmetik).
- .v2-hit memakai margin negatif -12px; posisi visual checkbox tetap, tapi area 44px bisa tumpang tindih tipis dengan padding kartu.
- Verifikasi visual vision tidak tersedia (503/403); bukti berbasis ukur DOM + screenshot tersimpan.
- Warning lint lama react-hooks/exhaustive-deps (dotY) di W16v2 shell tidak disentuh.

Commit: commit yang memuat file ini, pesan 'fix(w12b): perbaikan QA batch B (13 bug, 12 diperbaiki)' (lokal, belum push; hash: git log -1 --grep w12b).

RUN_ID=6bece0a9-128b-4f85-bc40-7f4769822e69
