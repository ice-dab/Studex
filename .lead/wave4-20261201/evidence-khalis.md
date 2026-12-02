RUN_ID=studex-wave4-20261201

# Wave 4 Backend Evidence — Khalis (M-A + M-B + M-C)

Worktree: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex-backend (branch feat/core-backend)
FastAPI + SQLAlchemy + SQLite. All endpoints bearer-auth (reuse wave2 user_for_token via app/deps.py). No new pip deps. ILMU only (il/ilmu-glm-5.3 via 9Router http://localhost:20128/v1/chat/completions). No push.

## File tree delta (new modules)

- backend/app/workspace.py        — per-user disk storage helper (uuid filenames, ext allowlist, 25MB cap, sanitize)
- backend/app/pdfstudio.py        — M-B toolkit + /api/files routes + save-paper (merge/split/compress/convert PyMuPDF)
- backend/app/chatpdf.py          — M-B AI: chat-with-PDF + translate + ELI5, page-citation post-validation
- backend/app/media.py            — M-C: whisper transcribe, diarize(), summarize, export
- backend/app/matrix.py           — M-A: literature matrix (ILMU extraction + cache + mock fallback)
- backend/app/deps.py             — shared current_user dependency
- backend/scripts/smoke_wave4.py  — end-to-end offline smoke (20/20 PASS)
- backend/tests/test_wave4.py     — 33 offline tests

Modified (backed up first to /tmp/w4-khalis-backups/1796110265/):
- backend/app/db.py       — Wave 4 tables: WorkspaceFile, PdfToolJob, Transcript, LiteratureMatrix (+ paper_sig cache key)
- backend/app/models.py   — Wave 4 pydantic request/response models
- backend/app/main.py     — include 4 wave4 routers
- backend/app/research.py — ILMU default model il/ilmu-glm-5.3-flash -> il/ilmu-glm-5.3 (binding constraint §7)
- .gitignore              — backend/workspace/ ignored
- backend/.env            — ILMU_MODEL=il/ilmu-glm-5.3 (not committed, gitignored)

## Commits (feat/core-backend, author Khalis <aisdev9@gmail.com>, NO push)

- ae056dc feat(db): support Neon Postgres via DATABASE_URL (psycopg3 dialect) — contains the Wave 4 tables (WorkspaceFile/PdfToolJob/Transcript/LiteratureMatrix); the commit message only names the psycopg hook, the diff adds all 4 tables. (This commit existed on the branch at task start with the tables already present — the session's work verified the tables are complete and identical in HEAD.)
- 998752e feat(wave4): M-A/M-B/M-C backend — modified existing files (db models wired, routers included, ILMU model default)
- abe1620 feat(wave4): new modules workspace/pdfstudio/chatpdf/media/matrix + tests + smoke

## Pytest (worktree root, offline)

$ python3 -m pytest backend/tests/ -q
63 passed, 1 skipped in 15.78s   (63 passed, 1 skipped, 114 warnings — skipped = STUDX_LIVE live test)

- Wave 4: 33 passed (backend/tests/test_wave4.py)
- Wave 2 + smoke: 30 passed, 1 skipped — all existing tests still green

## Smoke (offline, ILMU/whisper mocked)

$ python3 backend/scripts/smoke_wave4.py
SUMMARY: 20/20 PASS  (M-A matrix/cache/save-paper, M-B upload/merge/split/compress/convert/chat/translate, M-C transcribe/diarize/summarize/export, auth 401)

## Live ILMU check (optional, non-CI)

$ ILMU_API_KEY=<env key> ILMU_MODEL=il/ilmu-glm-5.3 python3 <scratch>/w4_ilmu_ping.py
ILMU OK: PONG
(Note: 9Router at localhost:20128 requires the API key from backend/.env; without key -> 401. All pytest runs stay offline via mocks.)

## Upload validation notes

- Size: streamed in 1MB chunks; > 25MB -> 413 {"detail":"File exceeds 25MB limit"} (test: 26MB payload -> 413). Partial file deleted on abort.
- Extension: allowlist pdf|docx|txt|png|jpg|jpeg|mp3|wav|m4a|mp4; anything else -> 400 (test: evil.exe -> 400). Ext derived from the ORIGINAL filename, then file stored as <uuid4.hex>.<ext>.
- Path traversal: client path NEVER used — os.path.basename both directions + re.sub of [^A-Za-z0-9._ -] in display name; stored filename is server-generated uuid hex + validated ext. Test: "../../evil.txt" uploads OK but stored name contains no "/" and no ".." anywhere on disk or in the DB row.
- Ownership: GET /api/files/download/{file_id} checks user_id; other user -> 404 (tested).

## How ILMU is mocked in tests

app.research.ilmu_chat(messages, max_tokens) is the single ILMU client (httpx to ILMU_BASE_URL, model ILMU_MODEL, 60s timeout). chatpdf/media/matrix import it by name, so tests monkeypatch the binding in EACH module:

    async def fake(messages, max_tokens=600): return <string>
    monkeypatch.setattr(chat_mod, "ilmu_chat", fake)   # app.chatpdf
    monkeypatch.setattr(matrix_mod, "ilmu_chat", fake) # app.matrix
    monkeypatch.setattr(media_mod, "ilmu_chat", fake)  # app.media

(_mock_ilmu helper in test_wave4.py patches all three + research.) Failure paths use an async function that raises RuntimeError -> endpoints return 503 {"detail":"ILMU unavailable: ..."} (chat/translate) or degrade to mock/cache rows (matrix, never 500). Whisper: monkeypatch.setattr(media_mod, "transcribe_audio", fake) returning fixture segments — zero model loads in CI.

## Contract notes / deviations

- GET /api/files list implemented (contract row); upload/download endpoints added per task spec.
- POST /api/media/transcribe accepts multipart file OR ?file_id= of a workspace media file (contract allows both).
- Matrix cache invalidation: paper_sig = sorted included paper ids; second call with unchanged set returns row_source="cache" with zero extra ILMU calls (asserted in test).
- save-paper: direct PDF link (ends .pdf or arxiv /pdf/) -> httpx download (25MB cap, content-type + %PDF- magic check) stored kind=pdf; otherwise metadata stub .txt with note (PRD best-effort, tested).
- Compress: light = PyMuPDF deflate+garbage resave (no downsample); standard = raster at zoom 2.0; strong = zoom 1.5 + grayscale. before/after bytes always returned as ints. Verified on a 22MB image PDF: 22,323,850 -> light 25,216 / standard 10,362 / strong 5,153.
- Chat citations: LLM told to emit a JSON citations array; post-validation drops page out-of-range and snippets not from the real page text; empty -> fallback citation = top keyword-scored page with a real snippet from that page.
