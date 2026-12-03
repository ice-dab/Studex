# Studex: Project Page Redesign (Autopilot per Project)

## 0. How to use this document
You are improving the **existing** Studex project page (the page opened after "Create project" inside a workspace, e.g. "BAB 1"). Do not rebuild the app. Keep the current routing, sidebar, top bar, auth, and design system. Replace the page content with the structure below. Quality matters more than speed: finish each section fully before moving on, and verify against the acceptance criteria in section 12.

Out of scope (do NOT build now): free vs paid plan gating, workspace-level autopilot, collaboration, payments.

## 1. Product context
Studex is a global AI research SaaS for students (undergraduate to PhD), not tied to any region. A **workspace** holds one research effort (thesis, journal paper, essay, assignment). A **project** is one part of it (Introduction, Chapter 1, Chapter 2, and so on). The user answers a few questions when creating the workspace (assignment type, level, language, citation style, topic, autonomy). Those answers decide how the AI behaves.

Core promise: **one click, the AI completes the whole project end to end, with verified sources.**

## 2. Design system (keep, do not change)
- Light mode only. No dark mode.
- Background `#F6F5F0`, surface `#FBFAF6`, ink `#1A1A18`, accent forest green `#0E6F59`, hairline borders `1px` low-contrast.
- Type: serif display for page and section titles, sans for UI, mono for data, eyebrows, statuses and logs.
- Dashed hairline boxes only for empty states.
- Sidebar stays sticky and does not scroll with content. Active-item dot slides between items on page transition.
- Responsive down to 390px. Laptop is the primary target.

## 3. Page structure (top to bottom)

### 3.1 Header
- Back link: "Back to workspace".
- Eyebrow (mono): `WORKSPACE · PROJECT`.
- Title (serif) with the existing Rename button.
- Status chip: `Not started`, `Running`, `Needs review`, `Completed`, `Failed`.
- Primary button **Start autopilot** (green). While running it becomes **Pause**, with a secondary **Cancel**. After completion it becomes **Run again**.
- Disabled state with a one-line reason if the brief is incomplete.

### 3.2 Project brief
A compact card, auto-filled from the workspace creation answers and editable inline:
- Topic / research question
- Assignment type and level (e.g. Undergraduate)
- Output language
- Citation style
- Target length (optional)
- Notes for the AI (free text)

Rules: show a "Edit brief" action. The brief is the single source of instructions for autopilot. If a required field is empty, show an inline hint and keep Start autopilot disabled.

### 3.3 Autopilot (the core of the page)
A vertical stepper with these stages, in order:
1. Plan the chapter
2. Search sources
3. Read and extract
4. Outline
5. Write draft
6. Verify citations and credibility
7. Revise
8. Prepare export

Each stage shows: name, status (`Waiting`, `Running`, `Done`, `Failed`, `Skipped`), duration (mono), and a one-line summary when done (e.g. "38 sources found, 14 selected").
- Below the stepper: a live activity log in mono ("Reading: Smith 2021...") with the last 5 lines visible and "Show full log".
- A thin progress bar under the header while running.
- Stage 6 is mandatory and cannot be skipped: every citation is checked against its DOI or source, and unsupported claims are flagged before the draft is marked complete.
- At the end, show a lightweight **"Review summary before export"** step (not blocking autonomy): number of sources, flagged claims, credibility range.
- Failure handling: if a stage fails, show the reason in plain language and a **Retry this stage** button. Do not restart the whole run.

### 3.4 Draft
- Appears after stage 5 and updates as it improves.
- Reads like a document: serif body, comfortable width, headings.
- Citations are inline and clickable (open the source card).
- Simple editing: the user can edit text directly. Autosave with a "Saved" indicator.
- Version history: a small dropdown (`v1 AI draft`, `v2 After revision`, `v3 Your edits`) with restore.
- Export: DOCX, PDF, Markdown.
- Empty state (before the first run): dashed box, "Your draft will appear here after you start autopilot."

