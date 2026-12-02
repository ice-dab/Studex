GOAL: SECURITY GATE review of the Studex hackathon skeleton. Read-only review — do NOT modify code, do NOT commit, do NOT push. Produce a gate report.

Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex (local hackathon skeleton, no deploy, no push). Read docs/PRD.md sections 2.2 + 7 for security requirements.

Scope (all branches, current checkout = ui/frontend-polish):
- backend/app/main.py, backend/app/credibility.py, backend/app/models.py, backend/tests/test_smoke.py, backend/pyproject.toml
- src/lib/api.ts, src/lib/types.ts, src/services/*.ts, src/i18n/index.tsx, src/components/*.tsx, src/app/** (all pages)
- .env.example, .gitignore
- git history across branches: feat/core-backend, ui/frontend-polish, docs/planning-and-logs

Checks (PRD security requirements):
1. NO real API keys or secrets committed anywhere (history included: SEMANTIC_SCHOLAR_API_KEY, OPENALEX_API_KEY, ILMU_API_KEY, DATABASE_URL must only appear empty in .env.example).
2. .env excluded by .gitignore (verify pattern actually covers it).
3. Keys never bundled into frontend (no NEXT_PUBLIC_ leakage of secrets).
4. Input validation: Pydantic models cover /api/search and /api/credibility; no obvious injection surface (no SQL, no eval, no shell).
5. CORS allow_origins=["*"] — flagged: acceptable for skeleton? Recommend fix before demo per PRD.
6. F02 rubric determinism: no AI judgment in scoring path.
7. Any secrets in logs, sample data, or evidence files.

Gate report file: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/studex-skeleton-20261201/gate-appsec.md — FIRST LINE must be literal `RUN_ID=studex-skeleton-20261201`, then `SECURITY_GATE: PASS` or `SECURITY_GATE: FAIL` followed by findings list (severity, file, recommendation). This is the gate artifact consumed by the lead.
