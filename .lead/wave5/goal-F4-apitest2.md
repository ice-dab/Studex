# GOAL F4 API TEST — ULANGAN (attempt 1 gagal env: API key profil invalid, tidak ada artefak)

Role: api-tester (Web Studio, gerbang keamanan). Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex. ATTEMAT 1 (log ~/workspace/deleg-logs/20261202-105155-lead-api-tester-ce8cdae8.log) gagal sebelum menghasilkan apa pun: error API key provider. Tugas sama seperti goal .lead/wave5/goal-F4-apitest.md (baca dulu — kontrak lengkap di sana). Ringkasan: black-box test endpoint POST http://127.0.0.1:8210/api/research/ask + pendukung upload/download/cleanup; paket: kontrak skema, error mapping (401/404/4xx bukan 500), isolasi 2 akun, perf kasar (dok besar <30s), no-spending, 20 ask beruntun.

Environment: backend 8210 live (lead-owned, JANGAN restart), ILMU :20128 hidup (server tanpa key → mode extractive, diharapkan). Signup akun QA sendiri. JANGAN commit/ubah kode (working tree ada tugas paralel wave6/wave7).

Bukti: laporan .lead/wave5/API-TEST-F4.md — baris pertama literal RUN_ID=78b1da8f-01bb-4680-8928-00db83ef064a; verdict GATE: PASS|FAIL per paket, tabel http+JSON, temuan (ID, severity), path script. Bila tool profile error lagi, tulis laporan dengan hasil curl manual yang tetap lengkap — jangan kirim laporan kosong.