### 3.5 Sources
- List of sources used by this project with: title, authors, year, status badge, and credibility score chip (0-100).
- Actions: open details, remove, add manually (DOI or upload).
- Sorting by credibility (default), year, or relevance.
- Removing or adding a source after a run shows a prompt: "Regenerate affected sections?"
- Source origins: OpenAlex, Google Scholar, user uploads, and others the app already supports.

### 3.5.1 Credibility score transparency
Opening a score shows the weighted signals (bars) and a short plain-language explanation. Never show a score without a way to see how it was computed.

### 3.6 Documents (inputs)
Keep the existing upload area (pdf, md, txt, docx, pptx, max 25MB), moved lower. Uploaded documents are extra input for autopilot. Show file name, size, status (uploaded / processed / failed), and a delete action.

### 3.7 Project advisor
- Q&A box that answers **only from this project** (its documents, sources and draft), plus a short summary of the workspace brief.
- Fix the existing wrong label: the section currently says it searches every document in every project of the workspace. Rename to "Project advisor" and change the helper text to "Answers use only this project: its documents, sources and draft."
- Cross-chapter questions belong to the Workspace advisor on the workspace page (not here).
- Keep the Proposal checklist as a secondary collapsible block inside this section. Keep its label "Rule-based checklist (English only). This evaluates document structure, not the quality of your proposal." and add the BM limitation honestly if BM is not supported.
- Session history stays, with "New session".

### 3.8 AI activity trail
- Collapsed by default. Lists which parts were AI-generated, when, and from which stage.
- Button: **Export AI-use disclosure** (Markdown or PDF), for universities that require it.

## 4. Empty, loading, error states (all required)
- No brief yet: Start autopilot disabled with the reason.
- No documents: advisor input disabled with an explanation, not an error. Replace the generic "That question could not be processed" with specific messages: no documents or sources available, the file could not be read, usage limit reached, temporary server problem. Each has a clear next action.
- Running: skeleton or progress for stages not yet reached; never a blank section.
- Failed run: error summary, which stage failed, Retry this stage.
- Offline or timeout: keep the log and partial results, show "Connection lost, reconnecting".

## 5. Layout
- Laptop: single main column (max about 960px) centered. Brief and Autopilot share the top; Draft and Sources follow.
- Consider a two-column area for Draft and Sources on wide screens only if it does not hurt readability.
- Long sections (Documents, Advisor, AI trail) are collapsible so the page does not become one long scroll.
- Tablet/phone: stack everything; the stepper becomes compact (current stage plus "view all").

## 6. Interaction details
- Start autopilot: brief validation, then confirm only if existing draft will be overwritten ("This will create a new version. Your current version is kept.").
- Autopilot never destroys earlier versions.
- Stage transitions animate subtly (status dot and line fill), respecting reduced-motion settings.
- Keyboard: all actions reachable; visible focus ring in the accent color.
- Toast messages are short and in the active language.

## 7. Language (i18n)
- All strings go through the existing EN/BM toggle. No hardcoded text.
- Do not hardcode region-specific assumptions (date formats, currency, citation style). Use the workspace settings.
- Draft output language follows the brief, independent of UI language.

## 8. Data and behavior rules for the AI (product rules, not UI)
- Never invent references. A citation without a verifiable source must not appear in the draft.
- Adapt depth and tone to the user's level (e.g. undergraduate gets simpler structure and more explanation than PhD).
- Respect the chosen citation style and language.
- Log every AI action to the activity trail.
- User data is not used to train models; state this in the Settings or help text if a place already exists.

## 9. Accessibility
- Contrast at least WCAG AA on the light palette.
- Status is never conveyed by color alone (text label plus icon).
- Live regions (`aria-live="polite"`) for autopilot stage changes.
- Form fields have labels; errors are associated to inputs.

## 10. Performance
- Stream stage updates; do not block the UI.
- Virtualize long source lists and long logs.
- Lazy-load Draft editor and Sources until needed.

## 11. Content (English copy; provide BM equivalents)
- Primary button: "Start autopilot"
- Running: "Autopilot is working on this chapter."
- Completed: "Draft ready. Review sources and export."
- Draft empty: "Your draft will appear here after you start autopilot."
- Sources empty: "Sources found by autopilot will appear here."
- Advisor helper: "Answers use only this project: its documents, sources and draft."
- AI trail: "See which parts were written with AI."

