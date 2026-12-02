GOAL: AI-code-audit of the Studex hackathon skeleton (all code was written by AI agents). Read-only — do NOT modify code, do NOT commit. Produce an audit report.

Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex (local only). Read docs/PRD.md first (sections 2-7).

Audit these AI-written files for correctness + AI-typical defects:
- backend: app/main.py, app/credibility.py, app/models.py, tests/test_smoke.py — check rubric logic matches PRD F02 (citation bands by age, retraction, predatory checklist, metadata completeness; deterministic), smoke tests actually assert fields, no hallucinated imports/deps.
- frontend: src/lib/{api.ts,types.ts}, src/services/*.ts, src/i18n/index.tsx, src/components/*, src/app pages — check API contract consistency with backend Pydantic models (field names, types), no invented endpoints, loading/error states actually reachable, i18n keys used correctly.
- TypeScript types vs Pydantic models: field-by-field comparison, flag mismatches.

Specifically look for: hallucinated function signatures, dead code, wrong status-code assumptions, silent exception swallowing, claims in comments not matching code.

Report file: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/studex-skeleton-20261201/gate-ai-audit.md — FIRST LINE literal `RUN_ID=studex-skeleton-20261201`, then `AI_AUDIT: PASS` or `AI_AUDIT: FAIL`, findings list (severity, file:line, issue, fix suggestion). Read-only review; the lead applies fixes via the builders if needed.
