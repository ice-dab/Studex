# GOAL — Khalis (backend) — Studex Wave 2

Build ALL Wave-2 backend features in /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/backend on branch feat/core-backend, commits authored as Khalis <aisdev9@gmail.com>, LOCAL ONLY (no push, never touch main).

## Features (per docs/PRD-v2.md, authoritative — read it fully first)

F06+F05 data layer:
- Tables per PRD §6: users, profiles (1:1), research_topics, topic_journals (prisma_stage, credibility_rubric JSONB), prisma_stages, citation_stats, paper_drafts. Use SQLite via SQLAlchemy (JSON columns) for local dev; DATABASE_URL from env if present else sqlite file. Keep it simple — no migrations framework, create_all on startup is fine.
- POST /api/auth/signup, POST /api/auth/login (email+password, passlib or hashlib pbkdf2 — no new heavy deps; token = signed session id, stored server-side in-memory or DB table).
- Simple session auth middleware: /api/health stays public; all other /api/* endpoints require Authorization: Bearer <token> -> 401 otherwise. (This closes the "missing auth" finding from wave 1.)
- POST /api/profile (save questionnaire answers: field, department, research_topic, level, study_year, preferred_language), GET /api/profile.
- History CRUD: GET /api/history?recent=true (max 5) and GET /api/history?page=N&size=25|50|100 (validate size in {25,50,100}, default 25) -> items + total + page info. GET /api/topics/{id} (papers + prisma stages + stats + draft).

F01b guided intake:
- POST /api/intake: composes Semantic Scholar + OpenAlex queries deterministically from profile (field keywords + topic terms + level synonyms). NO manual query input. Fetch both sources in parallel (httpx), dedup by DOI/title, apply credibility rubric (existing app/credibility.py), return papers + derived_query + sources used. Semantic Scholar failure falls back to OpenAlex — never 500. Keys from env (SEMANTIC_SCHOLAR_API_KEY, OPENALEX_API_KEY); absent keys -> degrade gracefully (skip source or use keyless OpenAlex which works without a key). In-memory TTL cache ~15 min.

F07 research suite:
- POST /api/research/start (creates research_topic, returns id + purpose options).
- POST /api/research/{id}/run: runs guided intake, computes PRISMA stages from the retrieved set (identified -> duplicates removed -> screened (relevance vs profile tokens) -> eligible (credibility threshold) -> included), stores topic_journals + prisma_stages + citation_stats (papers per year), returns full result.
- GET /api/research/{id}/prisma, GET /api/research/{id}/citations (papers/year histogram), GET /api/research/{id}/summary: cross-journal summarization via ILMU model il/ilmu-glm-5.3 through OpenAI-compatible endpoint http://localhost:20128/v1/chat/completions, model "il/ilmu-glm-5.3-flash" for speed, API key from env ILMU_API_KEY. IMPORTANT honesty rule: prompt the model to attribute each claim to a source paper, and in code bind every returned claim marker to a real topic_journal id from the credibility-passed set; claims that cannot be bound are dropped or marked [unsourced] — never fabricate citations. ILMU call failure -> graceful 200 with summary=null + reason, never 500.

F08 paper drafts:
- paper_drafts table (topic_id unique, style, sections JSONB, citations JSONB array of topic_journal ids).
- POST /api/research/{id}/draft: generates 7-section scaffold (abstract, introduction, related_work, methodology, results, discussion, references). methodology embeds actual PRISMA counts verbatim from prisma_stages; results embeds citation_stats; references formatted from topic_journals metadata. Related-work/discussion sentences cite [n] where n indexes ONLY the credibility-filtered set (citations come from paper_drafts.citations, not free text — hallucinated refs structurally impossible).
- PATCH /api/drafts/{id}: edit section text, switch style IEEE|APA. GET /api/drafts/{id}.
- IEEE and APA reference formatters as pure functions.

## Tests (real, minimal)
- pytest per new endpoint: happy path + 1 edge (e.g. invalid size -> 422/400, unauth -> 401, non-existent topic -> 404). Existing 8 tests must keep passing.
- External calls (Semantic Scholar/OpenAlex/ILMU) in tests: mock/monkeypatch — tests must pass offline. Plus mark one optional live test (skipped unless env STUDX_LIVE=1).
- Smoke script scripts/smoke_wave2.py: boots app, walks F06 (signup+profile) -> F05 (history) -> F07 (research run with mocked or live sources) -> F08 (draft), asserts each step, prints PASS/FAIL summary. It must actually run.

## Constraints
- No new runtime deps beyond: sqlalchemy, httpx, pydantic (already there). If passlib unavailable use hashlib.pbkdf2_hmac + secrets — stdlib, zero new deps. Prefer zero new deps if possible.
- Update root .env.example with new vars (placeholders only): ILMU_API_KEY, ILMU_BASE_URL, SEMANTIC_SCHOLAR_API_KEY, OPENALEX_API_KEY, DATABASE_URL, CORS_ORIGINS.
- CORS: replace allow_origins=["*"] with CORS_ORIGINS env (default http://localhost:3000).
- Commits: conventional English prefixes, authored Khalis <aisdev9@gmail.com> (use GIT_AUTHOR_* + GIT_COMMITTER_* env or per-commit -c user.name/email; do NOT change global git config). No artificial commits. Do NOT touch main. No push.
- Never hardcode keys. No secrets in commits.

## Evidence to return (write files under /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/wave2-20261201/)
1. evidence-khalis.md — with literal line RUN_ID=studex-wave2-20261201: what was built, endpoint list, pytest output (exact pass/fail counts), smoke script output, git log of new commits (sha, author, subject).
2. contract JSON for the frontend: list every new endpoint with method, path, request schema, response schema, auth requirement. Save as /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/wave2-20261201/api-contract.json.
3. Screenshot not needed (backend).

## Backup rule (mandatory)
Before modifying any existing file, back it up first with a unique name: /tmp/khalis-wave2.<epoch>.<filename>.orig (epoch = time in seconds). Do NOT write to backup files belonging to other tasks.
