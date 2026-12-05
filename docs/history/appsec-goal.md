# [archived] appsec-goal.md — Studex Wave 2 goal brief

Diarsipkan dari root repo 2026-12-06 (RUN_ID=dc-20261206-owl). Brief delegasi wave 2; gate reports ada di .lead/wave2-20261201/.

# GOAL — appsec-engineer — Security Gate, Studex Wave 2

Review code (NOT build): local repo, two worktrees.
- Backend: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex-backend (branch feat/core-backend) — files: backend/app/*.py (main.py, db.py, auth.py, sources.py, research.py, drafts.py, credibility.py, models.py), backend/tests/, backend/scripts/smoke_wave2.py, .env.example, backend/.env (DO NOT print secrets from it).
- Frontend: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex (branch ui/frontend-polish) — src/ (app, components, i18n, lib, services), .env.local (no secrets, just URL).

Scope of review:
1. Wave-1 findings closed? (a) CORS allow_origins=["*"] replaced with CORS_ORIGINS env (default localhost:3000) — verify in code; (b) auth: all /api/* except /api/health require Bearer token — verify middleware coverage, check for accidentally public endpoints (check OpenAPI/each route).
2. NEW code security review: PBKDF2 params + salt handling (auth.py), session token generation/storage/comparison (timing-safe? plaintext in DB?), SQL injection (SQLAlchemy usage — parameterized?), input validation (email/password/size bounds, pagination bounds, id format), authorization on every resource route (cross-user access to topics/drafts/history — verify 404/403 for other users' ids), SSRF in sources fetchers (URL construction), secrets handling (env only, never logged, .env gitignored — check git log for committed secrets: git log -p --all | grep -i 'key\|token\|password' sanity), error handling leaks (stack traces/500 with internals), rate limiting absence (note severity for hackathon), logging of personal data (PRD privacy: no personal data in logs), CORS allow_credentials, headers (basic), frontend token storage (localStorage — note XSS risk severity for hackathon context).
3. ILMU LLM calls: prompt construction with user data (topic strings) — injection risk acceptable? Output binding integrity (claims bound to topic_journal ids — verify unbindable markers dropped).

Verdict format — write report to:
/Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/wave2-20261201/gate-appsec.md
containing EXACTLY these two literal lines (plus full findings above them):
SECURITY_GATE: PASS|FAIL
GATE_EVIDENCE: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/wave2-20261201/gate-appsec.md
PASS = no HIGH/CRITICAL open. FAIL = any HIGH/CRITICAL. List each finding: severity (CRITICAL/HIGH/MEDIUM/LOW), file:line, issue, recommended fix. MEDIUM+ must include concrete fix suggestions (wave rule: fix MEDIUM+ before done).
Also include line RUN_ID=studex-wave2-20261201.

Do NOT modify any code. Read-only review + report. Backend server may be running at :8000 — you may probe it read-only (curl), do not destroy data. There is test user lead.e2e@example.com / Password123! (a throwaway).
