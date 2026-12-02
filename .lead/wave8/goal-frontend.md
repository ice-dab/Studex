GOAL — Wave 8: dashboard v2 (studex-papers) jadi dashboard UTAMA + integrasi fitur nyata.

REPO: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex. HEAD 8cc171a. NO push.

Hasil akhir yang diinginkan (semua wajib):
1. Route /dashboard merender DashboardApp v2 (src/components/dashboard-v2/). Route lama /dashboard2 redirect ke /dashboard. Landing TIDAK disentuh.
2. Semua link lama ke /dashboard tetap valid (AppShell.tsx:34, AuthPanel.tsx:92, Header.tsx:35, onboarding/page.tsx:60 sudah menunjuk /dashboard — cukup ganti isi route).
3. Sidebar v2 diubah dari 5 item dekoratif (Search/Papers/History/Rubric/Settings) menjadi 10 item roadmap dan TERHUBUNG ke fitur nyata:
   - Dashboard -> /dashboard (aktif, konten sekarang)
   - New Research -> /research/new
   - Literature Search -> belum ada: render state 'coming soon' rapi DI DALAM area konten dashboard (bukan link mati, bukan halaman baru)
   - My Library -> /library
   - PDF Studio -> /tools/pdf
   - Workspace -> /workspace
   - Research Assistant -> /tools/research
   - Media Transcriber -> /transcriber (fitur F2 SUDAH ADA penuh di backend + src/app/transcriber — JANGAN buat stub coming-soon untuk ini; item sidebar cukup link ke /transcriber; OCR F3 belum ada -> hanya catatan di laporan)
   - History -> /history
   - Settings -> /settings
   Navigasi pakai next/link router.push; item 'Dashboard' = default aktif.
4. Dashboard utama menampilkan 'Recent research' dari API NYATA getHistory({recent:true}) (src/lib/api.ts:102, AppShell lama src/app/dashboard/page.tsx sebagai referensi pola: 401 -> clearSession + redirect /login; loading skeleton; empty state) — BUKAN dummy PAPERS. Kartu recent: title/derived_query, purpose (PURPOSE_LABEL), status pill, link ke /research/{id}. Hero v2 tetap tampil.
5. User card sidebar + greeting pakai profile NYATA (getProfile, src/lib/types.ts:49): inisial dari research_topic/field, nama field/level; 404 profile -> link ke /onboarding.
6. Dashboard v2 tetap self-contained: v2-shell, TopBar/Ticker/Hero, footer, reduced-motion. Dummy PAPERS/PaperDetail/SearchResults boleh tetap sebagai view 'Literature Search' coming-soon ATAU dihapus — pilih yang paling sedikit diff, jelaskan di laporan.
7. QA: E2E (playwright sudah dipakai repo, lihat scripts/tmp-probe-*.py) login -> /dashboard render v2 + semua nav item klik valid + recent research nyata; screenshot 1280 ke docs/reconstruction/dashboard/ atau .lead/wave8/. npm run lint + typecheck + build (NEXT_DIST_DIR=.next-wave8 agar tidak menabrak next dev) + pytest backend lulus.

Batasan:
- JANGAN sentuh: src/app/landing/, src/app/page.tsx, AppShell lama, backend (kecuali test fixture). Tidak ada dependensi npm baru.
- Dashboard v2 tetap client component; autentikasi client-side (pola clearSession) sama seperti dashboard lama.
- Login/signup flow tidak diubah (sudah menunjuk /dashboard).

Bukti yang harus dikembalikan (path nyata, diverifikasi lead):
- .lead/wave8/REPORT-WAVE8.md berisi: integrasi apa saja yang dilakukan, hasil QA (screenshot paths, E2E hasil, lint/typecheck/build/pytest output ringkas), catatan keputusan (dummy papers dihapus/dipertahankan), sisa pekerjaan. Baris literal `RUN_ID=abad514f-3c4d-4f0e-976b-caa006c4a438` WAJIB ada di file laporan ini.
- Screenshot 1280: .lead/wave8/dash-1280.png (+ mobile 390 bila sempat).
- E2E script + hasil: .lead/wave8/e2e-wave8.py + log/output.
- JANGAN commit — lead yang commit.

Deadline: selesai dalam sesi delegasi ini (±40 menit kerja).
