# QA-REPORT — Wave 7: Workspace → Projects (Studex)

RUN_ID=1782240a-481d-43ba-b8b1-274a9bda1cf7

- Verifier: test-automation-engineer (Web Studio), verifikasi independen, TIDAK mengubah kode app.
- Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex (kode wave7 uncommitted di worktree, diuji apa adanya di disk).
- Kontrak acuan: docs/WAVE7-API-CONTRACT.md.
- Server 8210/3111/3112 TIDAK disentuh. Backend QA sendiri: 8212 (builder e2e) / 8213 (edge suite), UI dev 3114/3115, NEXT_DIST_DIR terpisah, user throwaway, DB sqlite terpisah per-run.

## 1. Backend pytest

Command: `cd backend && .venv/bin/python -m pytest tests -q`

Hasil: **127 passed, 1 skipped** (467 warnings, 24.98s) — sesuai baseline kontrak.

## 2. E2E builder (regresi)

Command: `/usr/local/bin/python3 scripts/qa-shots/wave7-e2e.py`

Hasil: **16/16 PASS** (login UI, auto-create workspace, new project, upload, project ask + citations, workspace ask + project_name, history persist workspace/project, mobile 390 tanpa hscroll, tablet 768, regresi /tools/research).

## 3. Edge-case suite QA independen (baru)

Skrip: scripts/qa-shots/wave7-qa-edge.py (commit da26513, `test(wave7): independent QA edge-case suite`)
Backend 8213 + UI 3115 + distDir .next-qa315w7, DB sqlite terpisah, user throwaway A & B.

| Kasus | Hasil | Bukti |
|---|---|---|
| 0 backend QA edge (8213) ready | PASS | /api/health 200 |
| 0 signup user A & B throwaway | PASS | http=201 |
| 0 setup workspace default A & B | PASS | wid A/B terpisah |
| 1A cross-user PATCH workspace → 404 | PASS | http=404 |
| 1B cross-user GET project detail → 404 | PASS | http=404 |
| 1C cross-user PATCH project → 404 | PASS | http=404 |
| 1D cross-user DELETE project → 404 | PASS | http=404 |
| 1E cross-user ask workspace (A→B) → 404 | PASS | http=404 |
| 1F cross-user ask project (A→B) → 404 | PASS | http=404 |
| 1H cross-user GET ask session (B→session A) → 404 | PASS | http=404 |
| 2A sanity: ask workspace dengan dokumen → 200 | PASS | http=200 |
| 2B ask workspace TANPA dokumen → 400 | PASS | http=400, detail="No documents in scope" |
| 2C ask project TANPA dokumen → 400 | PASS | http=400, detail="No documents in scope" |
| 3A attach file milik A ke project B → 404 | PASS | http=404, detail="File not found" |
| 4A detach (tanpa purge) → file masih di GET /api/files | PASS | detach 200, file_ada=True |
| 4B re-attach setelah detach → 201 | PASS | http=201 |
| 4C detach purge=true → file hilang dari library | PASS | purged=True, file_hilang=True |
| 5A rename project → GET detail nama baru | PASS | name="Edge QA A RENAMED" |
| 5B session lama (pre-rename) tetap render | PASS | http=200, jawaban QAEDGE ada |
| 6A DELETE project → sessions project hilang | PASS | sessions endpoint → 404 (sebelumnya 2 session) |
| 6B DELETE project → file tetap di library | PASS | file_ada=True |
| 6C session detail scope project terhapus → 404 | PASS | http=404 |
| 7A upload .exe ditolak → 400 | PASS | "Unsupported file type: .exe" |
| 7B upload .html ditolak → 400 | PASS | "Unsupported file type: .html" |
| 8A ask kedua session_id sama → result_count=2 | PASS | result_count=2, sid sama |
| 8B session project dipakai di mode workspace → 404 | PASS | http=404 (scope mismatch) |
| 9A–9C smoke visual 1280 (3 halaman) | PASS | lihat §4 |

**SUMMARY edge suite: 33/33 PASS.**

Semua cross-user mengembalikan 404 (bukan 403) — tidak ada leak keberadaan resource, sesuai kontrak §Auth/Ownership.

## 4. Smoke visual desktop 1280

Shot tersimpan di `.lead/wave7/shots/`:

- qa-w7-workspace-1280.png — /workspace (list "My Workspace")
- qa-w7-workspace-detail-1280.png — /workspace/[id] (project cards, ask workspace, session history)
- qa-w7-project-1280.png — /workspace/[id]/project/[pid] (upload, documents, project scope ask, session history)

Inspeksi visual: ketiga halaman render utuh, tanpa crash/overlap. Catatan minor (bukan blocker, tidak diubah sesuai batasan):
- Bug kosmetik pluralization: "1 documents", "1 asks", "1 results" (seharusnya singular saat count=1).
- Item sidebar "Workspace" tidak punya highlight active-state.
- Halaman detail workspace judulnya generik "Workspace", bukan nama workspace.

## 5. Verdict

**QA PASS.**

- Backend pytest: 127 passed, 1 skipped (sesuai baseline).
- E2E builder: 16/16 PASS.
- Edge-case QA independen: 33/33 PASS.
- Semua batasan terpenuhi: tidak restart 8210, tidak push, tidak deploy, tidak mengubah kode app, LANDING tidak disentuh.

Bug (minor, kosmetik — tidak memblokir merge, diserahkan ke builder/frontend):
1. Pluralization count=1 di UI workspace/project ("1 documents · 1 asks · 1 results").
2. Sidebar item "Workspace" tanpa active highlight.
3. (Sangat minor) Judul halaman detail workspace generik, tidak menampilkan nama workspace.

Tidak ada bug fungsional/security ditemukan pada scope wave7.
