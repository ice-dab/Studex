# GOAL F4 QA putaran 2 — selesaikan 2 skenario tersisa + laporan + commit

Role: test-automation-engineer, Web Studio. Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex. Putaran 1 (log ~/workspace/deleg-logs/20261202-100808-engineering-lead-test-automation-engineer-50ec1a22.log) mencapai 25/27 PASS; screenshot .lead/wave5/shots/f4qa-*.png ada. Skrip: scripts/qa-shots/wave5-f4-e2e.py.

PERINGATAN working tree: ada tugas PARALEL lain sedang menulis kode (wave6/wave7/onboarding — backend/app/db.py, main.py, projects.py, src/app/workspace/, dsb. TERMODIFIKASI/TIDAK TERCOMMIT). JANGAN commit file mereka, JANGAN timpa. Commit kamu HANYA: scripts/qa-shots/wave5-f4-e2e.py, .lead/wave5/GOAL-F4-QA-RESULT.md, .lead/wave5/shots/f4qa-*.png. Backend 8210 + ILMU :20128 hidup (lead-owned, jangan restart). Dev server frontend: start sendiri di port 3113 (3111 korup, 3112 milik sesi lain mungkin sudah mati — cek dulu).

## Tugas

1. Selesaikan 2 skenario gagal/tersisa dari putaran 1 (kamu sendiri menandai): skenario 7 (token sampah → 401 → redirect /login; dugaanmu: perlu expect heading visible SEBELUM set_input_files + tunggu get_by_text nama file muncul) dan satu lagi (skenario PDF wait selector atau pytest backend belum dijalankan). Analisis terakhirmu di log sudah berisi rencana patch — eksekusi.
2. Jalankan full suite sampai selesai, simpan log lengkap: python3 scripts/qa-shots/wave5-f4-e2e.py > .lead/wave5/f4qa-run.log 2>&1; lalu cat ringkasannya.
3. Jalankan backend pytest: cd backend && .venv/bin/python -m pytest tests/test_wave5_f4.py -q (dan tests -q untuk regression, catat angka).
4. Tulis .lead/wave5/GOAL-F4-QA-RESULT.md — baris pertama literal RUN_ID=78b1da8f-01bb-4680-8928-00db83ef064a. Tabel per skenario PASS/FAIL + bukti (http, screenshot, JSON), temuan bug + severity, catatan mode (extractive vs ilmu — catat mode aktual server).
5. Commit LOKAL hanya file milikmu (lihat daftar di atas): "test(wave5-f4): e2e QA F4 — N/N PASS". NO push.
6. Jika skenario 7 tetap gagal setelah 2 percobaan patch, laporkan FAIL apa adanya dengan bukti console/network — jangan dipaksa PASS.

## Batasan
- Jangan bunuh/restart: uvicorn 8210, ILMU 20128, node 3111 (korup tapi milik sesi lain).
- Backup /tmp unik bertimestamp, jangan timpa milik tugas lain.
