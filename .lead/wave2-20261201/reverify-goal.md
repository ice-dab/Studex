# GOAL — appsec-engineer — Re-verify hardening fixes (same reviewer, closure check)

You previously reviewed Studex Wave 2 (report: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/wave2-20261201/gate-appsec.md, verdict PASS). The builder has now fixed the actionable MEDIUM findings + 1 bug. Per gate rules, the same reviewer re-verifies.

Verify in /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex-backend (branch feat/core-backend, commits 037c094..7501570 on top of 6987c4a):
- M-1: sessions PK now sha256(token), raw token never stored, lookup hashes incoming token (auth.py / db.py).
- M-3: ProfileRequest max_length bounds (research_topic 500, others 255), preferred_language validator.
- M-4: sessions expires_at (7 days) checked in user_for_token; POST /api/auth/logout revokes.
- M-5: ILMU prompt now system+user roles, topic capped ~200 chars (research.py).
- LOW-4: invalid purpose -> 422.
- Bug: IEEE vs APA formatters genuinely distinct (drafts.py), PATCH style-only re-renders references.
Backend server live at :8000 (read-only probes allowed; throwaway user verify.khalis.wave2@example.com exists — do not destroy data; do NOT print secrets).

Confirm each finding CLOSED or NOT CLOSED. Update the SAME report file gate-appsec.md: append section "## Re-verification (hardening)" listing per-finding status, then keep/refresh the two literal verdict lines at the end:
SECURITY_GATE: PASS|FAIL
GATE_EVIDENCE: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/wave2-20261201/gate-appsec.md
(PASS = no HIGH/CRITICAL open AND all previously-actionable MEDIUM verified closed.) Keep RUN_ID=studex-wave2-20261201 in the file.

Read-only; do not modify code.
