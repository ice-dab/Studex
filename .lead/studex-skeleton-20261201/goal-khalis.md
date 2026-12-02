GOAL: Build the Studex monorepo scaffolding + backend skeleton locally. NO git push, NO remote ops, NO deploy. LOCAL COMMITS ONLY on branch `feat/core-backend`, author: Teuku Khalis Alfaruq <aisdev9@gmail.com> (set per-commit via `git -c user.name=... -c user.email=... commit`).

Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex (a git repo already exists, current branch `docs/planning-and-logs`, has docs/PRD.md). Read docs/PRD.md sections 2-7 first.

YOU OWN THE FIRST COMMIT (shared scaffolding), so other branches (Harry, Matthew) can be created from it afterward. Branch strategy:
1. From current `docs/planning-and-logs`, create branch `feat/core-backend` (git switch -c feat/core-backend).
2. Commit 1 (scaffold, yours): package.json, tsconfig.json, tailwind config, postcss config, next.config, `/src/lib`, `/src/services`, `/backend` (pyproject), `.env.example`.
3. Commit 2+ (backend + api lib): FastAPI app, stub routes, tests.
Keep `main` and `chore/qa-and-deploy` untouched.

WHAT TO BUILD (boring minimal working code, hackathon deadline Dec 8):

A. Root frontend scaffolding (Next.js 14+ App Router, TypeScript, Tailwind CSS; shadcn/ui listed in deps but do NOT run its CLI — placeholder structure only):
- package.json (name studex, next ^14.x, react, react-dom, typescript, tailwindcss, autoprefixer, postcss, @types/*; minimal scripts: dev/build/start/lint/typecheck)
- tsconfig.json (strict, paths alias @/* -> ./src/*)
- tailwind.config.ts + postcss.config.js + basic ./src/app/globals.css (tailwind directives) — keep empty/minimal page shell so typecheck target exists
- next.config.mjs minimal
- src/lib/ (you own this): `api.ts` (typed fetch client for backend: health, search, credibility, export), `types.ts` (Paper, CredibilityResult, SearchResponse types matching backend Pydantic models)
- src/services/ (you own this): `search.ts`, `credibility.ts`, `export.ts` thin wrappers over src/lib/api.ts

B. Backend /backend (Python 3.11+, FastAPI, Pydantic v2):
- backend/pyproject.toml (project metadata + deps: fastapi, uvicorn, pydantic; dev: pytest, httpx)
- backend/app/main.py: FastAPI app, CORS enabled, routes:
  - GET /api/health -> {status:"ok"}
  - POST /api/search {query:str} -> stub results from 2-3 hardcoded sample papers, each with: id, title, authors[], year, citation_count, is_retracted, doi, source_url, credibility fields (rubric: citation_band, retracted, predatory_flags[], metadata_complete)
  - POST /api/credibility {paper fields} -> deterministic scoring implementing PRD F02 rubric: citation count bands relative to age (paper age vs citation thresholds), retraction flag, predatory checklist (has DOI/ISSN, journal/publisher present, common questionable-journal signs), metadata completeness; returns score + per-signal reasons + short narrative string
  - GET /api/export?format=md|pdf -> markdown generated from last search stored in a simple in-memory store (module-level state OK); format=md returns text/markdown; pdf = optional stub (can return 501 or simple text) — choose the boring one-liner
- backend/app/models.py: Pydantic models (Paper, SearchRequest, SearchResponse, CredibilityResult, etc.)
- backend/.env.example moved to ROOT .env.example (placeholders: SEMANTIC_SCHOLAR_API_KEY=, OPENALEX_API_KEY=, ILMU_API_KEY=, DATABASE_URL=) — NO real keys anywhere. Verify root .gitignore already excludes .env (it does: .env, .env.*, !.env.example).
- backend/tests/test_smoke.py: pytest + httpx/TestClient hitting /api/health, /api/search, /api/credibility, /api/export — assert 200 + expected fields present. Keep minimal.

C. Run locally and verify:
- cd backend && python3 -m venv .venv && .venv/bin/pip install -e ".[dev]" (or pip install fastapi uvicorn pydantic pytest httpx) then .venv/bin/pytest — all tests must pass; report pass count.
- Do NOT run npm install if slow (>~2 min); validate package.json instead (node -e "JSON.parse(require('fs').readFileSync('package.json'))"). If npm install IS fast, run npx tsc --noEmit and report result.

D. Write evidence file /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/studex-skeleton-20261201/evidence-khalis.md containing literal first line `RUN_ID=studex-skeleton-20261201` then: git log (branches + commit hashes + authors), pytest output, package.json validation or tsc output, file tree of what you created.

CONSTRAINTS:
- Everything English. Boring minimal code. YAGNI.
- No Redis, no pgvector, no external API calls, no real API keys.
- Frontend pages/components (Harry's scope) NOT yours: only minimal empty dir + globals.css + layout/page stub ONLY IF needed for tsc to pass; keep it 1-line level minimal. Do not create landing/dashboard UI.
- npm/node and python3 (3.14.4) available locally. If python 3.11+ venv fails, use system python3.
- Use unique backup names if you back anything up: /tmp/studex-khalis.<epoch>.orig
