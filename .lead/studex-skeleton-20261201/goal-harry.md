GOAL: Build the Studex FRONTEND skeleton pages locally on branch `ui/frontend-polish`. NO git push, NO remote ops, NO deploy. LOCAL COMMITS ONLY, author: Harry Gunawan <harry555gunawan@gmail.com> (per-commit `git -c user.name="Harry Gunawan" -c user.email=harry555gunawan@gmail.com commit`).

Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex. Read docs/PRD.md first (sections 2-7).

Branch: from current `feat/core-backend` HEAD (bc433de) create `git switch -c ui/frontend-polish`. The scaffold already exists: package.json, tsconfig, tailwind, src/lib/{api.ts,types.ts}, src/services/*, src/app/{layout.tsx,page.tsx,globals.css} (1-line stubs). node_modules is installed; `npx tsc --noEmit` currently passes.

YOU OWN: /src/components/**, /src/app pages, /public/**, globals.css, i18n stub. Do NOT touch /backend, /src/lib, /src/services, /docs (other people's scope).

BUILD (boring minimal, do NOT over-polish UI — you own polish later in the week):
1. i18n stub: src/lib is NOT yours, so put i18n at /src/i18n/ or src/components/i18n/ — choose /src/i18n/index.ts: simple dict `const dict = { en: {...}, ms: {...} }` + `t(lang, key)` function + a small React context/hook `useLang()` storing lang in localStorage. Keep ~15 keys max (nav, search, loading, error, export buttons, tool names). No library.
2. Pages (App Router, English default + ms toggle):
   - / (landing): hero one-liner + CTA to /login, language toggle in header.
   - /login and /signup: placeholder forms (email+password fields, submit does nothing or shows "not implemented" note).
   - /dashboard: tool cards — "Journal Search" and "Credibility Check" (link to /search), coming-soon card for transcription (F04, cut-able).
   - /search: search input -> calls src/services search wrapper (POST /api/search) -> results list stub (title, authors, year, citations, credibility signal badge) -> loading state + error state (friendly message, retry button).
   - /search/[id] or /results/[id]: detail stub — paper fields + credibility signal display (score, citation band, retracted warning, predatory flags, metadata completeness) + Export PDF / Export Markdown buttons wired to the export service endpoint stub (GET /api/export?format=md|pdf, download the md response).
3. Loading + error states required (use React Suspense or simple useState; boring choice). Tailwind classes only, shadcn/ui listed in deps but do NOT run its CLI — plain buttons/inputs are fine.
4. Verify: `npx tsc --noEmit` must pass from repo root. Do NOT run `next build`.
5. Commit all your work as Harry on `ui/frontend-polish` (one or two commits, sensible messages, English).
6. Evidence file: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/studex-skeleton-20261201/evidence-harry.md, first line literal `RUN_ID=studex-skeleton-20261201`, then: git log (hash + author), tsc output, file list of what you created/modified.

CONSTRAINTS: everything English (BM only as toggle content). No new npm deps beyond what's installed. No real API keys. Backup rule: unique timestamped names /tmp/studex-harry.<epoch>.orig. Backend runs on http://localhost:8000 (BASE_URL already handled in src/lib/api.ts).
