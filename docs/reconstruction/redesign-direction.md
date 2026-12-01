# Redesign Direction — Landing Studex (SaaS marketing premium)

RUN_ID=20f3ed69-0545-46f8-8c06-f4a50b13dee3

Basis: master prompt redesign (composer-paste 2026-12-01) + QA gap rekonstruksi + struktur section A-J.
Prinsip: EVOLVE komponen existing (`src/components/landing/`), bukan rebuild. Tanpa dependensi baru.

## 1. Audit singkat (Step 1-2)

Kekuatan (dipertahankan):
- Arsitektur komponen bersih: Header2, Hero, Marquee, DemoSection, MethodSection, RubricSection, PricingSection, FaqSection, Footer2, Reveal, bits, data.
- Identitas "instrumen lab akademik": serif display + mono label + hairline border, paper-grain, ruled paper, marquee ticker — non-generic, sesuai arah "premium SaaS akademik".
- i18n EN/BM lengkap, Reveal memakai IntersectionObserver + motion-reduce, FAQ accordion a11y benar.

Gap (diperbaiki):
1. Tipografi hero: H1 `font-medium` + tracking -0.02/-0.03em terlalu tebal/lebar vs reference yang lebih ringan/rapat → turunkan ke `font-normal`, tracking lebih rapat.
2. Aksen H1: kata "see." memakai `text-accent` (teal #0F766E), harus HIJAU (tier-green #127A52) sesuai QA.
3. Marquee: `py-8` terlalu pendek + label serif kecil → tinggikan (`py-12`) + label serif lebih besar (text-3xl).
4. Demo section: panel rubrik tanpa container ber-border di sisi kanan → bungkus kolom kanan dalam border; disclaimer sample-data pindah ke kanan bawah deskripsi; filter pills kiri + label TRY kanan (justify-between).
5. Klaim "live": eyebrow "Live instrument", "flags ... live", pill "Live" + `animate-pulse` di RubricSection, stamp "Retraction caught" → netralkan jadi "illustrative mockup / sample data" (aturan NO fabricated claims). Ganti `animate-pulse` (juga animasi kontinu tanpa purpose).
6. Section D (Problem/Solution) dan F (How-it-works) tidak ada sebagai section sendiri; MethodSection = "how the score works" (bukan user journey).
7. SEO: hanya title default, tanpa description/OG.
8. Pricing "Most chosen" + featured card → OK bukan testimoni; dipertahankan.

## 2. Design direction (Step 3)

- Visual: lanjut identitas "instrument panel akademik" — off-white paper, hairline borders, serif/mono pairing. Premium = whitespace, hierarchy, restraint. TANPA gradient/glow template.
- Tipografi (token eksplisit, bukan ad-hoc):
  - H1 hero: serif `font-normal`, `leading-[1.02]`, tracking `-0.03em`, clamp 44→96px.
  - H2 section: serif `font-normal` 36→60px (sudah benar, dipertahankan).
  - Label mono uppercase `tracking-[0.14em]` (Eyebrow, sudah ada).
- Warna: aksen hijau untuk H1 = `tier-green #127A52` (kontras di atas #FAFAF8 ≈ 5.1:1, AA). CTA tetap `accent` teal (#0F766E, kontras 4.8:1 pada teks putih — AA).
- Spacing: section `py-20 sm:py-28` dipertahankan; container `max-w-[1320px]`.
- Komponen: reuse bits.tsx (Icon, TierBadge, ScoreDonut, Bar, Eyebrow, BtnPrimary/Outline, LangToggle2).
- Struktur section A-J hasil redesign:
  A Header2 (nav sticky/fixed, CTA /login) — existing
  B Hero (H1 + sub + CTA + preview "illustrative mockup") — existing + fix
  C Marquee (taller, serif label besar) — existing + fix
  D ProblemSection (BARU): problem/solution split 2 kolom — konten marketing tanpa klaim palsu
  E DemoSection (product preview, sample data) — existing + fix layout header/panel
  F MethodSection (features/how score works) — existing
  G HowItWorks (BARU): 3 langkah user journey (search → read rubric → cite/export)
  H RubricSection (benefits "why trust the rubric") — existing + de-"live"-kan
  I PricingSection, FaqSection — existing
  J Footer2 (final CTA + footer) — existing
- SEO: tambah `metadata` di `src/app/landing/page.tsx` (description, OG, canonical) — page jadi server component wrapper (landing content tetap client via komponen). Layout root tetap.
- A11y: kontras ≥4.5:1 (inksoft #4A4D4A di atas #FAFAF8 = 8.3:1 ✓, white/70 footer = cek → gunakan white/75+), semantic HTML (section/h2/nav/footer), skip link sudah ada.

## 3. Rencana implementasi (Step 4) — commit per step

1. commit 1: fix tipografi hero + aksen hijau "see." + marquee lebih tinggi/label besar.
2. commit 2: fix DemoSection (header row: pills kiri + TRY kanan; disclaimer ke kanan bawah deskripsi; panel rubrik container border) + netralkan klaim live (eyebrow, demoSub, stamp, pill Live, animate-pulse) di Hero/Demo/Rubric + i18n EN/BM.
3. commit 3: section D ProblemSection + section G HowItWorks (komponen baru kecil, reuse bits) + i18n + navigasi update (#problem, #how).
4. commit 4: SEO metadata landing page.
5. commit 5: validation — build, screenshot 1440/768/390 → docs/reconstruction/redesign-shots/, cek overflow + kontras, laporan.
