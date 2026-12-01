# Component Map — STEP 04
RUN_ID=274a6336-7503-428d-888c-d123909a1c0d

## Mapping reference → target
| Reference | Target component | File |
|---|---|---|
| Header (fixed, nav, EN/BM, CTA) | `LandingHeader` (rebuild) | `src/components/landing/Header.tsx` |
| Hero (copy + metrics + preview card + stamp) | `Hero` + `HeroPreview` | `src/components/landing/Hero.tsx` |
| Marquee band | `Marquee` | `src/components/landing/Marquee.tsx` |
| #demo list + filter + rubric panel | `DemoSection` (client, state: filter + selected paper) | `src/components/landing/DemoSection.tsx` |
| #method 4 kartu + formula | `MethodSection` (server) | `src/components/landing/MethodSection.tsx` |
| #rubric panel besar + 3 kartu | `RubricSection` (server) | `src/components/landing/RubricSection.tsx` |
| #pricing 3 tier | `PricingSection` (server) | `src/components/landing/PricingSection.tsx` |
| #faq accordion | `FaqSection` (client: expand state) | `src/components/landing/FaqSection.tsx` |
| Footer (CTA band + watermark + meta) | `LandingFooter` | `src/components/landing/Footer.tsx` |
| Badge pill (Credible/Check/Flagged/Retracted/Predatory) | `TierBadge` | `src/components/landing/bits.tsx` |
| Donut score | `ScoreDonut` | `src/components/landing/bits.tsx` |
| Progress bar | `Bar` | `src/components/landing/bits.tsx` |
| Icon set | `Icon` (inline stroke SVG map) | `src/components/landing/bits.tsx` |
| Scroll reveal | `Reveal` (client wrapper, IntersectionObserver) | `src/components/landing/Reveal.tsx` |
| Data papers + rubric | `src/components/landing/data.ts` (sample fictional, dari reference) | — |

## Halaman
- `src/app/landing/page.tsx` — render semua section; `/` tetap render LandingPage (page.tsx existing tidak diubah).
- i18n: semua copy via `useLang` keys `l2.*` baru (EN + BM dari ref-text dumps). Section server pakai `t` via client? — konsisten: seluruh landing sudah "use client" sebelumnya; pertahankan client component tunggal per section, copy via `t()`.

## Interaktivitas
- DemoSection: filter pills (aria-pressed), klik kartu paper → panel rubric update (state), quick tag → set query visual.
- FaqSection: accordion aria-expanded + animasi grid-rows.
- Header: mobile menu overlay, lang toggle existing (`LangToggle` rebuild gaya reference), smooth scroll anchor.
- CTA: Open Studex → /login; Start free/Choose Pro → /signup; Talk to us → mailto placeholder; Try demo → #demo.
- Export .md: client-side download markdown dari data paper aktif (real behavior). Export .pdf: placeholder (toast/disabled? → tombol tetap ada, klik → alert placeholder documented).
- Marquee: CSS animation, hover pause, reduced-motion off.

## Batasan
- Search input demo: read-only visual (reference juga statis; placeholder string query).
- "3 / 3" indicator hero: statis.
- Donut kedua (rubric section 03): data statis 39.
