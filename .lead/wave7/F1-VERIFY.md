RUN_ID=2ae3ce5b-f0d2-4c8a-9db5-987e78856cd0

# F-1 INDEPENDENT VERIFY — validasi nama whitespace (backend/app/projects.py)

Tanggal: 2026-12-02 (+08)
Peran: verifier independen (test-automation-engineer). Tanpa edit kode, tanpa commit/push, tanpa sentuh server lead 8210.

## 1. Rerun pytest (env sama seperti laporan backend-engineer, provider offline via RESEARCH_LLM_PROVIDER=extractive)

Perintah: `cd backend && ./.venv/bin/python -m pytest tests/test_wave7.py -q`
Hasil aktual: `26 passed, 115 warnings in 8.75s`

Perintah: `cd backend && ./.venv/bin/python -m pytest tests/ -q`
Hasil aktual: `130 passed, 1 skipped, 479 warnings in 35.30s`

Sesuai harapan: 26 pass di test_wave7; 130 pass + 1 skip total. VERIFIED.

## 2. Curl hitung-0 (uvicorn port 8331, DB sqlite temp, workspace dir temp)

Env server uji: `DATABASE_URL=sqlite:////tmp/w7f1v.1796186360/test.db STUDX_WORKSPACE_DIR=/tmp/w7f1v.1796186360/ws RESEARCH_LLM_PROVIDER=extractive`
Start: `./.venv/bin/python -m uvicorn app.main:app --port 8331` (PID 18716) — health check GET /docs = 200.
Token disimpan di /tmp/w7f1v.1796186360/token.txt. Semua request pakai `Authorization: Bearer <token>`.

### Kasus 1 — signup user baru
Request: POST /api/auth/signup body `{"email":"w7f1v.1796186360@example.com","password":"***","name":"Verifier"}`
Response: 201 `{"token":"32b5d902d74fa134765997c686cd4868b51035e6a3b078093be23782188aa777","user_id":"cca821242be84e20ba2899c4057b83d7","email":"w7f1v.1796186360@example.com"}` (password disensor di laporan; nilai asli di repo temp tidak dicetak)
Verdict: PASS

### Kasus 2 — GET /api/workspaces
Request: GET /api/workspaces
Response: 200 `{"workspaces":[{"id":"9a3b0e3e7a5949319f6734ab08cc17aa","name":"My Workspace","created_at":"2026-12-02T04:39:52.858259","project_count":0}]}`
Verdict: PASS (wid = 9a3b0e3e7a5949319f6734ab08cc17aa)

### Kasus 3 — POST project name whitespace
Request: POST /api/workspaces/9a3b0e3e7a5949319f6734ab08cc17aa/projects body `{"name":"   "}`
Response: 422 `{"detail":[{"type":"value_error","loc":["body","name"],"msg":"Value error, name must contain non-whitespace characters","input":"   ","ctx":{"error":{}}}]}`
Verdict: PASS (harus 422 — dapat 422)

### Kasus 4 — POST workspace name whitespace
Request: POST /api/workspaces body `{"name":"   "}`
Response: 422 `{"detail":[{"type":"value_error","loc":["body","name"],"msg":"Value error, name must contain non-whitespace characters","input":"   ","ctx":{"error":{}}}]}`
Verdict: PASS (harus 422 — dapat 422)

### Kasus 5 — POST project name " ok " (strip tetap jalan)
Request: POST /api/workspaces/9a3b0e3e7a5949319f6734ab08cc17aa/projects body `{"name":" ok "}`
Response: 201 `{"id":"3a35f629aaaa48a1ac176bcd3ce110cd","name":"ok","created_at":"2026-12-02T04:39:58.344870","document_count":0,"ask_session_count":0}`
Konfirmasi GET /api/workspaces/{wid}/projects/{pid}: 200 `{"project":{"id":"3a35f629aaaa48a1ac176bcd3ce110cd","name":"ok",...},"documents":[]}`
Verdict: PASS (201 + nama tersimpan "ok", strip jalan)

### Kasus 6 — PATCH project valid
Request: PATCH /api/workspaces/9a3b0e3e7a5949319f6734ab08cc17aa/projects/3a35f629aaaa48a1ac176bcd3ce110cd body `{"name":"renamed-ok"}`
Response: 200 `{"id":"3a35f629aaaa48a1ac176bcd3ce110cd","name":"renamed-ok","created_at":"2026-12-02T04:39:58.344870","document_count":0,"ask_session_count":0}`
Verdict: PASS (harus 200 — dapat 200)

Server uji dimatikan setelah selesai (process kill PID 18716); port 8331 diverifikasi mati (curl 000/connection refused). Log server: /tmp/w7f1v.1796186360/server.log (baris: 201 signup, 200 ws, 422, 422, 201, 200 get, 200 patch, shutdown).

## 3. Inspeksi diff backend/app/projects.py

File untracked (baru), jadi `git diff` kosong. Verifikasi via pembacaan langsung file.
Perubahan terkait F-1 yang ada di file:
- Line 13: import `field_validator` ditambahkan ke `from pydantic import BaseModel, Field, field_validator`
- Line 44-50: `@field_validator("name")` `_name_not_blank` pada `NameRequest` — strip lalu tolak kosong dengan ValueError "name must contain non-whitespace characters"

Seluruh route (14 endpoint /api/workspaces...) tetap memakai NameRequest via parameter `req: NameRequest` — tidak ada perubahan logika route; validator bekerja pada level skema, otomatis berlaku untuk POST/PATCH workspace & project. Tidak ditemukan perubahan perilaku lain.

## Kesimpulan

- pytest wave7: 26 passed — SESUAI HARAPAN
- pytest total: 130 passed + 1 skipped — SESUAI HARAPAN
- curl hitung-0: 6/6 kasus PASS (2x 422 whitespace, 201 + strip, 200 patch, signup + wid)
- diff: hanya field_validator + import; logika route tidak berubah

VERDICT: F-1 fix TERKONFIRMASI (independen). Semua target verifikasi terpenuhi.