## 12. Acceptance criteria
1. After creating a project, the page shows Header, Brief, Autopilot, Draft, Sources, Documents, Project advisor, AI trail in that order.
2. Start autopilot is disabled with a visible reason when the brief is incomplete.
3. Running state shows all stages with live status, a log, and Pause/Cancel.
4. Stage 6 (verification) always runs; flagged claims are visible before completion.
5. A failed stage can be retried without restarting the run.
6. Draft shows clickable citations, autosave, version history, and DOCX/PDF/MD export.
7. Sources show credibility score chips with an explanation view.
8. Project advisor text is corrected and only reads this project; error messages are specific; input is disabled with an explanation when there is nothing to read.
9. AI-use disclosure can be exported.
10. Everything works in EN and BM, light mode only, at 1440px and at 390px.
11. The sticky sidebar and sliding active dot still work.
12. No regressions in routing, auth, or existing workspace pages.

# Studex: Autopilot Run and Event Contract (BE spec addendum for W19)

Merge this into `.lead/w19/spec.md` BEFORE W19 BE starts. It defines the backend contract that the project-page autopilot UI (design-project-page.md) consumes. Local commits only; push and deploy wait for approval.

## 0. Principle
Autopilot is an asynchronous job. The create request never waits for the result. The whole run history is an append-only event log. The UI, the audit trail (AI-use disclosure), retries, and any future share page are all derived from that one log.

Studex-specific modifications (do not copy anything else from other products):
- Unit of work is a project (one chapter) inside a workspace, with a persisted brief, not a free-form question.
- A run produces a draft with verified citations and per-claim credibility, not only an answer.
- Stage 6 (verification) is mandatory and visible in the event stream.

## 1. Entities
- `run`: id, project_id, workspace_id, user_id, status (queued, running, paused, completed, failed, stopped), mode (`ai` or `extractive`), brief_snapshot (JSON copy of the brief at start), current_stage, created_at, started_at, finished_at, failure_reason.
- `run_event`: id (uuid, stable), run_id, seq (monotonic per run, unique with run_id), activity_id (nullable), type, stage (nullable), payload (JSON), created_at. Append-only and immutable: never update or delete.
- `artifact`: id, run_id, kind (draft_md, draft_docx, draft_pdf, sources_csv, disclosure_md), created_at, storage reference.
- `draft_version`: id, project_id, run_id (nullable), version number, label (ai_draft, after_revision, user_edit), content, created_at.

## 2. Endpoints
All require auth and project ownership. Use `Idempotency-Key` on create.
- `POST /api/projects/{projectId}/autopilot/runs` -> 202 `{ runId, status: "queued" }`. Validates the brief; returns 422 with the missing fields. Only one active run per project (409 otherwise).
- `GET /api/runs/{runId}` -> status, current_stage, mode, counters.
- `GET /api/runs/{runId}/events?after={seq}&limit=100` -> `{ events: [...], nextCursor, done }`. Same cursor returns the same events (idempotent).
- `POST /api/runs/{runId}/pause`, `/resume`, `/stop`.
- `POST /api/runs/{runId}/retry-stage` body `{ stage }` -> retries only that stage, new events appended with the same run.
- `GET /api/runs/{runId}/artifacts` and `GET /api/artifacts/{id}/download`.
- `GET /api/projects/{projectId}/versions` and `POST /api/projects/{projectId}/versions/{id}/restore`.
- `GET /api/runs/{runId}/disclosure` -> AI-use disclosure generated from the event log.
Client polls events every 1.5 to 3 seconds with backoff; SSE can be added later without changing the contract.

## 3. Event types
Common fields: `eventId`, `runId`, `seq`, `at`, `type`, `stage`, `activityId`, `payload`.
A single activity may emit several snapshots (e.g. `stage_started` then `stage_completed`) sharing one `activityId` but with different `eventId`. Clients deduplicate by `eventId`.

