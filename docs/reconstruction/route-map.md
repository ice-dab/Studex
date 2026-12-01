# Route Map — STEP 02
RUN_ID=274a6336-7503-428d-888c-d123909a1c0d

## Reference (studex-lab--1r5tktzr.preview.emergentagent.com)
Single page. Semua link → `#open-studex` (anchor kosong — placeholder, bukan route nyata).

| Route | Judul | Tujuan | Section |
|---|---|---|---|
| `/` (satu-satunya) | Studex — Credibility you can see | Landing marketing | hero, marquee, #demo, #method, #rubric, #pricing, #faq, footer |

Nav anchor: #demo #method #rubric #pricing #faq. CTA "Open Studex" → #open-studex (dead anchor di reference).

## Target (repo Studex) — pemetaan fungsional
Nav/CTA reference → route nyata di repo (tidak boleh dead):
- "Open Studex" → `/login` (gerbang masuk app; signup ada di `/signup`).
- "Start free" → `/signup`.
- "Choose Pro" → `/signup` (placeholder — belum ada billing).
- "Talk to us" → `mailto:` / link contact — placeholder, didokumentasikan.
- "Try the live demo ↓" → scroll ke `#demo` (anchor).
- Nav: Demo→#demo, Method→#method, Rubric→#rubric, Pricing→#pricing, FAQ→#faq.
- Lang toggle EN/BM: pakai `useLang` existing (i18n en/ms sudah ada).

Route `/landing` duplikat `/` — biarkan (`/` render LandingPage; reconstruct di `src/app/landing/page.tsx`).
