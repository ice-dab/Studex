# Visual QA Report — STEP 06/07 Rekonstruksi Landing Studex

RUN_ID=4d75020d-9546-42c9-bc73-41f2b2e70702

Referensi: https://studex-lab--1r5tktzr.preview.emergentagent.com
Implementasi: `/landing` (build produksi lokal, port 3111, dimatikan setelah verifikasi).
Metode: komposit side-by-side reference vs lokal (docs/reconstruction/comparison/side-*.png) untuk 1440/768/390 px, screenshot interaksi (int-*.png), dan verifikasi geometri DOM via Playwright (/usr/local/bin/python3, scripts/reconstruction/verify-768*.py).

## A. Executive Summary

Rekonstruksi landing page Studex (hero, marquee, section 01–05, footer, i18n EN/BM) selesai dan build produksi lulus. Dari komposit tiga viewport, hanya 2 gap fatal terdeteksi — keduanya di breakpoint 768px: (1) header menampilkan nav desktop + CTA wrap 2 baris padahal reference memakai hamburger, (2) pricing stack 1 kolom padahal reference grid 3 kolom. Keduanya diperbaiki dan diverifikasi ulang (screenshot verify-768-*.png + probe DOM). Tidak ada section hilang, layout rusak, atau elemen visual utama hilang di viewport lain.

## B. Reference Analysis

- Halaman aksesibel: 1 (landing, single page; nav adalah anchor) — detail di route-map.md.
- Section diinspeksi: header, hero (preview card + metrik), marquee, 01 Live Instrument (search, filter, chips, daftar 7, panel rubrik), 02 How the Score Works, 03 Paper Detail, 04 Pricing, 05 FAQ accordion, footer CTA.
- Viewport: 1440x900, 1280x800, 768x1024, 390x844 + interaksi (hover header, FAQ open, lang BM, mobile menu).
- Karakteristik desain: latar off-white #F6F5F0, aksen teal/green, tipografi serif display + sans body + mono label, kartu ber-border hairline, stempel "RETRACTION CAUGHT" miring, marquee ticker, rubrik sinyal dengan progress bar.

## C. Implementation

- Komponen: src/components/landing/ (Hero, Marquee, DemoSection, MethodSection, RubricSection, PricingSection, FaqSection, Footer2, Header2, Reveal, bits, data) — lihat component-map.md.
- Route: `/landing` (dipakai ulang layout existing, tanpa router baru).
- Styling: Tailwind CSS + token warna baru (p2, ink2, inksoft, line/line2, accent, tier, badge-*, watermark) di tailwind.config.ts; globals.css untuk marquee/animasi.
- Dependensi baru: tidak ada.
- i18n: kunci `l2.*` EN + BM ditambahkan di src/i18n/index.tsx.

## D. Visual Fidelity

### Hasil komposit (side-1440x900.png, side-768x1024.png, side-390x844.png)

| Perbedaan terdeteksi | Prioritas | Root cause | Tindakan | Validasi |
|---|---|---|---|---|
| 768px: nav link inline tampil + CTA `Open Studex` wrap 2 baris, reference hanya hamburger | P0 | breakpoint `md:` (768px) dipakai untuk nav desktop padahal reference memakai `lg:` (1024px); terkonfirmasi reference 1280px menampilkan nav inline | ubah 4 kelas `md:flex`/`md:hidden` → `lg:flex`/`lg:hidden` di Header2.tsx | verify-768-post.py: nav desktop `False`, hamburger `True`, menu terbuka setelah klik; tanpa overflow horizontal |
| 768px: pricing stack 1 kolom, reference grid 3 kolom | P0 | grid pakai `lg:grid-cols-3` sehingga 768px jatuh ke 1 kolom; reference 768px memakai 3 kolom | `lg:grid-cols-3` → `md:grid-cols-3` di PricingSection.tsx | verify-768-post.py: heading kartu di y=7042 (sejajar), x=294/540 (3 kolom); screenshot verify-768-pricing.png |
| 1440px: tinggi halaman lokal sedikit lebih pendek (whitespace komposit di bawah footer) | P3 | padding/spacing vertikal sedikit lebih rapat | tidak diubah (di bawah ambang fatal) | — |
| 1440px: posisi catatan `* Sample data` dan alignment chip `TRY` bergeser | P3 | penyederhanaan layout header section | tidak diubah | — |
| 1440px: stempel `RETRACTION CAUGHT` menutup indikator `• 1/3`; frame animasi marquee beda offset | P2/P3 | posisi rotasi stempel & frame animasi saat capture | tidak diubah (dinamis, tidak fatal) | — |
| 390px: lokal justru memperbaiki clipping horizontal yang ada di reference (teks subjudul, kartu search, pill filter terpotong di reference) | — | reference punya overflow di 390px | dipertahankan (perbaikan, bukan regresi) | — |
| 768px pasca-fix: orphan `/ month` pecah baris, subjudul `Student Pro` menyempit 4 baris, tinggi kartu tidak rata | P2 | font harga besar untuk kolom 768px sempit — perilaku identik terlihat pada reference 768px (`Student / Pro` 2 baris, `/ month` terhimpit) | tidak diubah (sesuai reference) | — |

