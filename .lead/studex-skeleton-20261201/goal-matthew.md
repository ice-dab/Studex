GOAL: Write the Studex README.md quickstart on branch `docs/planning-and-logs`. NO git push, NO remote ops. LOCAL COMMIT ONLY, author: Jonathan Matthew Ferdinand <ftan2106@gmail.com> (per-commit `git -c user.name="Jonathan Matthew Ferdinand" -c user.email=ftan2106@gmail.com commit`).

Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex. Read docs/PRD.md first.

Branch: you are already on `docs/planning-and-logs` (keep it). NOTE: teammates are concurrently working on OTHER branches (feat/core-backend, ui/frontend-polish) in the same repo. Do NOT switch branches, do NOT touch files outside README.md and /docs/**. Commit only README.md.

WRITE README.md (repo root, English, concise, hackathon context):
- Project one-liner (from PRD: Studex — AI research platform for students; credibility-first)
- Status line: hackathon skeleton, Milestone Dec 1-2
- Quickstart: frontend (npm install, npm run dev -> http://localhost:3000) + backend (cd backend, python3 -m venv .venv, .venv/bin/pip install -e ".[dev]", .venv/bin/uvicorn app.main:app --reload -> http://localhost:8000, docs at /docs) + copy .env.example to .env and fill keys later
- Repo layout summary (root = Next.js /src, /backend = FastAPI, /docs = PRD + logs, .lead = internal build evidence)
- API endpoints table: GET /api/health, POST /api/search, POST /api/credibility, GET /api/export?format=md|pdf
- Branch ownership table (PRD section 11: Khalis feat/core-backend, Harry ui/frontend-polish, Matthew docs/planning-and-logs, Presley chore/qa-and-deploy)
- Team + hackathon deadline (8 Dec 2026 12:00 MYT)

FACTS you may rely on (verified): backend pytest 8/8 passed; tsc --noEmit passed; stub endpoints return 3 sample papers; PDF export is a 501 stub, markdown export works.

Evidence file: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/studex-skeleton-20261201/evidence-matthew.md, first line literal `RUN_ID=studex-skeleton-20261201`, then git log hash + author + the committed README.md path. Backup rule: unique timestamped names /tmp/studex-matthew.<epoch>.orig. Everything English.
