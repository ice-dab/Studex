# GOAL: Verifikasi in-line ulang fix F-1 (validasi nama whitespace) — rerun penuh + konfirmasi bukti

Konteks: backend-engineer barusan memperbaiki F-1 di backend/app/projects.py (field_validator di NameRequest) + 3 test baru di backend/tests/test_wave7.py. Fix sudah lolos: 130 passed + 1 skipped. Peran kamu VERIFIER INDEPENDEN: jangan percaya laporan, jalankan ulang sendiri.

## Verifikasi yang diminta (backend, tanpa edit kode)
1. cd backend && ./.venv/bin/python -m pytest tests/test_wave7.py -q — catat jumlah pass. Lalu suite penuh tests/ — catat jumlah pass. Harapan: 26 pass di test_wave7, 130 pass + 1 skip total. Provider offline (fixture set RESEARCH_LLM_PROVIDER=extractive).
2. Buat skrip curl hitung-0 mini: start uvicorn instance terpisah port 8331 + DATABASE_URL sqlite temp file baru + STUDX_WORKSPACE_DIR temp baru (JANGAN sentuh server lead port 8210), lalu:
   - signup user baru -> token
   - GET /api/workspaces -> wid
   - POST /api/workspaces/{wid}/projects {"name":"   "} -> HARUS 422
   - POST /api/workspaces {"name":"   "} -> HARUS 422
   - POST project {"name":" ok "} -> 201 dan nama tersimpan "ok" (strip tetap jalan)
   - PATCH project valid -> 200
   Matikan server uji setelah selesai.
3. Cek diff: git diff backend/app/projects.py (untracked → bandingkan dengan pemahaman). Konfirmasi hanya validator + import field_validator yang ditambah; tidak ada perubahan logika route lain.

## Batasan
- JANGAN edit file apa pun di repo (kamu hanya verifier). JANGAN commit/push/deploy. JANGAN restart server lead 8210.
- Jika butuh file temp, pakai /tmp/w7f1v.<epoch>.* unik bertimestamp — jangan timpa file /tmp milik tugas lain.

## Bukti yang dikembalikan
File .lead/wave7/F1-VERIFY.md berisi baris literal `RUN_ID=2ae3ce5b-f0d2-4c8a-9db5-987e78856cd0` + hasil pytest (angka aktual) + log curl asli (request/response per kasus) + verdict PASS/FAIL per kasus 422/201.
