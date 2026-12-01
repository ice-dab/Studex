# PRD — Studex

RUN_ID=studex-prd-20261201

| Field | Value |
|---|---|
| Product | Studex — AI Research Platform for Students |
| One-liner | AI Research That Solved Most Student Problem |
| Event | ILMUcode Jom Bina Hackathon |
| Team | TATAU NAMA BUATAPA (4 people) |
| Build window | 1–8 December 2026 |
| Deadline | 8 December 2026, 12:00 MYT |
| Real user | "DIA" (PIC: Harry Gunawan) |
| Milestone | Live testing 5–6 Dec · Demo video 7 Dec · Submit 8 Dec 12:00 |
| PRD version | v1 (rewritten from team draft, 1 December 2026) |

## 1. Overview

### 1.1 Problem
Students spend a long time finding relevant and **credible** journals. They often cannot assess whether a source is worth citing: citation count, retraction status, and journal reputation are not visible at a glance. Turning research results into ready-to-use summaries is also still manual.

### 1.2 Solution
Studex is an Elicit-style AI research platform for students: search journals via Semantic Scholar/OpenAlex, assess credibility with an objective rubric, summarize with AI, and export results to PDF/Markdown.

### 1.3 Target users
- Primary: undergraduate/graduate students working on assignments, reports, or theses.
- Real testing user: "DIA", one student who will be guided through live testing on 5–6 Dec.

### 1.4 Measured outcomes
See Section 8 (Success Metrics). Hackathon success criteria: the real user completes the core tasks, is satisfied, and the demo video is ready before the deadline.

## 2. Requirements

### 2.1 Functional requirements
| ID | Feature | Priority | Summary |
|---|---|---|---|
| F01 | Journal Search | Must | Journal search via Semantic Scholar + OpenAlex |
| F02 | Credibility Check (rubric) | Must | Credibility assessment based on an objective rubric |
| F03 | Export PDF/Markdown | Must | Export research results to PDF and .md |
| F04 | Audio/video transcription | Should (cut-able) | Transcribe audio/video material into text |

### 2.2 Non-functional requirements
- **Performance**: journal search response ≤ 5 seconds (p95); AI result generation ≤ 30 seconds; PDF export ≤ 10 seconds.
- **Availability**: uptime sufficient for the demo window 1–8 Dec; deploy before live testing on 5 Dec.
- **Security**: ILMU/Semantic Scholar/OpenAlex API keys only in server environment variables (never bundled in the frontend); AI & export endpoints authenticated.
- **Privacy**: real user data ("DIA") for internal testing only; not shared; no personal data printed to logs.
- **Cache**: simple in-memory cache (TTL ~15 minutes) for search/external API responses. No Redis.
- **Reliability**: a failed call to one source API (e.g. Semantic Scholar timeout) must fall back to OpenAlex, not return a 500 error.
- **Usability**: the core flow (search → assess → export) can be completed by a new user without special onboarding.
- **Responsiveness**: UI usable on laptop and tablet; primary focus is desktop.

## 3. Core Features

### F01 — Journal Search (Must)
**Description**: the user enters a research query; the system searches journals/papers from Semantic Scholar and OpenAlex, displaying a list of results (title, authors, year, citations, DOI link).

**Scope limits**:
- Single search bar, free-form query; max 20 results per page.
- Combine the two sources with simple deduplication (match by DOI/title).
- Minimal filters: year range, sort by relevance/citations.
- Not included: save-to-library, new-paper alerts, advanced boolean queries.

**Done criteria**: the query "machine learning in education" returns ≥10 relevant results in ≤5 seconds; empty results/no internet show a clear error message, not a blank screen.

