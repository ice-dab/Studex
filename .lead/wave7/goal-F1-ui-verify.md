# GOAL: Verifikasi in-line ulang F-4 UI /workspace + integrasi (rerun QA regression inti)

Konteks: frontend wave7 di working tree uncommitted (src/app/workspace/, src/components/AskPanel.tsx, src/lib/workspace.ts, AppShell/dashboard/onboarding diff). QA e2e wave7 sebelumnya 33/33 + 16/16 PASS (laporan .lead/wave7/QA-REPORT.md), tapi fix backend F-1 baru saja menambah validasi 422 untuk nama whitespace — frontend harus tetap sehat dan jangan ada regresi di alur normal. Peran kamu VERIFIER INDEPENDEN: jangan percaya laporan, jalankan ulang.

## Verifikasi yang diminta (frontend, tanpa edit kode)
1. Baca .lead/wave7/QA-REPORT.md + skrip scripts/qa-shots/wave7-e2e.py untuk tahu cara menjalankan e2e wave7 (backend uvicorn + frontend dev Next.js port 3111 sesuai konvensi QA wave sebelumnya). JANGAN pakai NEXT_DIST_DIR default `.next` milik dev lain — pakai NEXT_DIST_DIR=.next-w7f1verify (tambah ke .gitignore bila belum) supaya build QA tidak menabrak dev server yang jalan.
2. Start backend uvicorn instance terpisah (port bebas, sqlite temp + STUDX_WORKSPACE_DIR temp baru) + frontend dev QA, lalu jalankan rerun e2e inti:
   - login/akun baru -> onboarding -> dashboard memuat tombol Workspace
   - /workspace: buat workspace/project, nama normal "  Verified  " tersimpan strip "Verified"
   - buat project, upload dokumen .md, ask question -> jawaban + citation muncul
   - error state: submit nama kosong/hanya-spasi di form UI -> frontend menampilkan error rapi (bukan crash)
   Ambil screenshot mobile+desktop minimal untuk alur create project + ask.
3. Matikan server QA setelah selesai (jangan tinggalkan proses).

## Batasan
- JANGAN edit file repo (hanya verifier). JANGAN commit/push/deploy. JANGAN restart/mati server lead 8210 dan dev server user.
- Temp files unik: /tmp/w7ui.<epoch>.* — jangan timpa milik tugas lain.

## Bukti yang dikembalikan
File .lead/wave7/F1-UI-VERIFY.md berisi baris literal `RUN_ID=2ae3ce5b-f0d2-4c8a-9db5-987e78856cd0` + hasil rerun per skenario (PASS/FAIL + screenshot path di .lead/wave7/shots/) + catatan regresi (harusnya: tidak ada).
