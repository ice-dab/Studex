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