### F02 — Credibility Check — Rubric (Must)
**Description**: each paper is assessed using an objective rubric, displayed as an easy-to-read score/signal:
1. Citation count (with bands: low/medium/high relative to the paper's age).
2. Retraction status (present or not, from source metadata).
3. Predatory journal checklist (publicly checkable indicators: journal name, publisher, presence of DOI/ISSN, common questionable-journal signs) — **NOT** an AI/fake-journal detector.
4. Reference completeness (journal/author/DOI metadata complete or not).

**Scope limits**:
- Output = signal summary + rubric score + short narrative (may be AI-generated from objective data).
- Rubric is deterministic; AI only summarizes, does not judge.
- Not included: AI-writing detection, ML-based fake-journal classification, manual publisher verification.

**Done criteria**: a paper with complete metadata + many citations gets a high score and per-signal reasons; a retracted paper or suspected predatory journal gets a clear warning.

### F03 — Export PDF/Markdown (Must)
**Description**: research results (paper list, credibility signals, AI summary) are exported to PDF and Markdown.

**Scope limits**:
- PDF rendered server-side (e.g. reportlab/WeasyPrint in FastAPI) or client print-to-PDF; Markdown = downloadable .md file.
- Single export template: research title, date, source list + scores, summary.
- **Deferred**: Word, Excel, PowerPoint (out of MVP scope, agreed with owner).

**Done criteria**: PDF and .md files can be downloaded and their content matches the latest results; descriptive file names (`studex-<slug>-<date>.pdf`).

### F04 — Audio/Video Transcription (Should, cut-able)
**Description**: the user uploads lecture/explanation audio/video; the system produces a text transcript that can be summarized and included in research results.

**Scope limits**:
- Common formats (mp3, mp4, wav); practical duration ≤ 15 minutes.
- Uses available ILMU models (if no STT is available, an OSS library fallback/option is decided during build).
- **Cut decision**: if not working by 5 Dec (live testing), the feature is cut and excluded from the demo. Remaining time goes to polishing F01–F03.

**Done criteria**: a 5-minute file produces a readable transcript that can be exported together with F01–F03 results.

## 4. User Flow

```
Landing → Login/Signup → Questionnaire (short research profile)
→ Dashboard → Choose Tools (F01/F02/F04)
→ Input Files/Prompt (research query / audio-video upload)
→ Generate Result (paper list + credibility rubric + AI summary)
→ Export (PDF/Markdown) → End
```

Detailed F01–F03 flow (core):
1. User logs in, fills in a short questionnaire (research topic/interests).
2. User selects the Journal Search tool, enters a query.
3. The system shows results; the user selects papers to analyze.
4. The system shows the Credibility Rubric per paper + AI summary.
5. User clicks Export → chooses PDF or Markdown → the file downloads.

## 5. Architecture

### 5.1 Stack
- **Frontend**: Next.js + TypeScript + Tailwind + shadcn/ui — Vercel.
- **Backend**: FastAPI — Railway (trial credit ~$5, NOT Render — Render free tier sleeps after 15 minutes + 30–60 s cold start is dangerous for a live demo; alternative mitigation: keep-alive ping via cron-job.org).
- **Database**: Neon Postgres (pgvector DEFERRED for MVP — embeddings stored in a JSONB/float[] column with simple SQL top-k; see Future Improvements).
- **Data sources**: Semantic Scholar API + OpenAlex API (+ optional Exa.ai).
- **AI**: ILMU models — ilmu-glm-5.3, ilmu-glm-5.3-flash (fast summaries), bge-m3 (embedding); Docling for PDF parsing.
- **Cache**: in-memory (TTL), no Redis.

### 5.2 Diagram (sequence)

```mermaid
sequenceDiagram
    actor U as User
    participant FE as Next.js (Vercel)
    participant BE as FastAPI (Railway)
    participant DB as Neon Postgres (without pgvector HNSW)
    participant SRC as Semantic Scholar / OpenAlex
    participant AI as ILMU models
    U->>FE: research query
    FE->>BE: GET /search?q=...
    BE->>SRC: parallel search
    SRC-->>BE: paper metadata
    BE->>BE: dedupe (DOI/title)
    BE->>DB: cache results (in-memory + optional persist)
    BE-->>FE: paper list
    U->>FE: select paper → analyze
    FE->>BE: POST /credibility {paper}
    BE->>AI: bge-m3 embed + ilmu-glm-5.3 summarize
    BE-->>FE: rubric + score + narrative
    U->>FE: Export
    FE->>BE: GET /export?format=pdf|md
    BE-->>FE: file
    FE-->>U: download
```

## 6. Database Schema

```mermaid
erDiagram
    users ||--o{ sessions : has
    users ||--o{ searches : makes
    searches ||--o{ papers : returns
    searches ||--o{ reports : produces

    users {
        uuid id PK
        text email
        text name
        jsonb questionnaire
        timestamptz created_at
    }
    sessions {
        uuid id PK
        uuid user_id FK
        timestamptz expires_at
    }
    searches {
        uuid id PK
        uuid user_id FK
        text query
        jsonb filters
        timestamptz created_at
    }
    papers {
        uuid id PK
        uuid search_id FK
        text title
        text[] authors
        int year
        int citation_count
        boolean is_retracted
        text doi
        text source_url
        jsonb credibility_rubric
        jsonb embedding
    }
    reports {
        uuid id PK
        uuid search_id FK
        text summary_md
        timestamptz created_at
    }
```

Minimal indexes: `users.email` unique; `papers.search_id` btree; `searches.user_id, created_at` btree. (No HNSW index — embeddings in plain Postgres, top-k via simple SQL.)

## 7. Design and Technical Constraints

- **Language policy**: all code, docs, commits, PRs, and UI default copy in English. UI ships an optional Malay (BM) language toggle (i18n: en default + ms).

- 8-day hackathon: priority is easy deployment; no new infrastructure. No Redis, no queues, no additional microservices.
- External API keys via env vars; do not commit secrets.
- External source rate limits: avoid aggressive retries, use the in-memory cache to avoid getting banned during the demo.
- Semantic Scholar → OpenAlex fallback is mandatory; the demo must not die because one source is down.
- Docling is used if the user uploads a PDF for additional context; not required for the demo.
- Styling follows shadcn/ui defaults + Tailwind; no custom design system.

## 8. Success Metrics

| Metric | Target | How to measure |
|---|---|---|
| Real user testing | ≥1 user (DIA) completes live testing 5–6 Dec | Session notes + screenshots |
| Successful core tasks | ≥80% of core tasks (search → credibility → export) completed without help | Task-based testing checklist |
| Satisfaction | ≥4/5 on a quick post-testing survey | 3-question form |
| Performance search | ≤5 seconds (p95) | API timing logs |
| Performance generate | ≤30 seconds (p95) | API timing logs |
| Export success | 100% of attempted exports produce a valid file | Manual testing |
| Crash/error during demo | 0 fatal errors | Live testing observation |

## 9. Risks

| Risk | Prob. | Impact | Mitigation |
|---|---|---|---|
| Semantic Scholar API rate-limited during demo | Medium | High | In-memory cache; OpenAlex fallback; test before demo |
| ILMU API quota/latency | Medium | High | Use ilmu-glm-5.3-flash for drafts; graceful errors |
| F04 eats build time | High | Medium | Cut decision 5 Dec; excluded from demo if not working |
| Real user unavailable 5–6 Dec | Low | High | Backup: another user (member/acquaintance) + session recording |
| Vercel/Railway deploy fails near deadline | Low | High | First deploy by 3 Dec at the latest; Presley owns deploy |
| Unexpected 500 errors during live demo | Medium | High | Global try/catch + friendly error messages; demo dry-run 7 Dec |
| Scope creep (new features near deadline) | High | Medium | Scope is locked; changes require owner approval |

## 10. Future Improvements (post-hackathon)

1. Word/Excel/PowerPoint export.
2. ML-based AI/fake-journal detector (not just a rubric).
3. Personal library + new-paper alerts per topic.
4. Team collaboration (shared research workspace).
5. Advanced transcription: subtitles, translation.
6. Institutional accounts / LMS integration.
7. "Ask my papers" chat (full RAG over the user's paper collection).
8. Migrate embeddings to pgvector (HNSW index) — deferred from MVP; MVP uses plain Postgres (JSONB/float[]) + SQL top-k.

## 13. Winning Angle & Demo Script

**Positioning**: credibility-first + student-familiar (not all-in-one). Studex does not compete with Elicit on every feature; Studex answers one real student problem: making sure cited sources are credible.

**2-minute demo**:
1. DIA + quote (15 s) — real user gives a one-sentence impression.
2. Catch a retracted/predatory paper live (60 s) — key moment.
3. Export PDF/Markdown (30 s) — proof of ready-to-use results.
4. Commit history (15 s) — proof of real work over 8 days.

**Jury principle**: real-user proof > narrative. Prepare a gold-standard famous-retraction query + a recorded video fallback in case the live demo fails.

## 11. Team and Ownership

| Member | Role | Branch | Scope |
|---|---|---|---|
| Teuku Khalis Alfaruq | Core Builder | `feat/core-backend` | `/src/app/api/**`, `/src/lib/**`, `/src/services/**`, backend dirs, ILMU API integration, credibility logic |
| Harry Gunawan | Presenter | `ui/frontend-polish` | `/src/components/**`, `/src/app/(pages)/**`, `/public/**`, `globals.css`, UI UX, demo video |
| Jonathan Matthew Ferdinand | Planner & Documentation | `docs/planning-and-logs` | `README.md`, `/docs/**`, PRD, contributions.md, user testing evidence |
| Presley Yee | Support & QA | `chore/qa-and-deploy` | `/tests/**`, `vercel.json`, deploy, PR review |

## 12. Timeline

| Date | Milestone |
|---|---|
| 1 Dec | Kick-off, final PRD, repo/branch setup, deploy skeleton |
| 2–4 Dec | Build F01–F03 core; first deploy ≤3 Dec |
| 5–6 Dec | Live testing with DIA; F04 cut decision; bug fixing |
| 7 Dec | Demo video; dry-run |
| 8 Dec | Final polish; submit 12:00 MYT |
