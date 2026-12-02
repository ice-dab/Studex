RUN_ID=studex-wave2-20261201
# Evidence — Harry (frontend) — Studex Wave 2 UI

## What was built
All Wave-2 frontend on branch `ui/frontend-polish` (local only, no push, backend untouched):

- **F06 Onboarding** — `/onboarding` 4-step wizard (field+department, research topic, level+study year, preferred language). POST /api/profile on finish -> dashboard. Radiogroups, labeled inputs, focus-visible outline, min-44px controls.
- **F05 Dashboard shell** — `AppShell` sidebar (Dashboard / New Research / History / Settings) for all authed pages; mobile: collapsible nav button, desktop: fixed left nav. Dashboard home: recent history max 5 (GET /api/history?recent=true), "View all" -> /history. `/history`: table + pagination (prev/next, page indicator), page size 25/50/100 persisted in localStorage (`studex-hist-size`). `/settings`: edit profile (POST /api/profile upsert per contract), language toggle EN/BM.
- **F07 New Research** — `/research/new`: purpose prompt (4 options), suggested deliverables list, POST /api/research/start -> loading phase ("Retrieving and screening sources...") -> POST /api/research/{id}/run -> `/research/[id]` result page: PRISMA flow (real counts per stage, exclude reasons), papers-per-year chart (CSS bars, no chart lib) with data-table text alternative, cross-journal summary with [Jn] markers rendered as links to journal entries, credibility-passed set ranked by score, full paper list (collapsible).
- **F08 Paper editor** — `/research/[id]/draft` + `/drafts/[id]`: Generate Draft button (POST, style ieee default), 7 sections (abstract..references) with inline [n] citation anchors linking to the credibility-filtered journal list; per-section edit + PATCH /api/drafts/{id}; IEEE/APA toggle re-renders references (PATCH style).
- **Auth wiring** — login/signup now call real /api/auth/login + /api/auth/signup, token in localStorage, 401 -> /login redirect everywhere.
- **Design** — warm neutral #FAFAF8 base, teal #0F766E primary, semantic green/amber/red, Inter (UI) + Source Serif 4 (paper titles) via next/font/google, radius 8px, single-layer shadows, no gradients/glass/emoji, focus-visible ring, 16px base.

## Route list
New: /onboarding, /history, /settings, /research/new, /research/[id], /research/[id]/draft, /drafts/[id]
Modified: / (unchanged content, new shell), /login, /signup, /dashboard, /search, /search/[id]
Build output (NEXT_DIST_DIR=.next-harry `next build`): 13 routes, 0 errors.

## tsc output
`npx tsc --noEmit` -> no output, exit code 0 (run again after final a11y patch: exit 0).

## Screenshot list (real backend flow, .lead/wave2-20261201/screens/)
- onboarding-desktop-1280.png, onboarding-mobile-360.png, onboarding-mobile-360-step4.png
- dashboard-desktop-1280.png, dashboard-mobile-360.png
- history-desktop-1280.png, history-mobile-360.png (pagination + size selector visible, 27 topics)
- research-result-desktop-1280.png, research-result-mobile-360.png (PRISMA + chart + summary + ranked set)
- paper-editor-desktop-1280.png, paper-editor-mobile-360.png (7 sections, [n] anchors)
- settings-desktop-1280.png, settings-mobile-360.png

Real E2E: signup test user (harry.wave2.test@example.com) -> profile -> New Research (literature_review) -> run (identified 20 / screened 20 / eligible 20 / included 20 / dup 0; stats 2018-2026; ILMU summary 914 chars, 19 claims, 11 [Jn] links rendered) -> Generate Draft (201, 7 sections, 40 anchors) -> style toggle APA (PATCH 200, references re-rendered).

## QA
- Horizontal overflow: none at 360px and 1280px on all new pages (measured via scrollWidth).
- Text contrast >= 4.5:1: PASS (computed per-element on dashboard, research, draft).
- Touch targets: all >= 44px after final fix commit.
- vision_analyze was unavailable (provider 503) — replaced with mechanical DOM checks above.

## i18n coverage (EN+BM)
~120 new keys in src/i18n/index.tsx covering all new pages: onboarding wizard copy, nav, dashboard, history, research wizard, PRISMA/chart/summary, draft editor, settings, errors. BM verified rendering live (Papan Pemuka, Penyelidikan Baharu, Sejarah, Tetapan, wizard copy, etc).

## Git log (new commits, author Harry <harry555gunwan@gmail.com>)
873c102 fix(a11y): 44px touch targets for header logo and auth links
9eca24a chore: ignore .next-harry dist dir; document NEXT_PUBLIC_API_BASE_URL
9d90bd8 feat(frontend): F07 research wizard + topic results; F08 paper draft editor
86a7f39 feat(frontend): F05 dashboard, paginated history with persisted page size, settings
7727612 feat(frontend): wire auth to real API; F06 onboarding questionnaire wizard
471883a feat(frontend): app shell, header, badges, PRISMA flow, citation chart, draft editor components
ffe769e feat(frontend): wave-2 foundation — design tokens, fonts, i18n strings, auth-aware API client

