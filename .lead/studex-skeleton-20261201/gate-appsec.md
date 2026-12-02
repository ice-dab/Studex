RUN_ID=studex-skeleton-20261201
SECURITY_GATE: PASS

# AppSec Gate Report — Studex skeleton (Dec 1-2 milestone)
Reviewer: Application Security Engineer (Security division). Read-only review; no code modified, no commit, no push.
Checkout reviewed: ui/frontend-polish (05c9cb7). History covered: feat/core-backend, ui/frontend-polish, docs/planning-and-logs, origin/main (refs only).
PRD refs: docs/PRD.md §2.2 (Security/Privacy), §7 (keys via env vars, no committed secrets).

## Checklist results (all 7 checks)

1. NO real secrets in code or history — PASS.
   Evidence: `git grep -iE 'api[_-]?key|secret|token|password|DATABASE_URL|sk-...' $(git rev-list --all)` over all 6 commits (33f1ddc, 0e5e64d, fa310cf, bc433de, 6c622b1, 05c9cb7). Only hits: empty placeholders in `.env.example` (SEMANTIC_SCHOLAR_API_KEY=, OPENALEX_API_KEY=, ILMU_API_KEY=, DATABASE_URL=), PRD prose, i18n UI label "password", package-lock js-tokens package, QUESTIONABLE_TITLE_TOKENS constant. No real values. Untracked working-tree files are build artifacts only (.next/, tsconfig.tsbuildinfo, egg-info, .DS_Store, PNGs) — none staged.
2. .gitignore covers .env — PASS.
   `git check-ignore -v`: `.env` matched by `.gitignore:4:.env`; `.env.local`/`.env.production` matched by `.gitignore:5:.env.*`; `.env.example` NOT ignored (negation `!.env.example` works). No `.env` file exists in tree. Pattern order correct (negation after the broad rules).
3. No secret leakage into frontend bundle — PASS.
   Only NEXT_PUBLIC_ reference is `NEXT_PUBLIC_API_BASE_URL` in src/lib/api.ts:5 — a backend base URL, not a credential. No keys, tokens, or DATABASE_URL anywhere under /src. Backend env keys are never referenced in frontend code.
4. Input validation — PASS.
   POST /api/search: `SearchRequest.query: str = Field(min_length=1, max_length=500)` (backend/app/models.py:47) — 422 on empty (test_search_rejects_empty_query). POST /api/credibility: full Pydantic `Paper` model, typed fields, `CredibilityResult.score` ge=0/le=100. GET /api/export: `format` validated against md/pdf (400/501). No SQL, no subprocess, no eval/exec, no f-string-interpolated queries; backend has no DB driver yet (pyproject: fastapi, uvicorn, pydantic only — no hallucinated deps).
   LOW hardening notes (not gate blockers):
   - `Paper.year` / `citation_count` unbounded (year=1 yields huge age divisor; negative citation_count accepted). Cosmetic for a rubric; add `ge=1900, le=2100` / `ge=0` when wiring real APIs.
   - `assert c is not None` in backend/app/main.py export() disappears under `python -O`; replace with a real check when export leaves stub status.
5. CORS allow_origins=["*"] — flagged, ACCEPTABLE FOR SKELETON, must fix before demo/deploy.
   backend/app/main.py:14-19. Currently harmless: no auth, no cookies, no DB, sample data only. Becomes a real risk the moment any auth/session/credential exists (any origin can call authenticated endpoints cross-site). PRD §2.2 requires authenticated AI/export endpoints for the demo. Fix before 5 Dec live testing: read origins from env (e.g. `CORS_ORIGINS` split on comma, default to the Vercel domain), and drop `allow_methods=["*"]`/`allow_headers=["*"]` to the minimum set. The in-code `ponytail:` comment already tracks this debt.
6. F02 rubric determinism — PASS.
   backend/app/credibility.py: score_paper() is pure Python arithmetic over paper fields; no network, no AI call, no randomness. Narrative is a static f-string of score/flags. AI (ILMU) appears nowhere in backend code or deps. (Only nondeterminism across time: `date.today().year` in band calc — deterministic per date, acceptable.)
7. Secrets in logs / sample data / evidence files — PASS.
   No logging statements exist in backend. SAMPLE_PAPERS are fictional placeholders. `.lead/studex-skeleton-20261201/*` (evidence md, smoke_check.py, 3 PNGs) — grep and `strings` on PNGs found no keys, no postgres://, no tokens. Emails in evidence files are team members' public commit identities only.

## Findings list

- MEDIUM | backend/app/main.py:14-19 | CORS wildcard origins+methods+headers. Acceptable for local skeleton (no auth/data); REQUIRED fix before demo: restrict `allow_origins` to the deployed frontend origin(s) via env var, tighten methods/headers. PRD §2.2.
- MEDIUM | PRD §2.2 vs skeleton | Auth on AI/export endpoints not yet implemented (login/signup are UI stubs). Not a gate blocker at skeleton stage, but PRD requires it before live testing 5-6 Dec — track as an open security requirement, owner: Khalis (feat/core-backend).
- LOW | backend/app/models.py:33-36 | `year`/`citation_count` lack range bounds; add `Field(ge=...)` when real source data arrives.
- LOW | backend/app/main.py:119 | `assert` used for control flow in export(); lost under -O. Replace with explicit check.
- LOW | repo root | `backend/studex_backend.egg-info/` untracked and not in .gitignore (build artifact). Add to .gitignore to avoid accidental commit of packaging metadata.
- INFO | src/app/search/[id]/page.tsx | Detail page trusts JSON from localStorage (`JSON.parse` without validation) — client-side only, no security impact; swap for a real GET endpoint per the existing ponytail note.

## Verdict

SECURITY_GATE: PASS — no exploitable vulnerability, no secret exposure, deterministic rubric. Two MEDIUM items are forward-looking obligations (CORS lockdown, endpoint auth) that must land before the 5 Dec live-testing deploy per PRD §2.2; both are already tracked in code comments/PRD.
