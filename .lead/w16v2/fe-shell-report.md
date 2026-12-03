# W16v2 FE Shell Report — app shell sticky + dot animasi (frontend-engineer)

Repo: Studex, HEAD dasar 49195ef. Lanjutan worker W16v2 (10 file lokal, tsc/build
sudah hijau). Pekerjaan sesi ini: jalankan uji Playwright 9 kriteria, perbaiki
probes QA (bukan desain), verify + build ulang, commit.

## Ringkasan perubahan (warisan worker sebelumnya + sesi ini)
- AppChrome (src/components/v2/AppChrome.tsx, BARU): shell bersama dipasang root
  layout (RootFrame) — Sidebar/TopBar/Drawer/Modal/auth guard satu instance,
  tidak remount saat navigasi (bug 4a/5). Struktur `flex h-dvh overflow-hidden`
  + `main overflow-y-auto` (bug 1). Path app = isAppPath (dipakai Header.tsx).
- PageShell/DashboardApp: hanya konten; chrome di AppChrome.
- nav.tsx: Rubric href "/rubric" (bug 3) + route baru src/app/rubric/page.tsx.
- Sidebar.tsx: dot tunggal absolute, translateY 300ms cubic-bezier(0.22,1,0.36,1),
  posisi = rect item aktif vs nav + scrollTop, ResizeObserver + fonts.ready;
  load pertama tanpa animasi; kolom logo/menu-scroll/kartu-akun-pinned.
- globals.css: hapus margin-negatif/100vw (bug 2), scrollbar-gutter stable.
- settings/library: skeleton dimensi sama dengan final (bug 6).
- Sesi ini (script QA saja, bukan desain): scripts/tmp-w16v2-qa.py — email
  signup unik per run (DB QA lama sudah berisi email tetap), crop kartu akun
  saja (hash aside penuh salah ukur — dot nav memang pindah), probe scroll:
  panjangkan child main karena window tak bisa scroll (h-dvh) — main yang
  scroll, bukan window (justru bukti bug 1 fixed).

## Hasil uji 9 kriteria (angka dari .lead/w16v2/verify.json)

1. Klik berurutan 10 item (Dashboard->Literature->Library->Workspace->
   Assistant->Transcriber->History->Converter->Rubric->Settings): SEMUA url_ok
   true; Rubric -> /rubric (rubric_not_dashboard true); dot_final_matches_item
   true semua (deviasi <=2px).
2. Dot animasi: 9 perpindahan, semua moved+continuous+monotone; sample 50ms x9
   per item, contoh Literature 97.5 -> 216.2 (168.4, 205.5, 213.3, 215.7,
   216.2...); refresh frame pertama benar: library/settings/rubric/reload_search
   semua true; klik cepat 5x (settings,rubric,converter,settings,rubric) ->
   dot berakhir di Rubric (true).
3. Grup Research: dot sub 216.2 -> parent 146.5 (tutup) -> 216.2 (buka lagi).
4. Kartu akun: hash screenshot kartu akun (crop) SAMA di 4 halaman
   (first_vs_rest_equal true, hashes_equal_after_first true).
5. hscroll: 1280 sw 1265/cw 1280, 1440 sw 1425/cw 1440, 1596 sw 1581/cw 1596 —
   hOverflow FALSE semua; /research/new sw 1581 vs cw 1596 false (dulu 1273 vs
   1265 = true).
6. Sidebar boundingBox saat scroll konten 1200px: x 0 -> 0, width 248 -> 248
   (stable true); main_scrolls true; window.scrollY tetap 0.
7. Tablet 1024: hOverflow false, sidebar visible; 899: drawer terbuka, nav
   Settings OK, hOverflow false. Mobile 390: drawer terbuka, hOverflow false.
8. Console errors: 0 (list kosong), pageerror 0.
9. QA visual (anak delegasi, pixel-analysis karena backend vision 503):
   4/4 PASS — dashboard-1280 (dot y98 baris Dashboard), rubric-1280 (dot y460
   baris Rubric, konten beda 37517 px sampel vs dashboard — bug 3 fixed),
   settings-scrolled (sidebar x0-248 0 diff px, kartu akun tetap y732),
   mobile-390-drawer (13 row nav, backdrop dim, dot baris Dashboard y142).

## tsc + build (salinan rsync, bukan repo)
- tsc --noEmit: exit 0, output kosong (.lead/w16v2/tsc.txt).
- next build: exit 0 (.lead/w16v2/build.txt), route /rubric 1.06 kB static.
- Salinan: $TMPDIR/w16v2-build2-* (rsync --exclude node_modules/.next/.git/.lead).

## File:baris kunci
- src/components/v2/AppChrome.tsx:99 (shell h-dvh), :23 (isAppPath), :111 (main
  overflow-y-auto), :56 (AppChrome state).
- src/components/dashboard-v2/Sidebar.tsx:25 (DOT_TRANSITION), :60-95
  (measureDot + animate gating), :129 (nav overflow-y-auto), :291 (Sidebar
  h-full, non-sticky).
- src/components/dashboard-v2/nav.tsx:22 (rubric href "/rubric").
- src/app/rubric/page.tsx (route baru).
- src/app/globals.css:44-53 (width 100%, scrollbar-gutter stable).
- src/app/layout.tsx:22 (RootFrame).
- scripts/tmp-w16v2-qa.py (uji E2E, /usr/local/bin/python3 + Playwright;
  backend QA 8295 sqlite $TMPDIR/w16v2-qa.db, FE 8296 next start).

## Perlu dicek manual (sir/lead)
- Drawer mobile: strip ~15px kanan (gutter) tidak ter-dim backdrop — kosmetik.
- Kontras opsi dropdown aktif #0E6F59 di #ECEBE4 ~4.5-4.7:1, borderline AA.
- Drawer mobile belum ada focus trap.
- /dashboard2 (jika masih dipakai) kini ikut shell AppChrome — verifikasi view.

## Commit
feat(w16v2): app shell sticky + dot animasi — git -c user.name='Presley Yee'
-c user.email='presleyyee@gmail.com'. TANPA push. Hash: lihat baris di bawah
setelah commit (git log -1 --format=%H tercantum di laporan final).

RUN_ID=6f41348d-6ca6-4f4f-a3a2-557d5a7fa31e
