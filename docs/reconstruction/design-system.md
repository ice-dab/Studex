# Design System — STEP 03
RUN_ID=274a6336-7503-428d-888c-d123909a1c0d
Sumber: computed styles reference (docs/reconstruction/ref-styles.json) + analisis screenshot.

## Warna
| Token | Nilai | Pakai |
|---|---|---|
| bg-paper | #FAFAF8 | body, section demo/faq, header |
| bg-paper-2 | #F4F3EF | marquee, method, pricing (alternating) |
| surface | #FFFFFF | semua kartu |
| ink | #1A1A1A | teks utama (bg footer juga #1A1A1A) |
| ink-soft | #4A4D4A | teks muted/meta |
| ink-mute | #686B66 | body muted (subtitle) |
| hairline | #E5E3DC | border-b section, border kartu |
| hairline-2 | #D3D0C7 | eyebrow border, metric border |
| accent (green) | #0F766E | CTA primary, logo, angka mono hijau, donut credible |
| green-ink | #127A52 | teks badge credible |
| green-bg | #ECF7F2 | bg badge credible |
| amber-ink | #B45309 | teks badge check |
| amber-bg | #FEF7EC | bg badge check |
| red-ink | #B91C1C | teks/alert retracted/flagged |
| red-bg | #FEF2F2 | bg alert retracted |
| stamp-red | crimson (#B91C1C dashed) | stamp hero |
| pro-card | #0F766E solid (hijau utama, sama accent) | kartu Student Pro |

## Tipografi
- Font: Inter (sans, body/tombol/FAQ), "Source Serif 4" (display: h1/h2/h3, judul paper, watermark), JetBrains Mono (eyebrow, label teknis, skor, weight, DOI, index, angka metric).
- H1: Source Serif 4, 104px/104px (lh 1.0), weight 500, letter-spacing -0.03em, warna ink; kata "see." italic + hijau.
- H2: 60px/60px w400. H3 (judul paper): 20px/28px w400 serif.
- Body: Inter 16px, ink; subtitle muted Inter ~16-17px; meta paper: Inter 14px #4A4D4A.
- Eyebrow: JetBrains Mono 12px uppercase tracking .14em #4A4D4A.
- Metric value: JetBrains Mono 24px/32px w600.
- Section eyebrow pattern: "01 —— LIVE INSTRUMENT" (mono, muted; nomor + em-dash ganda).
- Footer watermark: italic serif raksasa (~20vw), low contrast (#1E2220 on #1A1A1A).

## Layout
- Container max-w: 1320px (mx-auto), section padding horizontal ~16-32px (px-4 sm:px-6 lg:px-8).
- Header: fixed, h-[65px], z-50, bg paper, border-b hairline; nav center, lang+CTA kanan.
- Section: py-20 (80px) → sm:py-28 (112px); border-b hairline antar section; alternating bg paper/paper-2.
- Hero: 2-col grid (kiri ~45% copy, kanan kartu preview), pt-28..lg:pt-36.
- Marquee: border-y 1px #1A1A1A, bg paper-2, py-6 (24px).
- Demo: grid 2-col (list 58% / panel 42%) gap ~24px.
- Method: grid 4-col kartu + formula bar full width.
- Rubric: grid asimetris (karti besar ~58% / kanan 3 stack).
- Pricing: grid 3-col.
- FAQ: grid 2-col (35% heading / 65% accordion).
- Footer: CTA band 2-col, watermark, meta bar.
- Radius: kartu 12px (rounded-xl), tombol/eyebrow/pill 8px.
- Shadow: kartu hero `0 ? soft`; umumnya border 1px hairline + shadow sangat lembut.

## Efek visual
- `paper-grain`: tekstur noise/grid halus di hero (CSS background pattern).
- `ruled`: tekstur garis horizontal di section method (CSS repeating-linear-gradient).
- Marquee: `animation: 70s linear infinite marquee` translateX; hover pause; reduced-motion off.
- Stamp: rotate ~7deg, border dashed merah, uppercase mono, absolute overlap top-right kartu hero.
- Donut: SVG circle stroke-dasharray, track #E5E3DC-ish, arc warna tier.
- Progress bar signal: track abu terang, fill ink gelap (method) / warna tier (rubric), h ~4px.
- Scroll reveal: section/element fade-in saat masuk viewport (IntersectionObserver) — implement ringan.
- FAQ accordion: animasi height 0.2s ease-out.
- Transition umum: 200-300ms.

## Aset
- Logo: SVG book-doc putih dalam kotak rounded hijau — inline SVG (recreate).
- Icon: lucide-style stroke icons (search, chevron, shield-check, alert-triangle, alert-circle, info, file, arrow-up-right, arrow-down, x) — inline SVG stroke, tidak perlu library.
- Font: sudah tersedia via next/font (Inter, Source_Serif_4) + tambah JetBrains_Mono.
- Tidak ada gambar raster — semua CSS/SVG. Watermark footer = teks.

## Token Tailwind (implement)
Tambah ke tailwind.config.ts: colors paper2 #F4F3EF, inksoft #4A4D4A, inkmute #686B66, hairline #E5E3DC, hairline2 #D3D0C7, accent #0F766E (+hover #0B5D57), green/amber/red tier, fontFamily mono var(--font-jetbrains). Token lama dipertahankan (dipakai route app).
