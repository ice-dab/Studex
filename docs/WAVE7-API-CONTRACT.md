# WAVE 7 — API Contract: Workspace → Project + Persisted Ask (Studex)

RUN_ID=1782240a-481d-43ba-b8b1-274a9bda1cf7
RUN_ID=7dbf9663-8919-484e-be46-14f1fae778fc

Status: FINAL (backend). Frontend wave 7 waits on this file.
Auth: semua endpoint `Authorization: Bearer <token>` (kecuali disebut lain). Tanpa token → 401.
Ownership: workspace milik user; project milik workspace milik user. Cross-user → 404 (bukan 403, tidak membocorkan keberadaan).

## 1. Skema DB baru (SQLAlchemy, `backend/app/db.py`)

Tipe generik (String/Text/DateTime(timezone=True)/JSON/Integer) — jalan di sqlite dev dan postgres (Render). Tidak ada tipe sqlite-only.

| tabel | kolom |
|---|---|
| `workspaces` | id String(32) PK (uuid hex), user_id String(32) FK users.id INDEX, name Text (dipotong 200), created_at, updated_at |
| `projects` | id String(32) PK, workspace_id String(32) FK workspaces.id INDEX, name Text, created_at, updated_at |
| `documents` | id String(32) PK, file_id String(32) FK workspace_files.id INDEX, project_id String(32) FK projects.id INDEX, created_at. UNIQUE(file_id, project_id). **Link, bukan copy**: satu file boleh muncul di >1 project (chunk retrieval workspace-mode mendedupe per file_id). |
| `ask_sessions` | id String(32) PK, user_id String(32) INDEX, scope_type String(16) ('workspace'\|'project'), scope_id String(32) (id workspace atau project), title Text (pertanyaan pertama, dipotong 120), created_at |
| `ask_results` | id String(32) PK, session_id String(32) FK ask_sessions.id INDEX, question Text, answer Text, mode String(16) ('ilmu'\|'extractive'), citations JSON (list objek citation di §4), created_at |

Migrasi: `Base.metadata.create_all` di startup hanya MENAMBAH tabel baru; kolom/tabel existing tidak diubah. Dev sqlite boleh drop-recreate untuk test (test pakai DB file terpisah). Produksi postgres: tabel baru aman ditambah tanpa downtime (expand-only); tidak ada backfill — data lama tidak tersentuh.

## 2. Endpoints

### 2.1 Workspaces

`GET /api/workspaces` → 200 `{workspaces: [{id, name, created_at, project_count}]}`.
AUTO-CREATE: bila user belum punya workspace, otomatis dibuat "My Workspace" (idempotent — panggilan berikutnya tidak menambah). Basis onboarding post-login.

`POST /api/workspaces` body `{name}` (1..200) → 201 `{id, name, created_at, project_count}`. Nama kosong → 422.

`PATCH /api/workspaces/{wid}` body `{name}` → 200 objek workspace. wid milik user lain → 404 "Workspace not found".

### 2.2 Projects

`GET /api/workspaces/{wid}/projects` → 200 `{projects: [{id, name, created_at, document_count, ask_session_count}]}`.
- document_count = jumlah row `documents` project itu.
- ask_session_count = jumlah ask_session scope_type='project', scope_id=pid.

`POST /api/workspaces/{wid}/projects` body `{name}` → 201 objek project.

`PATCH /api/workspaces/{wid}/projects/{pid}` body `{name}` → 200 objek project.

`DELETE /api/workspaces/{wid}/projects/{pid}` → 200 `{ok: true}`.
Menghapus: row project, semua link `documents` project itu, semua ask_sessions scope project itu + ask_results-nya.
**File fisik TIDAK dihapus** — file kembali "unfiled" tetap ada di library user (GET /api/files). Hapus file = detach dengan `?purge=true` atau biarkan TTL ephemeral (file tanpa project).

`GET /api/workspaces/{wid}/projects/{pid}` → 200
`{project: {id, name, created_at, document_count, ask_session_count}, documents: [{id, name, kind, size_bytes, source, paper_id, created_at}]}`.

### 2.3 Documents (link file → project)

`POST /api/workspaces/{wid}/projects/{pid}/documents` body `{file_id}` → 201 `{file_id, project_id}`.
- file_id harus milik user (404 "File not found" bila bukan).
- Sudah ter-attach → 409 "File already attached to this project".

`POST /api/workspaces/{wid}/projects/{pid}/upload` (multipart `file`) → 201 `{file_id, kind}`.
Sama whitelist ekstensi + magic-check `%PDF-` seperti POST /api/files/upload (reuse `app/workspace.py::save_file_handle`). Upload + attach sekaligus.