| type | when | payload highlights |
|---|---|---|
| run_queued / run_started | lifecycle | mode, brief hash |
| stage_started / stage_progress / stage_completed / stage_failed | each of 8 stages | summary line, counts, failure reason (plain language) |
| source_found | search | corpus key, title, DOI, year |
| source_selected / source_rejected | filtering | reason, credibility score and signals |
| claim_checked | stage 6 | claim id, status (verified, unsupported, uncertain), source id |
| draft_version_created | write and revise | version id, label |
| methods | end of run | see section 5 |
| review_ready | before export | sources count, flagged claims, score range |
| notice | important states | e.g. "extractive mode: no AI key configured" |
| run_paused / run_resumed / run_stop_requested / run_stopped | control | actor |
| run_completed / run_failed | terminal | summary or reason |

Never send to the client: internal prompts, raw tool output, secrets, file system paths, model internals.

## 4. Stages and the events they emit
1. plan: `stage_*`, plan summary.
2. search: many `source_found`, summary "38 found".
3. read_extract: progress per source.
4. outline: outline in payload (editable later).
5. write: `draft_version_created` (ai_draft).
6. verify (mandatory, cannot be skipped): one `claim_checked` per citation or claim; every citation resolved against its DOI or source; unsupported claims flagged; run cannot reach `review_ready` without it.
7. revise: `draft_version_created` (after_revision) fixing flagged claims.
8. prepare_export: artifacts created.
Each stage is idempotent and resumable: on worker restart, continue from the last completed stage using persisted state, never from memory.

## 5. The `methods` event (transparency panel)
Payload: approach (short), corpus searches run (corpus key, query, result count), selection criteria, verification summary (verified, unsupported, flagged counts), credibility range, mode (`ai` or `extractive`) and model/provider name, limits applied, generated_at. The UI shows it as "How this was made". Also feeds the AI-use disclosure export.

Corpus keys (stable names): `openalex`, `crossref`, `pubmed`, `arxiv`, `user_upload`. Add others only if they actually exist in code. Do not include a source the code does not truly query.

## 6. Limits and entitlements (server-side, even though paid plans are out of scope now)
- Enforce limits on the server, never in the client: max runs per user per day, max sources per run, max file size (existing 25 MB), stage timeouts, max run duration.
- Add `GET /api/usage` (remaining quota). Return a clear `limitReason` when a request is downgraded or refused.
- Free/paid gating is NOT implemented now; only keep the structure so it can be added.

## 7. Uploads
Keep the current 25 MB upload. Optional improvement: two-step presigned upload (create record, then PUT to a short-lived URL) so large files never pass through the API server's memory. Not required for the hackathon.

## 8. Reliability rules
- The create request returns in under a second; all work happens in a background worker with a durable queue (DB-backed is fine).
- Worker heartbeat; if a run has no heartbeat for N seconds, mark it recoverable and resume from the last completed stage.
- Event writes are transactional with state changes.
- One active run per project; a second request returns 409 with the active runId.
- In `extractive` mode (no AI key), emit a `notice` event and label the UI honestly; do not pretend it is generative.

## 9. Frontend consumption rule
The UI state is a pure reducer over the event list. No separate client state for stages. Reloading the page and replaying events must reproduce the exact same screen.

## 10. Tests (must pass)
1. Create run returns 202 quickly with a runId; a second create for the same project returns 409.
2. Events endpoint is idempotent: same cursor, same events; duplicate eventId never appears.
3. Killing the worker mid-run and restarting resumes at the right stage without duplicate events.
4. Stage 6 cannot be skipped; an unsupported citation never appears in the final draft.
5. Retry-stage only re-runs that stage and appends events.
6. Replaying the log reproduces the stepper, sources list, and AI-use disclosure.
7. No internal prompts or paths appear in any event payload.
8. Extractive mode emits the notice event.

## 11. Out of scope now
Scheduled/recurring runs, public share pages, MCP/agent-facing server, paid-plan enforcement, workspace-level autopilot. Keep the contract clean so these can be added later.
