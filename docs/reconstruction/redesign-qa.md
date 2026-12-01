# Redesign QA — Landing Studex (wave final)

RUN_ID=7d949fa4-ce62-4c3a-85b8-bf50ff528807

Tanggal: 2026-12-01. Scope: landing `/landing` (redesign A–J + SEO), implementasi commit `4a50c2e..8016001` + fix QA wave ini.

## Build

`npx next build` — lulus (Compiled successfully, semua route prerender/dynamic OK, `/landing` static 139 B, First Load JS 110 kB).
`npm run typecheck` (tsc --noEmit) — lulus.
`npm run lint` — tidak dijalankan sampai selesai: konfigurasi ESLint belum pernah di-setup di repo (prompt interaktif next lint), kondisi pre-existing, bukan regresi wave ini.

## Screenshot (re-capture dengan scroll per-section agar Reveal ter-trigger)

`docs/reconstruction/redesign-shots/landing-{1440,768,390}.png` (Playwright, Chromium, `next start` port 3111, viewport 1440/768/390, full-page setelah scroll bertahap bottom-up untuk memicu IntersectionObserver).

## Overflow horizontal (evaluate `scrollWidth - clientWidth`)

| Viewport | Overflow px | Catatan |
|---|---|---|
| 1440 | 0 | elemen terlebar = track marquee (dalam parent `overflow-hidden`, bukan page overflow) |
| 768  | 0 | idem |
| 390  | 0 | idem |

## Fix yang dilakukan wave ini (ditemukan saat QA visual)

- **Duplikasi nomor section**: urutan eyebrow sebelumnya `00,01,02,05(How it works),03,04,05(FAQ)` — `05` dobel, `03` melompat. Fix: renumber jadi `00..06` berurutan — ProblemSection.tsx (05→03), RubricSection.tsx (03→04), PricingSection.tsx (04→05), FaqSection.tsx (05→06), Header2.tsx nav idx (04/05/05 → 04/05/06 + entry `#rubric` 04). Terkonfirmasi di source (grep) dan di screenshot 1440 hasil re-capture.
- Nav desktop kini konsisten dengan nomor section (masuk `Rubric` anchor `#rubric`).

## Definition of Done — checklist

- [x] **Coherent identity** — editorial serif + mono eyebrow + warm off-white + green/red accents konsisten hero→footer (vision QA 1440/768/390).
- [x] **Value clear** — H1 `Credibility you can see.` + `see.` italic hijau; 4 sinyal dijelaskan hero, method, rubric.
- [x] **Sections consistent** — setelah fix renumber: `00..06` berurutan, tanpa duplikat (verified screenshot).
- [x] **Responsive** — overflow 0px di 390/768/1440; hamburger di 768/390; CTA demo + pricing stack vertikal di mobile; filter pills wrap rapi.
- [x] **Mock tidak misleading** — disclaimer `* Illustrative mockup — sample records, not real papers or a live backend` (section 01, posisi kanan), `* Prices below are placeholders until launch` (section 05), footer `Demo papers on this page are fictional samples`.
- [x] **CTA berfungsi** — `Open Studex ↗` dan nav anchor (#problem/#demo/#method/#how/#rubric/#pricing/#faq) ada di semua viewport; `Try the live demo ↓` anchor ke #demo.
- [x] **Animasi accessible** — Reveal via IntersectionObserver ter-trigger penuh pada scroll normal (bukti: re-capture setelah scroll, semua section visible); tanpa motion destruktif.
- [x] **Build lulus** — next build + tsc OK.
- [x] **No out-of-scope** — hanya file landing yang disentuh (5 file kecil di `src/components/landing/`) + shots + report ini.

## Fix tipografi/posisi yang dikonfirmasi terlihat (dari wave sebelumnya)

- H1 ringan (font-normal serif, tracking negatif) + `see.` hijau italic — terlihat di 3 viewport.
- Marquee memakai label serif italic — terlihat.
- Panel rubrik ber-border jelas (section 01 inspector + section 04 rubric panel) — terlihat.
- TRY chips — sebenarnya di **kiri** (di bawah filter pills), konsisten dengan arah baca; disclaimer demo di **kanan** (copy kolom kanan) — terlihat di 1440.

## Gap tersisa (tidak blocking, catatan untuk wave berikut)

1. `[Price] / month` masih placeholder di Student Pro & Campus — disengaja (belum launching), sudah ada disclaimer.
2. Kartu pricing 3-kolom sempit di 768 (teks wrap 4 baris) — layout tetap rapi, tapi bisa ditimbang stack di breakpoint tablet.
3. Badge tier tidak selalu konsisten antar-section (`Retracted`/`Predatory` di kartu vs `Flagged` di marquee/legend) — per keputusan copy berikutnya.
4. Stamp `RETRACTION CAUGHT` hero sangat mepet indikator `• 3 / 3` di 390 — masih dalam batas, tidak menutupi teks.
5. `npm run lint` belum bisa jalan non-interaktif (setup ESLint belum ada di repo).
