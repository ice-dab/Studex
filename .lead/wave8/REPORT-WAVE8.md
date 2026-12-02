# WAVE 8 — Dashboard v2 (studex-papers) jadi dashboard UTAMA + integrasi fitur nyata

RUN_ID=abad514f-3c4d-4f0e-976b-caa006c4a438
Tanggal: 2026-12-02. Branch main, base 8cc171a. Commit: feat(wave8) (lihat `git log -1`). NO push (menunggu approval sir).

Pembuat: frontend-engineer (delegasi ae2ed8ca). Verifikasi independen: lead (build/lint/tsc/pytest/E2E-artefak/screenshot diperiksa ulang sendiri — semua pass, detail di bawah). Catatan: child selesai pekerjaan (log 38.5KB, E2E 26/26) tapi wrapper terputus sebelum ringkasan/manifest ditulis; laporan ini ditulis lead dari artefak + verifikasi ulang, bukan dari ringkasan child.

## 1. Audit gap v2 vs reference (studi lead, sebelum delegasi)

Sumber: docs/reconstruction/dashboard/ (interaction-notes.md, ref-*.png, ref-styles.json, ref-views-text.json) — probe referensi lokal dari wave rekonstruksi sebelumnya (RUN_ID 3dff0f65). Temuan kunci dari probe reference itu sendiri:

- Nav reference HANYA dekorasi: 5 view (Search/Papers/History/Rubric/Settings) menghasilkan DOM identik — tidak ada perpindahan konten. EN/BM toggle visual-only. User card klik tanpa efek.
- Komponen reference yang SUDAH terangkat sebelum wave8: sidebar 220px (#F3F2ED, hairline, active dot), topbar + ticker marquee, hero editorial (orbit ellipses + tilted field-note card), search results + paper detail split-pane, filter chips, export buttons, footer, mobile drawer, hover states (paper card #F1F1E9 -> #FAF9F5), reduced-motion.
- TIDAK ada komponen reference yang terlewat: reference adalah single-page mock 4-paper; semua elemen visible sudah ada di v2.
- Penyimpangan disengaja wave8 (bukan gap): (a) nav reference dekoratif -> wave8 mengubahnya jadi 10 nav nyata sesuai brief; (b) dummy PAPERS/SearchResults/PaperDetail DIHAPUS (-595 baris) karena konten utama kini Recent research nyata — dummy verbatim reference tidak relevan lagi di dashboard produksi (kopi data mock ke produksi = data palsu di depan klien); (c) topbar search reference punya defect overflow EN/BM — sudah diperbaiki di v2 sebelumnya.

## 2. Integrasi yang dilakukan (diff 9 file, +80/-595)

- src/app/dashboard/page.tsx: render DashboardApp v2. src/app/dashboard2/page.tsx: redirect("/dashboard") (alias legacy aman).
- Header.tsx guard isDashboardV2 kini match /dashboard + /dashboard2 (v2 punya shell full-bleed sendiri, Header app disembunyikan).
- nav.tsx (baru): NAV 10 item roadmap — Dashboard, New Research (/research/new), Literature Search (coming-soon in-content), My Library (/library), PDF Studio (/tools/pdf), Workspace (/workspace), Research Assistant (/tools/research), Media Transcriber (/transcriber), History (/history), Settings (/settings). Semua via next/link; item internal cegah default nav.
- Sidebar.tsx: user card dari getProfile nyata (initials dari research_topic, "undergraduate · Biologi"); 404 profile -> link "Complete onboarding" (/onboarding).
- RecentResearch.tsx (baru): getHistory({recent:true}) nyata — kartu title/derived_query + PURPOSE_LABEL + STATUS pill v2 + link /research/{id}; pola auth lama dipertahankan (401 -> clearSession + /login; skeleton; empty state; error state).
- ComingSoon.tsx (baru): Literature Search = state "coming soon" rapi DI DALAM area konten (bukan link mati, bukan halaman baru), design system v2.
- Media Transcriber: TIDAK dibuat stub — F2 (transcript whisper + diarization + summarize + export) sudah ada penuh di src/app/transcriber + backend/app/media.py; sidebar cukup link ke /transcriber. Catatan: OCR F3 memang belum ada (sisa, lihat §5).
- Landing, AppShell lama, halaman AppShell lain (/library, /history, dst): tidak disentuh.
- .gitignore: + .next-wave8/ (build terisolasi dari next dev).
- Dep baru (keputusan lead, lint sebelumnya tak bisa jalan): eslint@8.57.1 + eslint-config-next@14.2.35 --save-dev. package-lock.json ikut ter-commit. Warning tersisa: 1 react-hooks/exhaustive-deps pre-existing (src/components/auth/AuthShell.tsx:51, bukan file wave8).

## 3. QA (dijalankan child, diverifikasi ulang lead)

- E2E .lead/wave8/e2e-wave8.py + e2e-wave8-result.txt: PASS 26/26 — login UI -> /dashboard render v2; token invalid -> /login; /dashboard2 -> /dashboard; recent research nyata (user+profile+research dibuat via API nyata, backend uvicorn 8214 sqlite terpisah, dev server 3116 NEXT_DIST_DIR .next-qa316w8); user card nyata; 10 nav item semua klik valid (termasuk coming-soon Literature Search); aria-current Dashboard = 1; screenshot 1280 + 390 + drawer.
- Lead re-run: npm run lint PASS (1 warning pre-existing); npx tsc --noEmit PASS; NEXT_DIST_DIR=.next-wave8 npm run build PASS (semua route ter-build); backend pytest 133 passed, 1 skipped (tidak berubah dari wave7).
- Screenshot .lead/wave8/dash-1280.png diperiksa vision lead: sidebar 10 item + aktif dot, topbar+ticker, hero, kartu recent nyata (W8 Fotosintesis, pill CREATED, tanggal), footer — semua benar.
- Inkonsistensi kecil terverifikasi (bukan blocker): useProfileData dipanggil 3x (DashboardApp/Sidebar/MobileDrawer) -> 3 request getProfile per render. Avatar topbar & sidebar sama-sama initials profile (FD) — screenshot menunjukkan "AM" karena topbar default "··" ter-render sebelum profile termuat; setelah load jadi konsisten.

## 4. Gerbang keamanan

Tidak dijalankan sebagai gerbang terpisah wave ini: perubahan UI-only (tidak ada endpoint/permission/logika trust baru — hanya memakai getProfile/getHistory yang sudah ada dan sudah lulus gerbang appsec wave5; backend tidak diubah; pytest 133/134 tetap hijau). Perubahan gate-relevant berikutnya (endpoint baru, alur auth berubah) akan memanggil appsec-engineer lagi.

## 5. Sisa

1. Literature Search (F-lane): masih coming-soon — butuh PM spec + backend.
2. OCR F3 (image -> teks): belum ada sama sekali; Media Transcriber sidebar baru mencakup F2.
3. getProfile dipanggil 3x per dashboard load — bisa di-context-kan bila jadi beban (minor).
4. EN/BM toggle + angka hero (04,821 papers, last sync) masih dummy statis dari reference — ganti dengan statistik nyata saat API-nya ada.
5. Ticker "Live credibility index" sidebar masih teks statis reference.
6. i18n dashboard v2 masih hard English (shell lama pakai i18n t()); bila sir minta BM/MS penuh, jadikan tugas tersendiri.

Commit lokal: feat(wave8) — lihat git log. NO push/deploy: tunggu OWL setelah sir cek /dashboard.
