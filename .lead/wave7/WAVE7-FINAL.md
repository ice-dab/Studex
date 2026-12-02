# WAVE7-FINAL — Laporan Akhir Wave 7: Workspace → Project Model

RUN_ID=2ae3ce5b-f0d2-4c8a-9db5-987e78856cd0
Tanggal: 2026-12-02 | Lead: engineering-lead (Web Studio) | Status: SELESAI (menunggu approval commit dari sir)

## 1. Ringkasan

Wave 7 mengubah model data Studex dari file library flat menjadi hierarki workspace → project, menambah ask ter-persist (session + results) dengan retrieval lintas-project, dan UI /workspace. Kode backend dan frontend lengkap, lulus 3 gerbang keamanan + QA independen, fix F-1 diterapkan dan diverifikasi ulang, semua di-commit lokal. Tidak ada push/deploy.

## 2. Skema DB (5 tabel baru, backend/app/db.py)

| Tabel | Kolom kunci | Catatan |
|---|---|---|
| workspaces | id PK, user_id FK users.id | auto-create "My Workspace" idempotent saat GET /api/workspaces |
| projects | id PK, workspace_id FK workspaces.id | |
| documents | id PK, file_id FK workspace_files.id, project_id FK projects.id | UNIQUE(file_id, project_id) = uq_documents_file_project (db.py:252) |
| ask_sessions | id PK, user_id FK, scope_type, scope_id, title | persist per user |
| ask_results | id PK, session_id FK ask_sessions.id | riwayat jawaban per session |

Ownership chain: workspace.user_id == user; project.workspace_id == wid; cross-user = 404 (OWASP-compliant, semua jalur diverifikasi).

## 3. Endpoint (backend/app/projects.py, 14 route prefix /api)

- GET /workspaces — auto-create idempotent
- POST /workspaces (201) · PATCH /workspaces/{wid}
- GET /workspaces/{wid}/projects
- POST /workspaces/{wid}/projects (201) · PATCH/DELETE /workspaces/{wid}/projects/{pid}
- GET /workspaces/{wid}/projects/{pid} (detail + documents + counts)
- POST /workspaces/{wid}/projects/{pid}/documents (attach, 409 bila duplikat)
- POST /workspaces/{wid}/projects/{pid}/upload (201; 400/409/413 sesuai validasi)
- DELETE /workspaces/{wid}/projects/{pid}/documents/{file_id}
- POST /workspaces/{wid}/ask (workspace-mode, lintas project)
- POST /workspaces/{wid}/projects/{pid}/ask (project-mode)
- GET /workspaces/{wid}/ask/sessions · GET /workspaces/{wid}/projects/{pid}/ask/sessions
- GET /ask/sessions/{sid}

Citations memuat provenance penuh: page, snippet, segment_index, file_id, file_name, project_id, project_name. Validasi nama (fix F-1): NameRequest field_validator strip + tolak whitespace-only → 422 "name must contain non-whitespace characters" (projects.py:44-50).

Kontrak lengkap: docs/WAVE7-API-CONTRACT.md.

## 4. UI routes (frontend)

- /workspace — list workspace + create/rename
- /workspace/[id] — project list + workspace-mode ask (AskPanel)
- /workspace/[id]/project/[pid] — project detail, upload/attach dokumen, project-mode ask, session history
- Integrasi: AppShell nav, dashboard link Workspace, onboarding pre-create workspace, i18n EN/ID lengkap (src/i18n/index.tsx), klien API src/lib/workspace.ts, komponen src/components/AskPanel.tsx.

## 5. Hasil gerbang keamanan (semua PASS)

| Gerbang | Hasil | Bukti |
|---|---|---|
| appsec-engineer | PASS 22/22 — tidak ada HIGH/CRITICAL; sisanya hardening (M2) | .lead/wave7/SECURITY-GATE-W7-APPSEC.md |
| ai-code-auditor | PASS — tidak ada temuan HIGH/CRITICAL; pytest 127 passed (pre-fix; post-fix 130 passed + 1 skipped) | .lead/wave7/SECURITY-GATE-W7-AICODE.md |
| api-tester | PASS 56/56 — 1 temuan minor F-1 (LOW) + observasi O-1 (INFO); dieksekusi via dispatch OWL langsung (401 router lama di rantai lead, sudah tidak berlaku) | .lead/wave7/SECURITY-GATE-W7-API.md |
| test-automation-engineer (QA) | 33/33 + 16/16 PASS; rerun pasca-F-1: 17/17 PASS, 0 regresi | .lead/wave7/QA-REPORT.md, .lead/wave7/F1-UI-VERIFY.md |

Fix F-1: backend/app/projects.py NameRequest field_validator + 3 test baru (TDD RED→GREEN). Verifikasi ulang independen: 130 passed + 1 skipped, curl 6/6 (422 whitespace, 201+strip, 200 patch) — .lead/wave7/F1-VERIFY.md, .lead/wave7/F1-FIX-REPORT.md.

