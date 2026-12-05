# [archived] aiaudit-goal.md — Studex Wave 2 goal brief

Diarsipkan dari root repo 2026-12-06 (RUN_ID=dc-20261206-owl). Brief delegasi wave 2; gate reports ada di .lead/wave2-20261201/.

# GOAL — ai-code-auditor — AI Code Audit Gate, Studex Wave 2

Review code (NOT build): local repos.
- Backend: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex-backend (branch feat/core-backend) — backend/app/*.py, esp. research.py, drafts.py, sources.py.
- Frontend: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex (branch ui/frontend-polish) — src/.

All Wave-2 code was AI-assisted (two agents). Audit for:
1. Hallucination-integrity: F07 summary claims are bound to real topic_journal ids ([Jn] markers) — verify code actually drops/replaces unbindable markers ([unsourced]); F08 draft citations come only from paper_drafts.citations (credibility-filtered set), not free text. Is the binding enforceable-by-construction or by-filter? Any path where model output injects arbitrary citation ids or urls?
2. LLM prompt injection: user-controlled strings (profile field/department/topic, purpose) flow into ILMU prompts (localhost:20128/v1, model il/ilmu-glm-5.3-flash). Can a malicious topic string hijack the summary/sections output format, inject fake references, or exfiltrate data? Model output then rendered in React (dangerouslySetInnerHTML? verify none / proper escaping).
3. Robustness/honesty: graceful degradation (SS->OpenAlex fallback, ILMU failure -> 200 null, never 500), timeouts on httpx calls, no canned/mock data in outputs (PRD demo-integrity).
4. Code quality AI-tells: dead code, over-abstraction, duplicated logic, incorrect docstrings vs behavior, error paths silently swallowed.

Verdict format — write report to:
/Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/wave2-20261201/gate-ai-audit.md
containing EXACTLY these two literal lines (plus full findings above them):
SECURITY_GATE: PASS|FAIL
GATE_EVIDENCE: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/wave2-20261201/gate-ai-audit.md
PASS = no HIGH/CRITICAL open. List findings with severity, file:line, issue, fix. Also include line RUN_ID=studex-wave2-20261201.

Read-only. Do not modify code. Do not print secrets.
