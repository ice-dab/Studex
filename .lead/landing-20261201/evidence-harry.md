# Evidence — Landing Redesign (Harry)

RUN_ID=studex-landing-20261201

Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex
Branch: ui/frontend-polish
Author: Harry <harry555gunawan@gmail.com>

## Commits

- 0db57b2 feat(landing): redesign public landing page per Wave 2 brief
  (7 files changed, 499 insertions)
  Files: src/app/page.tsx, src/components/LandingHeader.tsx (new),
  src/components/DemoCard.tsx (new), src/components/Header.tsx (hide on /),
  src/i18n/index.tsx (landing.* EN/BM strings), tailwind.config.ts (landing tokens),
  scripts/tmp-landing-shots.py (screenshot/QA script)

## Scope compliance

- ONLY landing files touched + i18n additions + tailwind token additions.
  No /app pages, auth, api client, backend changes.
  Note: brief's "move app pages under /app/*" is NOT in this task's scope
  (task text says CTA links /app; implemented as CTA -> /login, existing app entry).
- No new npm deps. No gradients, no glassmorphism, no emoji.
- Demo card fully static (mock data, zero API calls on landing).

## Verification

- npx tsc --noEmit → exit 0
- npx next build (npm run build) → ✓ Compiled successfully, 12/12 static pages,
  all routes 200 via next start (verified: / 200, /login 200, /signup 200)
- Filter pills functional (Playwright): Credible→1 row, Check venue→1 row,
  Flagged→1 row, All→3 rows
- Language toggle functional: BM h1 renders "Penyelidikan yang anda percayai",
  EN restores
- Touch targets: 0 elements below 44px (desktop + 360px mobile, checked
  programmatically via bounding_box)
- Contrast (WCAG, computed programmatically): teal/bg 5.85, teal/white 6.16,
  ink/bg 16.83, body/bg 7.25, muted/white 4.80, credible badge 5.61,
  check badge 5.04, retracted badge 5.92, white/teal 6.16 — all ≥ 4.5:1
- Single header on / (app Header hidden via pathname check, verified: 1 header)
- No raw i18n keys rendered (checked "landing." leak in body text)

## Screenshots

- .lead/landing-20261201/screens/landing-360.png
- .lead/landing-20261201/screens/landing-768.png
- .lead/landing-20261201/screens/landing-1280.png
- .lead/landing-20261201/screens/landing-1280-bm.png (BM locale)
- .lead/landing-20261201/screens/hero-1280.png (viewport-only hero)

## QA iterations (vision_analyze findings → fixes)

1. Double header on / → Header.tsx returns null when pathname === "/"
2. Subtitle invisible: text-body/text-muted classes missing (Tailwind "base"
   color collided with text-base font utility) → added body/muted tokens,
   used text-[16px] on landing; verified computed color rgb(87,83,78)
3. Search placeholder clipped 3 lines at 360px → whitespace-nowrap + ellipsis
   + short landing.demoQuery
4. Rubric dots low contrast → replaced with real badge pills
5. Footer alignment mismatch mobile → centered
6. landing.disclaimer key leaked literally after i18n edit → restored EN entry
7. EN/BM toggle buttons < 44px → h-11 min-w-[44px]
8. Logo link < 44px → min-h-[44px]
9. Grammar disclaimer → "once you run your first research"

Remaining (intentional, per brief spec): filter pill label "Flagged" vs
result badge "Retracted" — brief specifies pills All/Credible/Check venue/Flagged
and badges Credible/Check venue/Retracted, so the mismatch is by spec.

## Run date

2026-12-01

---

# Verification — Desktop Horizontal Whitespace Optimization

RUN_ID=studex-landing-width-20261201

Commit: fdf5b8c feat(landing): widen desktop container to max-w-6xl with readable
text measures (12 files changed, 172 insertions)

## Changes

- Container main/header/footer: max-w-3xl (768px) → max-w-6xl (1152px),
  px-4 sm:px-6 lg:px-8 (src/app/page.tsx:39,103; src/components/LandingHeader.tsx:59)
- Hero h1/subtitle keep readable measure (max-w-[560px] / max-w-[540px], untouched)
- Rubric list + FAQ list capped max-w-[720px]; rubric dd max-w-prose (65ch)
- Demo card + how-it-works 3-col grid use full wide container (per brief req 2)
- Commit also includes pending landing token refinements (teal #0F6E5D,
  landing-ink #141413, focus-visible) from prior redesign run — landing scope only
- No new npm deps. Tokens, badge/pill styling classes untouched.

## Programmatic width checks (Playwright, scripts/tmp-landing-width-shots.py,
width-report.json)

Viewport | overflow | container | hero measure | step text | targets <44px
   360   |   0px    |   360px   |    296px     |   296px   |      0
   768   |   0px    |   768px   |    540px     |   540px   |      0
  1366   |   0px    |  1152px   |    540px     |   540px   |      0
  1440   |   0px    |  1152px   |    540px     |   540px   |      0
  1920   |   0px    |  1152px   |    540px     |   540px   |      0

- Container: 1152px at all 3 laptop widths → gutters 107px / 144px / 384px
  symmetric; no per-viewport layout reflow between 1366–1920 (identical
  measured metrics, only centering changes).
- Text measure unchanged at all widths (540px ≈ 67ch) — no stretched lines.

## Verification

- npx tsc --noEmit → exit 0
- npm run build → ✓ Compiled successfully, 12/12 static pages, exit 0
- Server check: GET / → 200 (next start -p 4187)

## Screenshots (new)

- .lead/landing-20261201/screens/landing-1366.png
- .lead/landing-20261201/screens/landing-1440.png
- .lead/landing-20261201/screens/landing-1920.png
- .lead/landing-20261201/screens/landing-360.png (re-shot, unchanged behavior)
- .lead/landing-20261201/screens/landing-768.png (re-shot, unchanged behavior)

## QA iterations (vision_analyze findings → fixes)

1. Rubric cards hollow at 1152px (1-line text, >550px blank) → capped
   max-w-[720px]
2. FAQ hairline dividers stretched full container while text capped 640px
   (long empty rule tails) → capped dl max-w-[720px], now matches rubric width
3. Re-audit 1440px: balanced, no hollow boxes, no giant gaps, no stretched
   text, "ship-ready" (blockers: none)
4. 360px audit: no overflow, no clipped text, no broken elements
   (vision's "34-36px pill" estimate contradicted by measured bounding boxes:
   0 interactive elements under 44px)

## Run date

2026-12-01