Temuan tersisa non-blocking (dari gerbang, untuk commit berikutnya):
- W7-01 MEDIUM: orphan AskSession saat ask gagal-400 (validasi docs setelah commit session) — projects.py:344-349
- W7-02 MEDIUM: TOCTOU attach → 500 di multi-worker Postgres (catch IntegrityError → 409) — projects.py:243-247
- W7-03..W7-09 LOW/INFO: i18n key topic.year untuk label Page, maxLength UI 500 vs kontrak 2000, loadSessions menelan error, dua-commit upload, dead key, stale docstring, UX detach TTL.
- F-1 sudah FIXED (commit final); O-1 nama duplikat per workspace = BY DESIGN, didokumentasikan di docs/WAVE7-API-CONTRACT.md §5.

## 6. Commit

- e03b5e3 feat(wave7): REST contract + DB schema (backend wave awal)
- da26513 test(wave7): independent QA edge-case suite
- <HASH-FINAL> feat(wave7): workspace->project model + persisted ask + cross-project retrieval + UI /workspace (termasuk fix F-1) — hash aktual tertera di git log; lead mengisi saat laporan ini dibuat final. Daftar file: backend/app/projects.py, backend/app/db.py, backend/app/main.py, backend/app/pdfstudio.py (TTL project files permanent), backend/tests/test_wave7.py, src/app/workspace/**, src/components/AskPanel.tsx, src/lib/workspace.ts, src/app/dashboard/page.tsx, src/app/onboarding/page.tsx, src/components/AppShell.tsx, src/i18n/index.tsx, docs/WAVE7-API-CONTRACT.md, scripts/qa-shots/wave7-e2e.py, .lead/wave7/*.
- Status git: semua kode wave7 committed lokal. TIDAK ADA push (butuh approval sir — batas wewenang lead).

## 7. Catatan duplikat commit onboarding (c06bff3 vs 92662fe)

Diverifikasi: BUKAN duplikat — dua commit saling melengkapi (git diff c06bff3..92662fe -- src/app/onboarding/page.tsx = 0 line; yang berbeda: 92662fe menambah i18n "Step of 3", shots onb3-*.png, perbaikan skrip qa-shots, dan docs/WAVE7-API-CONTRACT.md yang berbeda konteks). git merge-base --is-ancestor c06bff3 92662fe = true. Keputusan: DIBIARKAN, tidak ada squash/revert — squash akan menghapus bukti QA (shots + i18n fix) yang terikat ke 92662fe.

## 8. Keputusan tool lama

- /tools/pdf (pdfstudio) — tidak dihapus; endpoint GET /api/files, POST /api/files/upload tetap dipakai wave7 sebagai unfiled library. Perubahan pdfstudio.py hanya mengecualikan file yang ter-attach ke project dari TTL cleanup (documents row melindungi file, pdfstudio.py:518).
- /tools/research (wave5) — dibiarkan jalan, tidak tersentuh; POST /api/research/ask tetap back-compat (kontrak §5). Ditetapkan wave sebelumnya: deprecated secara bertahap, tidak ada removal di wave7.

## 9. Sisa pekerjaan (prioritas)

1. W7-02: catch IntegrityError → 409 di attach/upload (wajib SEBELUM deploy Postgres multi-worker).
2. W7-01: validasi docs sebelum commit AskSession.
3. W7-03/04/05: polish UI (i18n Page label, maxLength 2000, error state loadSessions).
4. Quota upload per user (M2 appsec hardening).
5. Token masih localStorage (hardening: httpOnly cookie — butuh keputusan sir).
6. Fitur open sebelumnya: STT, OCR, LLM F4 non-extractive provider, deploy.

## 10. Rekomendasi deploy (BUTUH APPROVAL SIR — tidak dieksekusi)

- Backend: Render (FastAPI + uvicorn; DATABASE_URL Postgres — migrasi dari sqlite dev; jalankan fix W7-02 dulu).
- Frontend: Vercel (Next.js; NEXT_PUBLIC_API_BASE_URL → URL backend Render; CORS whitelist update di main.py).
- Prasyarat: W7-02 fixed, secrets via env Render/Vercel, WAVE7-API-CONTRACT.md sebagai baseline API.

## 11. Artefak bukti (semua ada di disk)

.lead/wave7/: SECURITY-GATE-W7-APPSEC.md, SECURITY-GATE-W7-AICODE.md, SECURITY-GATE-W7-API.md, QA-REPORT.md, F1-FIX-REPORT.md, F1-VERIFY.md, F1-UI-VERIFY.md, shots/ (termasuk f1v-* pasca-fix), api-logs/. Goal/context briefs: goal-F1-fix.md, context-F1-fix.md, goal-F1-verify.md, context-F1-verify.md, goal-F1-ui-verify.md, context-F1-ui-verify.md, contract-*.json.
