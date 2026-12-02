RUN_ID=0889b843-8a63-45a6-96d9-9864ddaf7f75

# WAVE 10 — API CONTRACT: Save Literature Paper to Project Document

Konvergensi literature screening -> workspace (audit gap G2, "cheap cut").
Paper hasil /api/search kini bisa disimpan jadi dokumen project, lalu
di-attach otomatis dan dapat di-Q&A lewat /api/workspaces/{wid}/projects/{pid}/ask.

Endpoint ini sengaja TIDAK mengambil (fetch) URL paper — `url` hanya metadata
string (menghindari jalur SSRF baru, audit risk R16). Konten harus dikirim
klien sebagai `text` atau `abstract`.

## Endpoint

POST /api/projects/{pid}/documents/from-paper

Auth: Bearer token (PBKDF2+sha256 digest, sama seperti endpoint lain).

Request body (JSON, pydantic `PaperDocumentRequest`):

| Field     | Tipe    | Wajib | Validasi |
|-----------|---------|-------|----------|
| title     | string  | ya    | 1..500 char |
| text      | string? | salah satu dari text/abstract non-kosong (setelah strip) | cap 200.000 char (413) |
| abstract  | string? | idem | idem (fallback bila text kosong) |
| authors   | string? | tidak | max 2000 |
| year      | int?    | tidak | 1500..2100 |
| venue     | string? | tidak | max 500 |
| url       | string? | tidak | max 2000 — metadata saja, TIDAK pernah di-fetch |

Prioritas konten: `text.strip()` dipakai bila non-kosong, selain itu
`abstract.strip()`. Konten ditulis ke storage sebagai file .txt
(uuid server-generated, `save_file_handle`), di-attach ke project, dan
metadata paper disimpan di kolom `workspace_files.paper_*`.

## Contoh uji nyata (server uji 127.0.0.1:8233, sqlite + workspace di luar repo)

Request:

    curl -X POST http://127.0.0.1:8233/api/projects/3d3e78e085d74eb1bf23eee7337431ab/documents/from-paper \
      -H "Authorization: Bearer <token>" -H 'Content-Type: application/json' \
      -d '{"title":"Reading comprehension in first-year students","authors":"A. Author; B. Author","year":2024,"venue":"J. Example Stud.","url":"https://example.org/paper/1","text":"Reading comprehension among first-year students was measured using a standardized assessment instrument across three cohorts."}'

Response 201:

    {"file_id":"f6030279ff964a31aa94b4d12793e4a8","project_id":"3d3e78e085d74eb1bf23eee7337431ab","name":"Reading comprehension in first-year students","kind":"txt","size_bytes":125,"source":"search_saved","paper":{"title":"Reading comprehension in first-year students","authors":"A. Author; B. Author","year":2024,"venue":"J. Example Stud.","url":"https://example.org/paper/1"}}

File di disk terverifikasi: workspace/<user_id>/<file_id>.txt (125 bytes),
row workspace_files.storage_path menunjuk file itu (non-kosong).

GET /api/workspaces/{wid}/projects/{pid} setelahnya — dokumen muncul:

    {"project":{...,"document_count":1,...},"documents":[{"id":"f6030279ff964a31aa94b4d12793e4a8","name":"Reading comprehension in first-year students","kind":"txt","size_bytes":125,"source":"search_saved","paper_id":null,"created_at":"2026-12-02T10:32:28.090017"}]}

Ask project menemukan dokumen paper (kutipan memuat file_id yang sama) —
diverifikasi di backend/tests/test_wave10.py::test_happy_path_201_document_visible_in_project.

## Error codes

| Kode | Kasus | Body contoh |
|------|-------|-------------|
| 401 | tanpa/invalid token | {"detail":"Not authenticated"} |
| 404 | project tidak ada / milik user lain (ownership chain project->workspace->user) | {"detail":"Project not found"} |
| 413 | text/abstract > 200.000 char | {"detail":"text exceeds 200000 character limit"} |
| 422 | text dan abstract kosong/whitespace | {"detail":"text or abstract must be a non-empty string"} |
| 422 | validasi pydantic (mis. title kosong/hilang, year di luar 1500..2100) | {"detail":[...loc: body.title ...]} |
| 409 | dokumen yang sama sudah attached (race uq_documents_file_project — tidak di-retry) | {"detail":"File already attached to this project"} |

## Migrasi kolom paper_* (idempoten)

Tidak ada framework migrasi (keputusan lead). `db.py`:
- kolom ORM `WorkspaceFile.paper_title / paper_authors / paper_year / paper_venue / paper_url` (nullable, tanpa default)
- `init_db()` = `create_all` + `_ensure_columns()` yang menjalankan
  `ALTER TABLE workspace_files ADD COLUMN paper_* ...` idempoten lewat
  daftar `_COLUMN_ADDITIONS` (skip bila kolom sudah ada; juga skip bila tabel
  belum ada). Aman untuk DB SQLite/Postgres lama: kolom baru nullable tanpa
  default (SQLite tidak bisa ADD COLUMN dengan non-constant default).
- Rollback: kolom bisa dibiarkan NULL — endpoint lama tidak membacanya.

## Test

backend/tests/test_wave10.py (5 test): 201 happy path (dokumen muncul di list
documents project + ask menemukannya), 404 ownership user lain, 401 tanpa
token, 422 text+abstract kosong, 413 text > 200k. Full suite dari cwd luar
repo: 150 passed, 1 skipped.

Catatan implementasi: konten memakai `save_file_handle` dengan duck-type
handle (BytesIO) — signature asli pdfstudio.py/workspace.py diverifikasi:
ia menulis file ke disk dan mengembalikan WorkspaceFile row (db=None ->
caller commit, tidak dobel-commit). `source="search_saved"`, kind txt.
