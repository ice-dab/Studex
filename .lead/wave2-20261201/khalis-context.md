Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex. Current branch checkout: ui/frontend-polish (DO NOT commit UI stuff; switch to feat/core-backend via `git worktree add ../Studex-backend feat/core-backend` or git checkout feat/core-backend — repo is clean enough; untracked files .lead/, docs/PRD-v2.md, next-env.d.ts, tsconfig.tsbuildinfo, backend/studex_backend.egg-info must NOT be committed by you).

Existing backend (backend/app/main.py): FastAPI with /api/health, /api/search, /api/credibility, /api/export using hardcoded SAMPLE_PAPERS (skeleton). credibility.py has score_paper rubric — reuse it. models.py has Paper, SearchRequest etc. — extend, don't break. Tests: backend/tests/test_smoke.py, 8 passing, run via `cd backend && python3 -m pytest`.

Wave-1 skeletons exist on branches: feat/core-backend (bc433de), ui/frontend-polish (dfe24f9, includes backend commit). docs/planning-and-logs has PRD v1+v2. Authoritative spec: docs/PRD-v2.md (untracked in worktree — read at /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/docs/PRD-v2.md).

Stack frozen: FastAPI /backend, Postgres JSONB in prod (NO pgvector, no Redis) — for local dev SQLite via SQLAlchemy JSON columns is acceptable per lead decision; DATABASE_URL env overrides. In-memory TTL cache.

ILMU LLM via 9Router: OpenAI-compatible http://localhost:20128/v1 (verified up, models available: il/ilmu-glm-5.3, il/ilmu-glm-5.3-flash, il/bge-m3). API key already in env as CUSTOM_PROVIDER_9ROUTER_KEY in lead's shell, but YOUR shell must read ILMU_API_KEY from .env or env — for local testing you may source the value from env CUSTOM_PROVIDER_9ROUTER_KEY if present; never hardcode. 9Router is reachable at localhost:20128.

Env key names to use in code: ILMU_API_KEY, ILMU_BASE_URL (default http://localhost:20128/v1), SEMANTIC_SCHOLAR_API_KEY, OPENALEX_API_KEY, DATABASE_URL, CORS_ORIGINS.

Backend endpoints must be reachable from Next.js dev server on localhost:3000 (CORS_ORIGINS default http://localhost:3000).

Working agreement: you own backend/ and backend commits only. Harry (frontend) will build UI against your api-contract.json — keep it exact. Do not modify src/ or docs/.

git identity for your commits: name "Khalis", email aisdev9@gmail.com — only for commits you author in this repo, never change global config.

Report per tunedintech-core: HASIL / BUKTI / GAGAL / RISIKO / BUTUH KEPUTUSAN.
