CONTEXT for Studex skeleton build (RUN_ID studex-skeleton-20261201, milestone Dec 1-2).

Source of truth: /Users/kahlisalfaruq/Documents/project_tunedintech.com/Studex/docs/PRD.md — READ IT FIRST (v1, English; sections 2-7 = spec).

Key PRD facts:
- Stack: Next.js + TS + Tailwind + shadcn/ui frontend at repo ROOT (/src/app, /src/components, /src/lib); FastAPI backend in /backend; plain Postgres JSONB (no pgvector, no Redis); in-memory TTL cache.
- PRD F02 rubric (deterministic, no AI judging): 1) citation count bands relative to paper age, 2) retraction status, 3) predatory journal checklist (DOI/ISSN presence, publisher/journal name, questionable-journal signs), 4) reference/metadata completeness. Output = score + per-signal reasons + short narrative.
- F03 export: single template — research title, date, source list + scores, summary; markdown file download, PDF optional.
- Team ownership (PRD section 11): Khalis -> feat/core-backend (/src/app/api/**, /src/lib/**, /src/services/**, backend, ILMU integration, credibility logic); Harry -> ui/frontend-polish (/src/components/**, /src/app pages, /public/**, globals.css, i18n); Matthew -> docs/planning-and-logs (README.md, /docs/**); Presley -> chore/qa-and-deploy (untouched now).
- Language policy: all English. Hackathon deadline Dec 8 2026. Prefer boring minimal working code.
- .gitignore at repo root already excludes .env, .env.*, !.env.example, node_modules/, __pycache__/, venv/, .next/, dist/, build/, .DS_Store, *.tmp.
- Repo current state: branch docs/planning-and-logs, clean tree, 2 commits (PRD + contributions log). main exists on origin only; keep untouched.

Rules: NO git push, NO remote operations, NO deploy. Local commits only. Never type or invent real API keys. Backup rule: unique timestamped backup names like /tmp/studex-khalis.<epoch>.orig.
