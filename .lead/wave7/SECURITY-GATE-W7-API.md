# API-GATE — Studex Wave 7 (Workspace/Project Endpoints)

RUN_ID=ef96a3c2-46ac-4fb0-a86e-a9f3a265491e
Tester: API Tester (Security division, IC)
Tanggal: 2026-12-02
Server uji: uvicorn 127.0.0.1:8313 / 8314 (port bebas, instance terpisah), DATABASE_URL sqlite temp (/tmp/w7api3, /tmp/w7api4), STUDX_WORKSPACE_DIR temp. Backend 8210 (milik lead) TIDAK disentuh, tidak direstart. Landing page tidak disentuh. No push, no deploy.

Metode: black-box hitung-0 via curl (log asli per request di `api-logs/`). Provider LLM: RESEARCH_LLM_PROVIDER=extractive (offline, deterministik). Fase A = fungsional/auth/edge (43 request log). Fase B = TTL reaper (STUDX_FILE_TTL_HOURS=0.0003 via env, murni API).

## Verdict akhir: PASS (dengan 1 catatan non-blocking)

56 kasus: 56 PASS efektif; 0 FAIL blocking. 1 temuan minor (F-1, low) + 1 observasi desain (O-1, info).

## Ringkasan per kelompok

### W7-1 Signup/Login + Workspace CRUD — PASS
- signup u1/u2 -> 201 + token (log: api-logs/api-curl-phaseA.log)
- GET /api/workspaces (auto-create "My Workspace", idempotent) -> 200
- POST /api/workspaces {"name":"Side WS"} -> 201; PATCH rename -> 200; list 2 entri -> 200

### W7-2 Project CRUD + cross-user (2 user) — PASS
- POST project x2 -> 201; GET list (count=2) -> 200; PATCH rename -> 200; GET detail -> 200
- Cross-user u2 -> u1 resource: list/detail/patch/delete/upload/ask SEMUA 404 (detail "Workspace not found"/"Project not found" — 404 mengaburkan keberadaan, benar secara OWASP)

### W7-3 Upload dokumen ke project — PASS
- upload .md ke project1, .md ke project2, .pdf (valid) ke project1 -> 201 semua
- project detail menampilkan documents=2
- 400: .exe (Unsupported file type), fake .pdf (magic %PDF- salah -> "Invalid or corrupted PDF")
- 413: file 26MB -> "File exceeds 25MB limit" (limit terkonfirmasi 25MB, workspace.py:20)
- 409: attach file yang sudah ter-attach -> "File already attached to this project"

### W7-4 Ask project-mode / workspace-mode — PASS
- POST /projects/{pid}/ask -> 200, session_id, mode=extractive, citations berisi SEMUA kunci wajib: page, snippet, segment_index, file_id, project_id, project_name (juga file_name). Contoh asli (log):
  {"page":1,"snippet":"The telescope aperture is 3.5 meters wide. ...","segment_index":0,"file_id":"792f...","file_name":"alpha.md","project_id":"4fde...","project_name":"Thesis Alpha Renamed"}
- Workspace-mode lintas 2 project: sitasi menyebut project_name dari KEDUA project ("Thesis Alpha Renamed","Thesis Beta") — kontrak provenance lintas project terpenuhi
- Session persist: ask kedua dengan session_id -> 200; GET /ask/sessions/{sid} -> results=2 (riwayat utuh)
- Negative: scope kosong -> 400 "No documents in scope"; session dipakai di scope lain -> 404 "Session not found"; u2 baca session u1 -> 404

### W7-5 Delete project — PASS
- DELETE project -> 200 {"ok":true}; GET project -> 404; session project tsb -> 404
- File fisik TIDAK terhapus: GET /api/files/download/{fid} -> 200 setelah project dihapus (kembali ke library unfiled, sesuai docstring projects.py:193)

### W7-6 TTL: file liar vs file project — PASS (fase B, server terpisah TTL 0.0003 jam)
- Pre-cleanup: 3 file 200 (project, liar murni, liar-yang-di-attach)
- POST /api/files/cleanup -> deleted=1
- Post-cleanup: file LIAR murni -> download 404 (terhapus); file PROJECT -> 200; file liar yang sudah di-attach ke project -> 200 (row Document melindunginya, pdfstudio.py:518)
- Cleanup kedua -> deleted=0 (idempotent)
- Ask dengan file project masih 200 pasca-cleanup (konten utuh)

### Auth (401) — PASS
- GET /workspaces, POST projects, upload, ask tanpa token -> 401 semua

### Edge nama — PASS (1 catatan)
- nama duplikat -> 201 (tidak ada unique constraint — lihat O-1)
- nama 250 char -> 422 (max_length 200)
- nama unicode (プロジェクト Ünïcode 🚀) -> 201 tersimpan utuh
- nama kosong -> 422 (min_length 1)
- nama spasi "   " -> 201 — LIHAT F-1

## Temuan

F-1 (LOW, non-blocking): POST /api/workspaces/{wid}/projects dengan name="   " (spasi) -> 201. Pydantic min_length=1 lolos karena "   " panjang 3, lalu .strip() di create_project menghasilkan nama kosong "". Baris projects.py:169: `Project(workspace_id=wid, name=req.name.strip()[:200])`. Dampak: project bernama string kosong di UI. Fix 1 baris: validasi `req.name.strip()` di pydantic validator atau di route sebelum insert.

O-1 (INFO, by-design?): nama project/workspace duplikat dalam 1 workspace diperbolehkan (201). Tidak ada constraint unique (workspace_id, name). Jika produk ingin nama unik per workspace, tambah constraint; kalau tidak, biarkan — tidak ada insiden keamanan.

## Bukti
- Log curl asli per request: .lead/wave7/api-logs/api-curl-phaseA.log (43 request/response), api-curl-phaseB.log (TTL)
- Ringkasan PASS/FAIL mesin: .lead/wave7/api-logs/phaseA.out (47 PASS / 1 FAIL), phaseB.out (9 PASS / 0 FAIL). Satu-satunya FAIL adalah kasus "nama spasi" yang memang temuan F-1 (status aktual 201, ekspektasi tester 422) — bukan kegagalan harnes.
- Skrip test: ~/.hermes/profiles/api-tester/cache/scratch/w7_api_phaseA.sh, w7_api_phaseB.sh

## Status rilis wave7 endpoint workspace/project: GO dari sisi API gate.

Konteks gate: appsec PASS (22/22), ai-code-auditor PASS (pytest 127 passed) — tidak diulang di sini; laporan ini hanya scope API hitung-0.
