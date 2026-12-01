# Reference Inventory — STEP 02
RUN_ID=274a6336-7503-428d-888c-d123909a1c0d

Reference: https://studex-lab--1r5tktzr.preview.emergentagent.com

## Halaman yang dapat diakses
Tidak ada route lain: SEMUA link (`Open Studex`, `Start free`, `Choose Pro`, `Talk to us`) menuju anchor `#open-studex` (single-page landing). Nav: `Demo`, `Method`, `Rubric`, `Pricing`, `FAQ` — semua anchor `#demo #method #rubric #pricing #faq`.
→ 1 halaman, 7 section + header + footer.

## Struktur halaman (urutan)
1. `header` — fixed top, z-50, h-65px, bg #FAFAF8, border-b #E5E3DC. Logo hijau (rounded-square + book icon) + "Studex". Nav center. Kanan: lang toggle EN/BM + CTA solid hijau "Open Studex ↗" (bg rgb(15,118,110), h-44/48, radius 8px, Inter 600).
2. `#top` hero — `paper-grain` texture, pt-28..144px pb-16..96px. 2 kolom:
   - Kiri: eyebrow pill (border #D3D0C7, bg white, JetBrains Mono 12px uppercase tracking .14em, green dot); H1 serif Source Serif 4, 104px/104px w500 ls -3.12px "Credibility / you can / see." (italic, hijau); body Inter 16px #1A1A1A; CTA row: primary solid #0F766E-ish rgb(15,118,110) 44px, secondary outlined 1px #1A1A1A; metric strip 3 kolom border-top #D3D0C7, nilai JetBrains Mono 24px/32px 600.
   - Kanan: search preview card (white, border, radius 12px, shadow, padding 20px), header mono "STUDEX / SEARCH" + "3 / 3" green dot, search input "microplastics blood-brain barrier", 3 mini card hasil (Credible 91 hijau, Check 68 amber, Retracted 20 crimson w/ alert box), stamp "RETRACTION CAUGHT" tilted ~7deg border dashed merah overlap top-right.
3. Marquee — full-width, border-y 1px #1A1A1A, bg #F4F3EF, py-6. Alternating pill badge + serif italic label: Credible pill + "Citation band", Check pill + "Retraction status", Flagged solid crimson pill + "Predatory checklist". `marquee-track` animation 70s linear infinite, pause on hover, off under prefers-reduced-motion.
4. `#demo` — bg #FAFAF8, py-20..28, border-b. Eyebrow mono "01 —— LIVE INSTRUMENT". H2 serif 60px "Run a search. Watch the badges." Search input + filter pills (All 7, Credible 3, Check 2, Flagged 2) + quick tags (microplastics, antiviral, learning, LLM). 2 kolom: list 7 paper card (klik→rubric) + panel rubric kanan (donut ring score, "CREDIBILITY SCORE" mono, pill badge, info paper mono, alert box retraction, "SIGNAL RUBRIC" 4 baris signal: weight mono + skor + progress bar 4px + rationale, footer Export .md / Export .pdf).
5. `#method` — bg #F4F3EF `ruled` texture, eyebrow "02 —— HOW THE SCORE WORKS", H2 "Four signals. One number you can audit.", sub. Grid 4 kartu (01-04, weight % kanan mono hijau, judul, body, progress bar). Kartu formula bawah: "Score = Σ (signal × weight)" + note merah "Confirmed retraction → Flagged, whatever the total." + 3 kotak threshold (80–100 Credible pill hijau, 50–79 Check pill amber, 0–49 Flagged pill solid merah).
6. `#rubric` — eyebrow "03 —— PAPER DETAIL", H2 "An instrument panel, not a chat bubble." + deskripsi kanan. Kiri kartu rubric besar (DOI mono, "LIVE", donut 39, Predatory pill, 2×2 grid signal dengan ⓘ), kanan 3 kartu: "Every number explains itself", "Polite when unsure" (dashed box doi:10.0000/unresolved), "Exports stay quiet" (pill .md .pdf).
7. `#pricing` — bg #F4F3EF, eyebrow "04 —— STUDENT PRICING", H2 "Priced for a student budget.", note mono "* Prices below are placeholders until launch." 3 kartu: Student (Free, 4 ✓, btn "Start free ↗" outlined), Student Pro (bg solid hijau, pill "MOST CHOSEN", 5 ✓ putih, btn "Choose Pro ↗" putih), Campus ([Price], 4 ✓, btn "Talk to us ↗" outlined).
8. `#faq` — eyebrow "05 —— QUESTIONS", H2 "Asked by students, answered plainly." 2 kolom: heading kiri, accordion kanan 5 item (index mono 01-05, chevron, animated accordion up 0.2s). Q1 expanded.
9. `footer` — bg #1A1A1A. CTA band "Cite with confidence." serif putih + copy + tombol putih. Watermark italic serif raksasa "Studex" low-contrast. Meta bar: logo + tagline 2 baris, lang toggle, "© 2026 Studex. All rights reserved. Demo papers on this page are fictional samples."

## Data konten (dipakai apa adanya — fictional samples dari reference)
Papers (judul · tahun · venue · sitasi · tier · skor): Few-Shot Hallucination… 412 Credible 96; Microplastic… Murine 178 Credible 91; Rapid Antiviral X-17 2021 620 Retracted 20 (aktif default); Neuroplasticity Ultrasound 14 Check 68; Social Media Exam 9 Check 70; Subliminal Binaural 2022 39 Predatory 39; Room-Temperature Coherence 88 Credible 94.
Rubric X-17: authors "P. D. Laurent, M. B. Dupont", venue "International Journal of Emerging Medical Protocols", DOI 10.0000/sample.ijemp.2021.100412, signals: Citation band 25% w→36 "High count, but most recent citations refute it"; Retraction 30% w→0 "Confirmed retraction notice attached to the DOI"; Predatory checklist 25% w→40 "Review completed in under 72 hours"; Metadata 20% w→12 "Primary data withheld on request". Alert: "Retracted by the publisher: patient records could not be verified during an integrity audit." + "A confirmed retraction overrides the total. This paper is Flagged regardless of other signals."
Rubric section-03 paper: Subliminal Cognitive Enhancement…, "Global Research Review of Mind Sciences · 2022 · 39 citations", DOI 10.0000/SAMPLE.GRRMS.2022.091, skor 39 Predatory; signals 35/70/15/28 (rationales: "Citations come mostly from the same author group" / "No retraction, but no integrity policy published" / "Fails 6 of 8 predatory checklist items" / "No data repository or analysis script").

## Responsive
- 390px: header → burger (menu overlay: daftar 5 item serif + index mono kanan, lang toggle + CTA, hairline divider tiap item, panel ~45vh). Hero stack 1 kolom. Metric strip jadi baris horizontal (3 kolom tetap, ada clipping di reference). Demo: list 7 card lalu rubric panel di bawah. Method 1 kolom. Pricing 1 kolom. Footer stack. Reference sendiri punya horizontal overflow di 390px (clipping) — reproduksi layout stack-nya, JANGAN reproduksi bug overflow-nya.
- 768/1280: grid turun (4→2 kolom, dsb.), pattern Tailwind standar.

## Interaksi teramati
- Header link hover: underline/opacity (screenshot int-header-hover.png).
- FAQ accordion: klik → expand dgn animasi (int-faq-open.png).
- Lang toggle EN→BM: teks berubah (int-lang-bm.png) — ada i18n BM di reference.
- Demo list: klik paper card → rubric panel kanan berubah (state aktif, border merah utk retracted).
- Filter pills demo: klik → filter list (aria-pressed).
- Marquee: infinite scroll, pause hover.
- Scroll: section mount saat masuk viewport (IntersectionObserver) — reveal animation.
- Stamp hero: rotated, dashed border.
- Donut: SVG ring w/ stroke-dasharray progress.

## Screenshot tersimpan
docs/reconstruction/reference-screenshots/: home-{1440x900,1280x800,768x1024,390x844}-{full,hero}.png, home-1440-full.png, home-1440-full-mounted.png, int-{header-hover,faq-open,lang-bm,mobile-menu}.png
