RUN_ID=studex-wave4-20261201

# Studex Wave 4 API Notes (M-A / M-B / M-C) — backend

Base: FastAPI app in backend/app/main.py, routers: pdfstudio, chatpdf, media, matrix.
Auth: all /api/* except /api/health require `Authorization: Bearer <token>` (from /api/auth/signup|login). Missing/invalid -> 401.
Conventions: errors {"detail": "..."}, ids 32-char hex (uuid4().hex), dates ISO 8601 UTC.
LLM: ILMU only (il/ilmu-glm-5.3 via 9Router localhost:20128/v1). ILMU failure on AI endpoints -> 503 {"detail":"ILMU unavailable: <ErrorType>"}; matrix degrades instead (below).
File storage: STUDX_WORKSPACE_DIR (default <repo>/backend/workspace/<user_id>/), gitignored; stored name = uuid hex + validated ext; max 25MB per file.

## Workspace files (M-B base)

POST /api/files/upload (multipart, field "file")
  - allowlist ext: pdf docx txt png jpg jpeg mp3 wav m4a mp4 (kind auto: pdf/docx/txt/image/media)
  - 201 {file_id, kind}; 400 {"detail":"Unsupported file type: ..."}; 413 {"detail":"File exceeds 25MB limit"}; 401
  - client filename sanitized (basename + [^A-Za-z0-9._ -] -> "_"); path traversal impossible (server-generated uuid name)

GET /api/files
  - 200 {files: [{id, name, kind, size_bytes, source, paper_id, created_at}]} (newest first)
  - kind: pdf|docx|txt|image|media; source: upload|generated|search_saved

GET /api/files/download/{file_id}
  - 200 FileResponse (original display name as filename); 404 (unknown id, not owner, or file missing on disk)

POST /api/files/save-paper {paper_id}
  - finds paper in caller's topic_journals
  - direct PDF link (url ends .pdf or arxiv /pdf/): downloads (httpx, 25MB cap, content-type/%PDF- check) -> 201 {file_id, kind: "pdf", note: null}
  - no direct PDF: metadata stub (title/authors/year/doi/url/prisma) -> 201 {file_id, kind: "txt", note: "No direct PDF link available — saved metadata stub as .txt (best-effort)."}
  - WorkspaceFile row: source=search_saved, paper_id set
  - 404 {"detail":"Paper not found"} (unknown or other user's paper)

## PDF Studio toolkit (M-B)

POST /api/pdf/merge {file_ids: [>=2]}  (order = input order)
  - 200 {file_id, download_url}; 400 (duplicate ids); 404 (any unknown/non-owned id); 422 (<2 ids via pydantic)
  - output registered source=generated + PdfToolJob row (operation=merge)

POST /api/pdf/split {file_id, pages: "1-3,7"}
  - page spec: comma list of N or N-M (1-based, validated against page count)
  - 200 {file_id, download_url} — exact pages only, in ascending order
  - 400 {"detail":"Bad page range: ..."} / {"detail":"Page range X out of bounds (document has N pages)"}; 404
  - PdfToolJob row (params {"pages": ...})

POST /api/pdf/compress {file_id, level: light|standard|strong}
  - light: PyMuPDF resave (deflate+garbage+clean, no image downsample)
  - standard: raster rebuild zoom 2.0; strong: zoom 1.5 + grayscale
  - 200 {file_id, download_url, before_bytes, after_bytes} (ints); 422 (bad level); 404
  - measured: 22.3MB image PDF -> light 25KB / standard 10.4KB / strong 5.2KB

POST /api/pdf/convert {file_id, target}
  - target=docx (PDF->docx via PyMuPDF text + python-docx): 200 {target, file_id, download_url}
  - target=txt: 200 {target, file_id, download_url}
  - target=images (PDF->PNG per page): 200 {target, file_ids: [id per page], file_id: null, download_url: null}
  - target=pdf (images->PDF, input kind=image): 200 {target, file_id, download_url}
  - 400 (source kind mismatch, e.g. non-PDF for docx/txt/images, non-image for pdf); 422 (bad target); 404
  - every output registered source=generated + PdfToolJob row

## Chat with PDF / translate / ELI5 (M-B AI)

Text extraction: per workspace PDF, per-page text extracted once with PyMuPDF, cached as <storage_path>.pages.json sidecar (re-extracted only if missing).

POST /api/chat/pdf/{file_id} {question, action?: "eli5", page?: int}
  - default: top-3 relevant pages by stdlib keyword-overlap scoring -> ILMU (system+user roles, context pages marked "PAGE N (data)") -> answer + citations
  - post-validation: citations with non-existent page or snippet not from real page text are dropped; if none valid -> fallback citation = top-scored page + real snippet
  - response 200 {answer, citations: [{page, text}]} — every answer carries >=1 valid page citation
  - action=eli5: ELI5 of the given page (default page 1), response shape identical, citation = that page snippet
  - 400 (not a PDF / no extractable text / eli5 page has no text); 404; 422 (bad action); 503 (ILMU down)

POST /api/chat/pdf/{file_id}/translate {direction: en_id|id_en, page?: int}
  - page optional: without -> first pages (capped 6000 chars); page out of range -> 400
  - 200 {translation}; 400; 404; 422 (direction not en_id|id_en); 503 (ILMU down)
  - academic register system prompt; page text wrapped as data (<<<...>>>)

## Media Transcriber (M-C)

POST /api/media/transcribe  (multipart file mp3|wav|m4a|mp4 <=25MB, OR query ?file_id= of a workspace media file)
  - whisper backend: mlx_whisper.transcribe, ImportError -> openai-whisper fallback
  - 2-speaker diarization: best-effort heuristic (see media.diarize — segment length vs median + question-likeness + pause gaps; deterministic; ~50 lines, documented as best-effort)
  - 201 {transcript_id, segments: [{start, end, text, speaker}]}, speaker in Interviewer|Respondent|Unknown
  - 400 (non-media / both or neither of file+file_id); 404 (unknown file_id); 413; 503 {"detail":"Transcription failed: ..."}
  - Transcript row created (segments JSON)

POST /api/media/{transcript_id}/summarize {actions: [executive_summary, key_quotes]}
  - 200 {summary, key_quotes: ["[mm:ss] quote", ...]} — parsed from ILMU answer; quote fallback = Respondent segments with timestamps
  - result stored on the Transcript row (summary + key_quotes)
  - 400 (empty transcript); 404; 422 (unknown actions); 503 (ILMU down)

POST /api/media/{transcript_id}/export {format: docx|txt}
  - transcript (speaker-labeled, [mm:ss] prefixes) + summary + key quotes -> workspace file (source=generated)
  - 200 {file_id, download_url} — docx via python-docx (this is the "send to PDF Studio" bridge: the .docx/.txt lands in the workspace and /api/pdf/convert picks it up)
  - 404; 422 (bad format)

## Literature Matrix (M-A)

POST /api/literature/matrix {topic_id, refresh?: bool}
  - rows built from the topic's PRISMA-included papers; badge = F02 rubric (score >=70 high, >=50 medium, else low)
  - extraction: one ILMU call per paper (prompt from title/authors/year/doi/journal), strict 4-line response parsed
  - caching: LiteratureMatrix row keyed by topic_id + paper_sig (sorted included ids); unchanged set + no refresh -> row_source="cache", zero ILMU calls
  - ILMU failure: serve cached (non-mock) rows; else labeled mock rows ("Demo fallback row (ILMU unavailable)") with row_source="mock" — never 500
  - 200 {rows: [{paper_id, title, authors, badge, methodology, sample, key_findings, research_gap}], row_source: llm|cache|mock}
  - 404 (unknown/non-owned topic); refresh=true forces regeneration

## Environment

- ILMU_BASE_URL (default http://localhost:20128/v1), ILMU_API_KEY, ILMU_MODEL (default il/ilmu-glm-5.3)
- STUDX_WORKSPACE_DIR (default <repo>/backend/workspace; gitignored)
- DATABASE_URL (sqlite default; postgres URL auto-rewritten to postgresql+psycopg://)

## Test/verification summary

python3 -m pytest backend/tests/ -q -> "63 passed, 1 skipped, 114 warnings in 15.78s" (wave4: 33 tests, all offline: ILMU mocked, whisper monkeypatched, real tiny PyMuPDF PDFs)
python3 backend/scripts/smoke_wave4.py -> "SUMMARY: 20/20 PASS" (offline; STUDX_LIVE=1 for live ILMU)