### Iterasi refinement (STEP 07)

Dua koreksi P0 di atas diterapkan, rebuild, screenshot ulang, dan dibandingkan lagi — kedua gap fatal tertutup. Sisa perbedaan yang tersisa adalah P2/P3 yang juga muncul di reference, atau bersifat dinamis (offset marquee).

## E. Functional QA

- `npx next build`: lulus — 15/15 halaman statis/dinamis dihasilkan, tidak ada error TypeScript. Diulang setelah fix P0: `✓ Compiled successfully`, `✓ Generating static pages (15/15)`.
- `npm run typecheck` (tsc --noEmit): lulus.
- Lint: lulus (tanpa temuan baru).
- Browser (Playwright, port 3111): navigasi `/landing` OK; tanpa overflow horizontal di 768px; mobile menu terbuka via klik hamburger (`menu open after click: True`); interaksi sebelumnya (search + filter, pilihan paper, FAQ accordion, toggle BM) terdokumentasi di local-screenshots/int-*.png.
- Konsol/browser: tidak diinspeksi ulang penuh di sesi ini (screenshot delegasi sebelumnya tanpa error visual); build bersih.

## F. Outstanding Issues

- Harga `Student Pro` / `Campus` = `[Price]` placeholder — sesuai reference (menunggu keputusan bisnis).
- Data sample fiksi (7 paper) — sesuai reference.
- Marquee & stempel hero: offset animasi beda saat capture — tidak dapat disamakan frame-exact tanpa video; dianggap non-fatal.
- Gap P2/P3 tersisa (whitespace vertikal, alignment catatan section 01, orphan `/ month` di 768px) didokumentasikan, tidak diperbaiki (ambang "fatal saja" per kontrak tugas; sebagian perilaku identik dengan reference).

## G. Modified Files

- src/components/landing/Header2.tsx — breakpoint header md→lg (fix P0 #1)
- src/components/landing/PricingSection.tsx — grid pricing lg→md (fix P0 #2)
- src/components/landing/ (baru): Hero.tsx, Marquee.tsx, DemoSection.tsx, MethodSection.tsx, RubricSection.tsx, FaqSection.tsx, PricingSection.tsx, Footer2.tsx, Reveal.tsx, bits.tsx, data.ts
- src/app/landing/page.tsx, src/app/layout.tsx, src/app/globals.css, src/components/Header.tsx, src/i18n/index.tsx, tailwind.config.ts (implementasi wave sebelumnya, sesuai git diff)
- docs/reconstruction/ (baru): component-map.md, local-screenshots/, comparison/, ref-*, visual-qa-report.md (file ini)
- scripts/reconstruction/ (baru, hasil relokasi dari scripts/tmp-*): capture screenshot, ekstraksi teks/FAQ/styles reference, komposit compare, verify-768*.py

## H. Final Status

COMPLETE — semua acceptance criteria yang tersisa pada gelombang ini terpenuhi: build lulus, gap fatal visual (2, keduanya 768px) ditemukan, diperbaiki, dan diverifikasi ulang dengan screenshot + probe DOM; sisa perbedaan P2/P3 terdokumentasikan di atas.