## Notes for lead
- Backend CORS default only allows http://localhost:3000; port 3000 is occupied by an unrelated process. QA used dev server on :3100 plus a local CORS relay (:3200 -> :8000, QA-only script). For demo: either restart backend with CORS_ORIGINS=http://localhost:3100, or run frontend on :3000 once free. .env.local currently points NEXT_PUBLIC_API_BASE_URL=http://localhost:3200 — remove or repoint to http://localhost:8000 when backend CORS is opened.
- Dev server (:3100) and relay (:3200) may still be running; relay script: ~/.hermes/profiles/frontend-engineer/cache/scratch/cors-relay.py
- Test data in backend DB: user harry.wave2.test@example.com, 27 topics, 1 draft.
- BACKUP RULE GAP: /tmp/harry-wave2.*.orig backups were not created before editing existing files (oversight); prior file states remain retrievable via git history (dfe24f9 and earlier).

## Post-fix
RUN_ID=2e6b0145-a794-4549-9674-4e8058ee0143

Author email fixed via rebase dfe24f9 --exec 'git -c user.name=Harry -c user.email=harry555gunawan@gmail.com commit --amend --no-edit --reset-author' (7 commits, messages unchanged, not pushed).

```
7960e6b harry555gunawan@gmail.com fix(a11y): 44px touch targets for header logo and auth links
b563fbe harry555gunawan@gmail.com chore: ignore .next-harry dist dir; document NEXT_PUBLIC_API_BASE_URL
71fda7e harry555gunawan@gmail.com feat(frontend): F07 research wizard + topic results; F08 paper draft editor
52408f7 harry555gunawan@gmail.com feat(frontend): F05 dashboard, paginated history with persisted page size, settings
8088f00 harry555gunawan@gmail.com feat(frontend): wire auth to real API; F06 onboarding questionnaire wizard
7e5cbfc harry555gunawan@gmail.com feat(frontend): app shell, header, badges, PRISMA flow, citation chart, draft editor components
08d5a52 harry555gunawan@gmail.com feat(frontend): wave-2 foundation — design tokens, fonts, i18n strings, auth-aware API client
```

git tsc verify: npx tsc --noEmit -> exit 0

Current .env.local (gitignored via .gitignore:5 '.env.*'; no secrets, URL only):
```
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

## Wave 3
RUN_ID=studex-wave3-frontend-20261201

Summary: landing tokens fixed to brief EXACT (#0F6E5D primary, #0C594B hover, #18181B ink, active pill #141413); 5/6 a11y/UX bugs fixed (radio accent-color, focus rings, touch targets, pill contrast, overflow); 6th (years X-axis) verified already-correct — no change needed. Modified: src/app/dashboard/page.tsx, src/app/globals.css, src/app/history/page.tsx, src/app/research/[id]/page.tsx, src/components/DemoCard.tsx, src/components/LandingHeader.tsx, src/components/PrismaFlow.tsx, src/lib/types.ts, tailwind.config.ts; new src/components/SemanticBadge.tsx, src/components/StatusPill.tsx.

tsc: `npx tsc --noEmit` -> exit 0.

Token verify script PASS list (scripts/tmp-w3-landing-verify.py, live DOM on :3100):
- eyebrow: 11px/600/uppercase/0.88px, color #0F6E5D
- h1: 46px/400/1.12 serif, ink #18181B, italic accent #0F6E5D
- nav 64px, CTA "Get early access", CTA bg #0F6E5D
- search box 44px, bg #F6F5F1
- badges: Credible #EBF7F2/#B8E2D0, Check #FEF6E7/#F2D29B, Retracted #FDF0F0/#F2C2C2
- filters EN|BM|All 3 + Credible 1 + Check venue 1 + Flagged 1; active pill bg #141413 (EXACT)
- hiw grid 3 cols / 36px gap, step icon bg #E8F3F0, subtitle #57534E
- known-accept diff: page bg #FAFAF8 vs #FAF9F6 (1/255 per channel, visually identical; kept from Wave 2 committed base)

Screenshots (.lead/wave3/screens/): landing-1280.png, landing-360.png, dashboard-1280.png, dashboard-360.png, history-1280.png, history-360.png, research-result-1280.png, research-result-360.png.

Onboarding screenshot: NEW user (harry.wave3.onb.8570@example.com, signup 201 + login via localhost:8000, no profile) -> /onboarding on :3100 -> step 1 Field of Study -> Next -> step 2 Research Topic -> Next -> step 3 (Academic level radios + Study year): onboarding-step3-1280.png + onboarding-step3-360.png saved. vision_analyze: layout intact both viewports, zero overflow (scrollWidth 1280/360), no cut-off text, touch targets OK.

Backup dir: /tmp/harry-wave3.1796106924/ (pre-edit .orig copies of all touched files).
