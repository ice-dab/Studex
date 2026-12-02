# GOAL — ai-code-auditor — AI Code Audit Gate, Studex Wave 2

Review code (NOT build): local repos.
- Backend: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex-backend (branch feat/core-backend) — backend/app/*.py, esp. research.py, drafts.py, sources.py.
- Frontend: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex (branch ui/frontend-polish) — src/.

All Wave-2 code was AI-assisted (two agents). Audit for:
1. Hallucination-integrity: F07 summary claims bound to real topic_journal ids ([Jn] markers) — verify code actually drops/replaces unbindable markers ([unsourced]); F08 draft citations come only from paper_drafts.citations (credibility-filtered set), not free text. Binding enforceable-by-construction or by-filter? Any path where model output injects arbitrary citation ids/urls?
2. LLM prompt injection: user-controlled strings (profile field/department/topic, purpose) flow into ILMU prompts (localhost:20128/v1, model il/ilmu-glm-5.3-flash). Can a malicious topic string hijack output format, inject fake references, exfiltrate? Model output rendered in React — verify no dangerouslySetInnerHTML / proper escaping.
3. Robustness/honesty: graceful degradation (SS->OpenAlex fallback, ILMU failure -> 200 null, never 500), httpx timeouts, no canned/mock data in outputs (PRD demo-integrity).
4. AI-tells code quality: dead code, over-abstraction, duplicated logic, docstrings vs behavior, silently swallowed errors.

Verdict — write report to:
/Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/wave2-20261201/gate-ai-audit.md
containing EXACTLY these two literal lines (findings above them):
SECURITY_GATE: PASS|FAIL
GATE_EVIDENCE: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/wave2-20261201/gate-ai-audit.md
PASS = no HIGH/CRITICAL open. Findings: severity, file:line, issue, fix. Also line RUN_ID=studex-wave2-20261201.

Read-only. Do not modify code. Do not print secrets.
