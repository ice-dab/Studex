# PRD — Studex

RUN_ID=studex-prd-20261201
RUN_ID=studex-prd-v2-20261201
RUN_ID=studex-prd-v2-patch-20261201

> PRD final. Badan dokumen = PRD v2 (spec produk current, positioning "guided, credibility-first"). v1 (spec hackathon awal) digabung: konten uniknya dipindah ke section [History](#13-history) di akhir. File PRD-v2.md dihapus; dokumen ini adalah satu-satunya PRD utama (PRD-wave5-ai-toolkit.md tetap terpisah — scope mini berbeda).

| Field | Value |
|---|---|
| Product | Studex — AI Research Platform for Students |
| One-liner | Guided, credibility-first AI research for students |
| Event | ILMUcode Jom Bina Hackathon |
| Team | TATAU NAMA BUATAPA (4 people) |
| Build window | 1–8 December 2026 |
| Deadline | 8 December 2026, 12:00 MYT — all features demonstrable by then |
| Real user | "DIA" (PIC: Harry Gunawan), live testing 5–6 Dec |
| PRD version | final (v1+v2 digabung; v1 1 Dec 2026, v2 1 Dec 2026 + patch) |

## 1. Overview

### 1.1 Problem
Students lose hours constructing search queries they are not trained to write, then cannot judge whether results are credible (citations, retraction, journal reputation are invisible at a glance). Turning scattered results into a structured deliverable (systematic review, citation chart, summary) is fully manual.

### 1.2 Solution (v2)
Studex replaces the search box with guided intake: a short onboarding questionnaire captures the student's field, department, research topic, and level; every subsequent retrieval is driven by that profile — the student never writes a query manually (the key contrast with Google Scholar). From the dashboard, "New Research" opens an AI Research suite that asks what the research is for and suggests deliverables: a PRISMA-style systematic review flow, a papers-per-year citation chart, a credibility-filtered journal set, and cross-journal summarization. Everything is backed by real implementations — no mockups.

### 1.3 Target users
- Primary: undergraduate/graduate students doing assignments, reports, theses.
- Real testing user: "DIA" (5–6 Dec, guided live session).

### 1.4 Measured outcomes
See Section 9. Hackathon success: DIA completes onboarding → research → export without help; AI Research suite demonstrates real retrieval, real rubric scoring, real deliverables; demo video ready before 8 Dec 12:00 MYT.

## 2. Requirements

### 2.1 Functional requirements

| ID | Feature | Priority | Summary |
|---|---|---|---|
| F01 | Journal Search | Must | Search via Semantic Scholar + OpenAlex, dedup, filters |
| F01b | Guided Intake | Must | Profile-driven automatic retrieval; no manual query construction |
| F02 | Credibility Check (rubric) | Must | Deterministic rubric: citations, retraction, predatory checklist, reference completeness |
| F03 | Export PDF/Markdown | Must | Export topic results (papers, rubric, deliverables) to PDF and .md |
| F04 | Audio/video transcription | Cut | **Cut from hackathon scope** (see §3, F04) |
| F05 | Dashboard & History | Must | Sidebar dashboard; recent items (max 5) on home; full paginated history (25/50/100 per page) |
| F06 | Profile Onboarding Questionnaire | Must | Post-login guided profile-matching questionnaire; answers drive retrieval |
| F07 | AI Research Suite | Must | Purpose prompt → PRISMA-style review flow, citation analytics (papers/year), credibility-filtered journal set, cross-journal summarization |
| F08 | Paper Draft Assistant | Must | From selected journals + summary: structured paper scaffold (abstract → references), every AI sentence carries a source citation from the credibility-filtered set, IEEE/APA references, export via F03 |

### 2.2 Non-functional requirements
- **Performance**: guided retrieval ≤ 5 s (p95); AI deliverable generation ≤ 30 s; paper scaffold generation ≤ 60 s; export ≤ 10 s.
- **Availability**: deployed before live testing 5 Dec; stable through 8 Dec demo window.
- **Security**: ILMU/Semantic Scholar/OpenAlex keys in server env vars only; AI/export endpoints authenticated.
- **Privacy**: DIA's data for internal testing only; no personal data in logs.
- **Cache**: in-memory TTL (~15 min) for external API responses. **No Redis.**
- **Reliability**: Semantic Scholar failure falls back to OpenAlex — never a 500.
- **Usability**: a new user completes onboarding → research → export with no help; questionnaire completable in ≤ 3 minutes.
- **Responsiveness**: desktop-first; usable on tablet.

## 3. Core Features

### F01 — Journal Search (Must)
**Description**: journal/paper search over Semantic Scholar + OpenAlex, deduplicated by DOI/title; results show title, authors, year, citations, DOI link.

**Scope limits**: max 20 results per page; minimal filters (year range, sort by relevance/citations); F01b generates the query — F01 remains a visible, inspectable layer (the derived query is shown, not edited, in MVP).
**Not included**: save-to-library, alerts, boolean queries.
**Done criteria**: "machine learning in education" returns ≥10 relevant results ≤ 5 s; empty/no-internet shows a clear error, not a blank screen.

### F01b — Guided Intake (Must)
**Description**: retrieval is driven by the profile (F06) plus the chosen research purpose (F07). The backend composes the actual source queries (field keywords + topic terms) — the student never writes a query manually.

**Scope limits**: query composition is deterministic rule-based (profile tokens + synonyms), not an ML query planner.
**Done criteria**: two students with different profiles on the same broad topic receive visibly different, profile-relevant result sets without typing any query.

### F02 — Credibility Check — Rubric (Must)
Retained from v1 unchanged:
1. Citation count (banded low/medium/high relative to paper age).
2. Retraction status from source metadata.
3. Predatory journal checklist (publicly checkable indicators) — not an AI/fake-journal detector.
4. Reference completeness.

**Done criteria**: high-metadata, well-cited paper scores high with per-signal reasons; retracted/suspected-predatory paper shows a clear warning.

### F03 — Export PDF/Markdown (Must)
**Description**: exports a research topic — paper list, credibility signals, PRISMA flow state, citation chart, summary — to PDF and Markdown.
**Scope limits**: single template; server-side render (reportlab/WeasyPrint) or client print-to-PDF; `.md` download. Deferred: Word/Excel/PowerPoint.
**Done criteria**: files download, content matches latest results, name `studex-<slug>-<date>.pdf`.

### F04 — Audio/Video Transcription — **CUT**
**Cut from hackathon scope.** Decision made in v2 planning: onboarding + AI Research suite deliver more demo value than transcription within the 8-day window. No build time allocated; remaining effort goes to F05–F07. Post-hackathon candidate.

### F05 — Dashboard & History (Must)
**Description**: standard sidebar dashboard layout. Menu: **Dashboard home**, **New Research**, **History**, **Settings** (profile / language).

- **Dashboard home**: recent history items, **maximum 5**, each = one research topic; "View all" link to the History page.
- **History page**: full list, paginated, page size selectable **25 / 50 / 100**.
- **History item**: one topic + its associated files (exports) and journals (papers).

**Done criteria**: after a research run, the item appears on dashboard home; opening it shows the topic's papers, deliverables, and exports; pagination switches between 25/50/100 correctly.

### F06 — Profile Onboarding Questionnaire (Must)
**Description**: immediately after login/signup, a guided questionnaire: field, department, specific research topic, academic level (and supporting questions: study year, preferred language of sources). Answers are saved to the profile and drive all automatic retrieval (F01b). Skippable once with a lightweight default, but required before starting New Research.

**Done criteria**: completing the questionnaire routes into the dashboard; changing answers in Settings changes subsequent retrieval results.

### F07 — AI Research Suite (Must)
**Description**: "New Research" opens guided deep research. The system first asks the **purpose** (assignment, literature review, thesis chapter, presentation), then suggests deliverables:

1. **PRISMA-style systematic review flow** — real pipeline: identification (retrieved records) → screening (dedup + relevance filter against profile) → eligibility (credibility filter) → included set. UI shows the PRISMA counts per stage and the content pieces students need: records identified, duplicates removed, records screened, excluded with reasons, studies included.
2. **Citation analytics** — papers-per-year chart for the topic, built from real retrieved metadata.
3. **Credibility-filtered journal set** — the included journals/papers after the F02 rubric, ranked by score.
4. **Cross-journal summarization** — AI summary across the selected (credibility-passed) journals.

**All real implementations** — no mockups, no canned data — within the Dec 8 deadline.
**Done criteria**: one New Research run produces a real PRISMA count breakdown, a real chart from real data, a real filtered set, and a real summary, all exportable via F03.

### F08 — Paper Draft Assistant (Must)
**Description**: after F07 deliverables exist, the user can generate an **academic paper draft** for the topic. From the selected journals (credibility-passed set) + the cross-journal summary, the system produces a structured scaffold:

1. **Abstract** — derived from the summary.
2. **Introduction** — topic framing from the profile + summary.
3. **Related Work** — generated strictly from the credibility-filtered journal set; every sentence carries a citation `[n]` linking to a real retrieved paper.
4. **Methodology** — text aligned to the PRISMA stage counts actually recorded for the topic (identification/screening/eligibility/included numbers inserted verbatim from data).
5. **Results** — embeds the citation chart (papers/year) and reference counts from the real data; chart image + table.
6. **Discussion** — AI synthesis with per-sentence source citations.
7. **References** — auto-formatted from retrieved metadata (title, authors, year, DOI, venue); IEEE or APA style selectable.

**Editing model**: user edits section-by-section in an editor; each AI-suggested sentence displays its source journal reference inline; accepted sentences keep their citation anchor. The AI never inserts a citation outside the credibility-filtered set — hallucinated references are structurally impossible (citations come from `paper_drafts.citations`, not free text).

**Scope limits (kept thin for Dec 8)**: scaffold + cited drafting only — not a full co-writer. One draft per topic; no versioning, no multi-paper types, no plagiarism scoring, no grammar rewrite.

**Export**: draft exports to PDF/Markdown via F03 (same pipeline).

**Done criteria**: from a completed F07 run, "Generate Draft" produces the 7 sections within 60 s; every AI sentence in Related Work/Discussion shows a clickable source journal from the filtered set; References render correctly in both IEEE and APA; the draft appears in exports and downloads as PDF and `.md`.

## 4. User Flow

```
Landing → Login/Signup
→ F06 Onboarding questionnaire (field, department, topic, level)
→ Dashboard home (recent items, max 5)
→ [New Research] → F07 AI Research suite
    → purpose prompt → suggested deliverables
    → F01b guided retrieval (F01 executes, no manual query)
    → PRISMA flow → citation chart → credibility-filtered set → summary
→ F08 Generate Draft → scaffold (7 sections) → edit section-by-section (cited sentences) → choose IEEE/APA
→ Export (F03: PDF / Markdown — results and draft)
→ Dashboard → History (full, paginated 25/50/100) → reopen any topic
→ Settings (edit profile / switch language EN/BM)
```

Step-by-step (core):
1. New user signs up → onboarding questionnaire → dashboard.
2. User clicks New Research, answers the purpose prompt, accepts suggested deliverables.
3. System retrieves papers automatically from the profile, runs dedup/screening, and shows PRISMA counts as they build.
4. User inspects the citation chart and the credibility-filtered set; selects journals for the summary.
5. User clicks Generate Draft (F08): the 7-section scaffold appears; user edits sections with cited sentences and picks IEEE/APA.
6. User exports PDF/Markdown (results and draft); the topic appears in Dashboard home (≤5 recent) and History.

## 5. Architecture

### 5.1 Stack (unchanged from v1)
- **Frontend**: Next.js + TypeScript + Tailwind + shadcn/ui — Vercel.
- **Backend**: FastAPI — Railway (keep-alive mitigation as v1).
- **Database**: Neon Postgres; embeddings in JSONB/float[] columns with simple SQL top-k. **No pgvector. No Redis.**
- **Data sources**: Semantic Scholar API + OpenAlex API.
- **AI**: ILMU models — ilmu-glm-5.3, ilmu-glm-5.3-flash; bge-m3 (embedding); Docling (PDF parsing, optional).
- **Cache**: in-memory TTL.

### 5.2 Sequence — onboarding → guided retrieval → dashboard history → AI research suite

```mermaid
sequenceDiagram
    actor U as User
    participant FE as Next.js (Vercel)
    participant BE as FastAPI (Railway)
    participant DB as Neon Postgres
    participant SRC as Semantic Scholar / OpenAlex
    participant AI as ILMU models

    U->>FE: login/signup
    FE->>BE: POST /auth/login
    BE->>DB: create/load user
    BE-->>FE: session (no profile? → onboarding)
    FE->>BE: POST /profile {field, department, topic, level}
    BE->>DB: save profile
    BE-->>FE: redirect dashboard

    U->>FE: open New Research
    FE->>BE: POST /research/start
    BE-->>FE: purpose prompt + suggested deliverables
    U->>FE: answer purpose, accept deliverables
    FE->>BE: POST /research/{id}/run
    BE->>BE: compose query from profile (F01b)
    BE->>SRC: parallel search
    SRC-->>BE: paper metadata
    BE->>BE: dedup + screening (PRISMA counts)
    BE->>DB: store research_topic + papers + stage counts
    BE->>AI: rubric narrative + cross-journal summary
    BE-->>FE: PRISMA flow, citation chart, filtered set, summary

    U->>FE: Generate Draft (F08)
    FE->>BE: POST /research/{id}/draft
    BE->>AI: scaffold sections (summary + selected journals + PRISMA counts)
    BE->>DB: store paper_draft (sections + citations)
    BE-->>FE: 7-section scaffold with cited sentences
    U->>FE: edit sections, choose IEEE/APA
    FE->>BE: PATCH /drafts/{id} (edits, style)
    BE->>DB: save draft
    BE-->>FE: updated draft

    U->>FE: view Dashboard home
    FE->>BE: GET /history?recent=true
    BE->>DB: last 5 topics (files + journals)
    BE-->>FE: recent items (max 5)
    U->>FE: History page → paginate 25/50/100
    FE->>BE: GET /history?page=2&size=50
    BE->>DB: paginated topics
    BE-->>FE: full history list

    U->>FE: export topic
    FE->>BE: GET /export/{topic}?format=pdf|md
    BE->>DB: assemble results and draft
    BE-->>FE: file (papers + rubric + PRISMA + chart data + summary + draft)
```

## 6. Database Schema

```mermaid
erDiagram
    users ||--o| profiles : has
    users ||--o{ research_topics : owns
    research_topics ||--o{ topic_journals : includes
    research_topics ||--o{ prisma_stages : tracks
    research_topics ||--o{ exports : produces
    research_topics ||--o{ citation_stats : aggregates
    research_topics ||--o{ paper_drafts : drafts

    users {
        uuid id PK
        text email
        text name
        timestamptz created_at
    }
    profiles {
        uuid id PK
        uuid user_id FK
        text field
        text department
        text research_topic
        text level
        jsonb extra_answers
        timestamptz updated_at
    }
    research_topics {
        uuid id PK
        uuid user_id FK
        text title
        text purpose
        text derived_query
        text status
        timestamptz created_at
    }
    topic_journals {
        uuid id PK
        uuid topic_id FK
        text title
        text[] authors
        int year
        int citation_count
        boolean is_retracted
        text doi
        text source
        text source_url
        jsonb credibility_rubric
        text prisma_stage
        jsonb embedding
    }
    prisma_stages {
        uuid id PK
        uuid topic_id FK
        text stage
        int count
        text[] exclude_reasons
    }
    exports {
        uuid id PK
        uuid topic_id FK
        text format
        text file_name
        timestamptz created_at
    }
    citation_stats {
        uuid id PK
        uuid topic_id FK
        int year
        int paper_count
        jsonb histogram
    }
    paper_drafts {
        uuid id PK
        uuid topic_id FK
        text style
        jsonb sections
        jsonb citations
        timestamptz created_at
        timestamptz updated_at
    }
```

Notes:
- `profiles` is 1:1 with `users`; questionnaire answers live in typed columns + `extra_answers` JSONB.
- `topic_journals.prisma_stage` ∈ {identified, screened, eligible, included} — the PRISMA pipeline state per paper; `prisma_stages` holds the per-topic count breakdown for the flow diagram.
- `topic_journals.embedding` is JSONB/float[] (no pgvector; SQL top-k).
- `citation_stats` precomputes papers-per-year per topic for the chart.
- `paper_drafts.sections` is JSONB keyed by section name (abstract, introduction, related_work, methodology, results, discussion, references); each AI-generated sentence carries a citation key resolved against `paper_drafts.citations` (JSONB array of topic_journals ids) — references are formatted IEEE/APA from stored metadata, never free text.
- Indexes: `users.email` unique; `research_topics(user_id, created_at)`; `topic_journals(topic_id)`; `exports(topic_id)`; `paper_drafts(topic_id)` unique (one draft per topic).

## 7. Design and Technical Constraints

- **Stack unchanged** from v1 (Next.js + FastAPI + Neon Postgres). No new infrastructure.
- **No Redis**; in-memory TTL cache only.
- **No pgvector**; JSONB/float[] embeddings + simple SQL top-k.
- **Hard deadline**: all Must features demonstrable by **8 Dec 2026, 12:00 MYT**.
- **Real-user testing 5–6 Dec** with DIA; feature freeze for testing after 4 Dec build.
- **No mockups**: F07 outputs must come from real API data and real AI calls; canned data is a demo-integrity failure.
- **Language policy**: all code, docs, commits, PRs, and UI default copy in English. UI ships an optional Malay (BM) toggle (i18n: **en default + ms**). Questionnaire, dashboard, history, and export templates all ship both locales.
- **Accessibility thresholds**: WCAG 2.1 AA color contrast on all text; keyboard-navigable sidebar/menu and questionnaire; visible focus states; form labels tied to inputs; charts carry text alternatives (table of the same data); min 16px base font.
- External API keys via env vars; no secrets in commits.
- Semantic Scholar → OpenAlex fallback mandatory.
- Rate limits: cache aggressively; no aggressive retries.
- Styling: shadcn/ui defaults + Tailwind; no custom design system.

**Sections not applicable**:
- **Multi-tenancy** — not applicable: single-user-per-account student product, no tenant isolation needed for this hackathon.
- **WhatsApp integration** — not applicable for this hackathon (no messaging channel in scope; all flows are web).
- **RAG / Knowledge Base** — not applicable: retrieval is direct source-API search; user-collection RAG is post-hackathon.
- **Payments** — not applicable: free hackathon product.
- **Observability** — minimal: API timing logs + error logs only; no APM/alerting stack within the deadline.

## 8. Winning Angle & Demo Script (updated)

**Positioning**: **credibility-first + guided intake + draft pipeline** is the differentiator. Anyone can list papers (Google Scholar does it for free, Elicit does it with a query box). Studex is the only student tool where (a) you never have to write a search query — the profile drives retrieval, (b) every result is scored on an objective credibility rubric before you cite it, and (c) the credible sources flow straight into a cited academic paper draft. Guided intake gets the student to the right sources; credibility-first makes sure those sources are safe to cite; the F08 draft pipeline turns them into the deliverable the student actually needs — a referenced paper. **Research → summary → draft is the full story, end to end.**

**2-minute demo script**:
1. **Hook (15 s)** — "Students don't fail at searching. They fail at knowing what's worth citing."
2. **Guided intake (30 s)** — fresh account: fill the questionnaire live; dashboard appears; click New Research; answer the purpose prompt. Contrast shot: Google Scholar's empty query box.
3. **Credibility moment (45 s)** — PRISMA flow counts build live; a retracted/low-credibility paper is caught and excluded; credibility-filtered set shown. Key moment.
4. **Deliverables (30 s)** — citation chart (papers/year) + cross-journal summary + **Generate Draft: 7-section paper scaffold with cited sentences** (research → summary → draft live on screen).
5. **Close (15 s)** — DIA's quote + commit history over 8 days.

**Jury principle**: real-user proof > narrative. Prepare a gold-standard query with a known retracted paper + a recorded video fallback.

## 9. Success Metrics

| Metric | Target | How to measure |
|---|---|---|
| Real user testing | DIA completes onboarding → research → export on 5–6 Dec | Session notes + screenshots |
| Core task success | ≥80% of tasks (onboard, run research, read PRISMA, generate draft, export) without help | Task checklist |
| Satisfaction | ≥4/5 post-testing survey | 3-question form |
| Retrieval performance | ≤5 s (p95) | API timing logs |
| AI deliverable generation | ≤30 s (p95) | API timing logs |
| Paper scaffold generation | ≤60 s (p95) | API timing logs |
| Export success | 100% of attempts produce a valid file | Manual testing |
| Demo integrity | 0 canned/mock data shown in the AI Research suite | Code review + demo observation |

## 10. Risks

| Risk | Prob. | Impact | Mitigation |
|---|---|---|---|
| F07 suite is too big for 8 days | High | High | Ship PRISMA flow first; chart and summary reuse F01/F02 data; cut deliverables in order: summary → chart |
| F08 draft quality too low for demo | Medium | Medium | Keep thin (scaffold + cited drafting); citations bound to filtered set; test with real topic before 5 Dec |
| Semantic Scholar rate-limited during demo | Medium | High | Cache; OpenAlex fallback; pre-demo test |
| ILMU API quota/latency | Medium | High | ilmu-glm-5.3-flash; graceful errors |
| Real user unavailable 5–6 Dec | Low | High | Backup user + session recording |
| Deploy failure near deadline | Low | High | First deploy ≤3 Dec; Presley owns deploy |
| Scope creep | High | Medium | Scope locked; owner approval required for changes |

## 11. Future Improvements (post-hackathon)
1. Reinstate F04 transcription (audio/video → transcript → summary).
2. ML-based fake-journal detector (beyond rubric).
3. Personal library + new-paper alerts per topic.
4. Word/Excel/PowerPoint export.
5. "Ask my papers" chat (RAG over user's collection).
6. pgvector migration (HNSW) when embeddings grow.
7. Team collaboration / institutional accounts.

## 12. Timeline

| Date | Milestone |
|---|---|
| 1 Dec | Kick-off, PRD v2, repo/branch setup, deploy skeleton |
| 2–4 Dec | Build F06 → F05 → F01b/F01 → F07 (PRISMA first) → F08 (scaffold + cited drafting) → F03; first deploy ≤3 Dec |
| 5–6 Dec | Live testing with DIA; bug fixing |
| 7 Dec | Demo video; dry-run |
| 8 Dec | Final polish; submit 12:00 MYT |

## 13. History (dari PRD v1)

Bagian unik v1 (spec hackathon awal, RUN_ID=studex-prd-20261201, 1 Dec 2026) yang tidak berlanjut ke badan v2. Foundation v1 (journal search F01, credibility rubric F02, export F03, stack, hosting) dipertahankan di v2.

### Konteks & asumsi awal (v1)
- **One-liner awal**: "AI Research That Solved Most Student Problem" — diposisikan sebagai *Elicit-style AI research platform* (search box + rubric + summary). v2 mengganti positioning menjadi *guided, credibility-first* (no manual query, PRISMA, draft pipeline).
- **F04 di v1**: transkripsi audio/video berprioritas *Should (cut-able)* dengan keputusan cut 5 Dec bila belum jalan; di v2 dipastikan **cut** dari scope hackathon.
- **Asumsi hosting awal**: Railway dipilih BUKAN Render (Render free tier tidur setelah 15 menit + cold start 30–60 s berbahaya untuk demo live; mitigasi keep-alive ping via cron-job.org). Data sources v1 menyebut Exa.ai sebagai opsional tambahan — tidak jadi dipakai.
- **Schema awal v1** (sebelum redesign v2): `users/sessions/searches/papers/reports` — questionnaire sebagai JSONB di `users`; tanpa tabel `profiles`, `research_topics`, `prisma_stages`, `citation_stats`, `paper_drafts` (semua itu tambahan v2).

### Team & ownership (hackathon, tetap berlaku sebagai konteks)

| Member | Role | Branch | Scope |
|---|---|---|---|
| Teuku Khalis Alfaruq | Core Builder | `feat/core-backend` | `/src/app/api/**`, `/src/lib/**`, `/src/services/**`, backend dirs, ILMU API integration, credibility logic |
| Harry Gunawan | Presenter | `ui/frontend-polish` | `/src/components/**`, `/src/app/(pages)/**`, `/public/**`, `globals.css`, UI UX, demo video |
| Jonathan Matthew Ferdinand | Planner & Documentation | `docs/planning-and-logs` | `README.md`, `/docs/**`, PRD, contributions.md, user testing evidence |
| Presley Yee | Support & QA | `chore/qa-and-deploy` | `/tests/**`, `vercel.json`, deploy, PR review |

### Demo script v1 (digantikan script §8)
Hook 15 s (DIA + quote) → catch retracted/predatory paper live 60 s (key moment) → export PDF/Markdown 30 s → commit history 15 s. Positioning v1: *credibility-first + student-familiar (not all-in-one)* — tidak kompetisi penuh dengan Elicit, menjawab satu masalah siswa: memastikan sumber yang dikutip kredibel.
