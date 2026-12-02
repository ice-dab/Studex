# GOAL — Harry (frontend) — Studex Wave 2 UI

Build ALL Wave-2 frontend in /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex (root, Next.js 14 App Router + TS + Tailwind) on branch ui/frontend-polish. Commits authored Harry <harry555gunawan@gmail.com>, LOCAL ONLY (no push, never touch main, never touch backend/ — backend lives in sibling worktree /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex-backend).

## API contract (authoritative, already built & running)
Read /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/wave2-20261201/api-contract.json — 15 endpoints, schemas included. Backend is RUNNING at http://localhost:8000 (verify first: curl http://localhost:8000/api/health). All /api/* except /api/health need Authorization: Bearer <token> from /api/auth/signup or /api/auth/login. If the server is down, tell lead; do not rebuild backend.

## Pages/features (per docs/PRD-v2.md §3 F05/F06/F07/F08 — read it)

F06 Onboarding questionnaire wizard:
- After signup/login, if GET /api/profile returns empty, route to /onboarding wizard: multi-step form — field, department, research topic, academic level, study year, preferred language of sources. POST /api/profile on finish -> redirect dashboard. Keyboard navigable, visible focus, labels tied to inputs, completable feel <= 3 min.
- EN default + BM toggle via existing i18n (src/i18n) — all wizard copy in both locales.

F05 Dashboard shell + history:
- Sidebar layout for all authenticated pages: Dashboard home, New Research, History, Settings. Keyboard navigable, touch targets >= 44px.
- Dashboard home: recent history max 5 items (GET /api/history?recent=true), each links to topic detail; "View all" -> /history.
- /history page: paginated (GET /api/history?page=N&size=...), page size selector 25/50/100 (persist selection in localStorage), total count, prev/next.
- Topic detail page: papers list with existing credibility badge, PRISMA stages, citation stats, link to draft.
- /settings: show/edit profile (PATCH via POST /api/profile — check contract), language toggle.

F07 New Research wizard:
- /research/new: purpose prompt (assignment, literature review, thesis chapter, presentation), suggested deliverables, then POST /api/research/start + POST /api/research/{id}/run with loading states (retrieval may take seconds; show progress, never blank screen).
- /research/[id] result page: PRISMA flow diagram with real counts per stage (identification, duplicates removed, screened, excluded w/ reasons, eligible, included — exact shape from contract), citation chart papers-per-year (simple bar chart, no new chart lib — render with CSS bars or inline SVG; chart carries a text alternative: table of same data), credibility-filtered set ranked by score, cross-journal summary with per-claim source attribution (render [Jn] markers as links to the journal entries).

F08 Paper editor:
- /research/[id]/draft or /drafts/[id]: "Generate Draft" button -> POST /api/research/{id}/draft; editor section-by-section (7 sections), each AI sentence's citation anchor shown inline; edit text -> PATCH /api/drafts/{id}; style toggle IEEE/APA (PATCH style) re-renders references.

## Design direction (mandatory)
Calm academic-modern: warm neutral base #FAFAF8, primary deep teal #0F766E, credibility semantic colors green #15803D / amber #B45309 / red #B91C1C (reuse existing CredibilityBadge colors), Inter for UI + Source Serif 4 for paper titles (next/font/google, no new deps), radius 8px, single-layer shadows only, contrast >= 4.5:1, touch >= 44px, mobile-first from 360px, min 16px base font. NO gradients, NO glassmorphism, NO emoji, no decorative icons beyond functional ones. Charts have text alternatives (WCAG 2.1 AA).

## Definition of done (evidence)
1. tsc --noEmit clean (exact output).
2. `npm run build` OR dev-server smoke: app boots, all new routes render. Prefer `next build` only if it doesn't clash with a running dev server; otherwise use a separate dist dir: NEXT_DIST_DIR=.next-harry (per project convention) and add it to .gitignore.
3. Real screenshots saved to .lead/wave2-20261201/: mobile 360px + desktop 1280px for: onboarding wizard, dashboard home, history page (pagination visible), research result (PRISMA + chart), paper editor. Use a real backend flow: signup a test user via UI, complete questionnaire, run one research (backend live at :8000; if live retrieval is slow/rate-limited that's OK — show whatever real state results), generate draft.
4. evidence-harry.md in same dir with literal line RUN_ID=studex-wave2-20261201: what was built, route list, tsc output, screenshot list, i18n coverage (EN+BM strings for every new page), git log of new commits (sha, author, subject).

## Constraints
- No new npm deps beyond next/font usage (built into Next). No chart library. No UI kit additions.
- Commits: conventional English prefixes, authored Harry <harry555gunawan@gmail.com> per-commit only (git -c user.name="Harry" -c user.email=harry555gunawan@gmail.com commit ...), never change global config. No artificial commits. No push.
- Never hardcode API keys. Frontend only needs NEXT_PUBLIC_API_BASE (default http://localhost:8000) — add placeholder to .env.example if you introduce it.
- Keep existing pages (landing, login, signup, search) working; wire login/signup to the real /api/auth endpoints and route to onboarding/dashboard per flow.

## Backup rule (mandatory)
Before modifying any existing file, back it up: /tmp/harry-wave2.<epoch>.<filename>.orig. Do NOT write to backup files belonging to other tasks.

Report per tunedintech-core: HASIL / BUKTI / GAGAL / RISIKO / BUTUH KEPUTUSAN.