`DELETE /api/workspaces/{wid}/projects/{pid}/documents/{file_id}` → 200 `{ok: true, purged: false}`.
- Detach dari project ini saja; file tetap ada di library user dan di project lain (bila ter-attach di >1 project).
- `?purge=true` → juga hapus file fisik + row workspace_files + SEMUA link `documents` file itu di semua project. Response `{ok: true, purged: true}`.
- File tidak ter-attach di project ini → 404.

### 2.4 Ask (persisted, dua mode)

`POST /api/workspaces/{wid}/ask` body `{question, session_id?}` — MODE WORKSPACE:
- Retrieval BM25 (reuse `app/research_assistant.py`: doc_chunks + bm25_rank + ask_question) atas SEMUA dokumen dari SEMUA project workspace, didedupe per file_id.
- Response 200: `{session_id, answer, mode, citations}`.

`POST /api/workspaces/{wid}/projects/{pid}/ask` body `{question, session_id?}` — MODE PROJECT: hanya dokumen project itu.

Perilaku sama untuk kedua mode:
- Workspace/project tanpa dokumen ter-attach (atau semua dokumen gagal diekstrak) → 400 `{"detail": "No documents in scope"}`.
- `session_id` kosong → buat ask_session baru (title = pertanyaan dipotong 120).
- `session_id` diisi → session harus milik user DAN scope-nya cocok (workspace-mode → scope_id=wid; project-mode → scope_id=pid). Salah → 404 "Session not found".
- Setiap ask menambah satu ask_result (question, answer, mode, citations) ke session.
- Dokumen yang gagal diekstrak (pdf korup, kind tidak didukung seperti image/media) di-skip, tidak menggagalkan ask; bila hasil akhirnya kosong → 400 "No documents in scope".

Format citation (lihat §4): field `page` bawaan chunk (pdf = halaman, pptx = nomor slide), ditambah `project_id`, `project_name`, `file_id`, `file_name`.

### 2.5 Riwayat session

`GET /api/workspaces/{wid}/ask/sessions` → 200 `{sessions: [{id, title, created_at, result_count}]}` (scope workspace wid).
`GET /api/workspaces/{wid}/projects/{pid}/ask/sessions` → sama, scope project.

`GET /api/ask/sessions/{sid}` → 200
`{id, scope_type, scope_id, title, created_at, results: [{question, answer, mode, citations, created_at}]}` (urut created_at).
Session milik user lain → 404.

## 3. TTL ephemeral (perubahan pdfstudio)

`cleanup_expired_files` kini SKIP file yang punya row di `documents` — file yang ter-attach ke project = permanen sampai user menghapus (detach/purge atau delete project + purge). TTL hanya berlaku untuk file tanpa project. Isolasi disk per-user tidak berubah.

## 4. Format citation

```json
{
  "page": 2,
  "snippet": "The telescope aperture is 3.5 meters wide",
  "segment_index": 3,
  "file_id": "<32hex>",
  "file_name": "alpha.txt",
  "project_id": "<32hex>",
  "project_name": "Thesis"
}
```

`file_id`/`file_name` ditambahkan (di luar minimum kontrak) supaya citation lintas-dokumen di workspace-mode bisa dilacak ke dokumen sumber. Field selalu ada (null hanya bila chunk tidak ketemu, tidak terjadi normal).

## 5. Back-compat

Nama workspace/project duplikat dalam satu workspace diperbolehkan (tanpa unique constraint (workspace_id, name)) — by design, tidak ada insiden keamanan (lihat SECURITY-GATE-W7-API.md O-1).

`POST /api/research/ask` (wave5, single file) TIDAK berubah dan tetap jalan. Frontend lama /tools/research tidak tersentuh. GET /api/files, POST /api/files/upload tidak berubah.

## 6. Contoh respons

POST /api/workspaces/{wid}/ask:

```json
{
  "session_id": "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6",
  "answer": "extractive mode (no AI) — top matching segments from the document:\n[1] (page 1, segment 0) \"The telescope aperture is 3.5 meters wide.\"",
  "mode": "extractive",
  "citations": [
    {
      "page": 1,
      "snippet": "The telescope aperture is 3.5 meters wide.",
      "segment_index": 0,
      "file_id": "0123456789abcdef0123456789abcdef",
      "file_name": "alpha.txt",
      "project_id": "fedcba9876543210fedcba9876543210",
      "project_name": "Thesis"
    }
  ]
}
```

GET /api/workspaces/{wid}/projects/{pid}/ask/sessions:

```json
{
  "sessions": [
    {"id": "a1b2...", "title": "What is the aperture width?", "created_at": "2026-12-02T04:00:00+00:00", "result_count": 2}
  ]
}
```
