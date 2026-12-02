# GOAL: Fix F-1 (api-tester, LOW) — validasi nama whitespace di wave7, RED dulu

Target akhir: POST/PATCH dengan name="   " (hanya spasi) mengembalikan 422, bukan 201/200 dengan nama string kosong.

## Lingkup (HANYA backend, satu perbaikan kelas)
1. RED dulu: tambah test di backend/tests/test_wave7.py yang mengharapkan 422 untuk:
   - POST /api/workspaces/{wid}/projects dengan {"name": "   "}
   - PATCH /api/workspaces/{wid}/projects/{pid} dengan {"name": "   "}
   - POST /api/workspaces dengan {"name": "   "} (kelas bug sama: create_workspace dan rename_workspace juga .strip() tanpa validasi)
   Jalankan test, pastikan GAGAL (RED) — simpan output RED sebagai bukti.
2. Fix: validasi di Pydantic NameRequest (backend/app/projects.py, kelas NameRequest ~baris 42), bukan per-route — tambahkan field_validator yang strip lalu raise ValueError bila kosong (pesan: "name must contain non-whitespace characters"). Semua pemakai NameRequest (create/rename workspace + project) tercakup otomatis.
3. GREEN: jalankan ulang backend/tests/test_wave7.py — test baru lulus, 0 regresi (baseline: 127 passed + skipped via backend/tests/ run penuh yang sudah ada di venv).
4. Catat O-1 sebagai by-design di docs/WAVE7-API-CONTRACT.md: satu paragraf pendek "Nama workspace/project duplikat dalam satu workspace diperbolehkan (tanpa unique constraint (workspace_id, name)) — by design, tidak ada insiden keamanan (lihat SECURITY-GATE-W7-API.md O-1)". JANGAN tambah constraint.

## Batasan
- JANGAN sentuh file selain: backend/app/projects.py, backend/tests/test_wave7.py, docs/WAVE7-API-CONTRACT.md.
- JANGAN commit, JANGAN push, JANGAN deploy. Working tree dibiarkan uncommitted — lead yang commit.
- JANGAN restart server/gateway lead (port 8210). JANGAN tulis ke /tmp kecuali backup unikmu sendiri.
- Jika perlu backup file sebelum edit, pakai nama unik bertimestamp: /tmp/w7f1.<epoch>.orig — dilarang menimpa file backup milik tugas lain.
- Test run: pakai venv python yang ada di repo (backend venv/uvicorn yang dipakai wave7), provider offline RESEARCH_LLM_PROVIDER=extractive default dari fixture.

## Bukti yang dikembalikan
- File .lead/wave7/F1-FIX-REPORT.md berisi: baris literal `RUN_ID=2ae3ce5b-f0d2-4c8a-9db5-987e78856cd0`, diff ringkas fix, output pytest RED lalu GREEN (paste, termasuk angka passed), konfirmasi 0 file lain berubah (git status).
- File test baru harus ada nyata di backend/tests/test_wave7.py (ditambah, bukan ditimpa isinya).
