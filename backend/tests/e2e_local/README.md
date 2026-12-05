# RUN_ID=f589d790-9679-4e80-8164-05b346ddba11
# e2e_local — env uji lokal disposable (tenant isolation + journey)

Isi:
- run_e2e_local.py   : skrip utama (setup 2 akun + 2 tenant, journey user_a,
                       IDOR sweep dua arah, hasil ke results.jsonl).
- test_e2e_local_gate.py : wrapper pytest (marker `slow`; skip bila PG down).
- ws_files/          : file upload lokal (dibuat saat run; boleh dihapus).
- results.jsonl      : log hasil run terakhir.

## Rerun auditor (2 perintah, dari repo root)

1. Naikkan PG disposable (port 55433 — 55432 dipakai PG Homebrew di mesin dev):

   docker run -d --name studex-e2e-pg2 \
     -e POSTGRES_USER=studex -e POSTGRES_PASSWORD=studex_e2e \
     -e POSTGRES_DB=studex_e2e -p 55433:5432 postgres:16-alpine

   (container sudah ada: cukup `docker start studex-e2e-pg2`)

   Reset DB (skema dibuat ulang oleh app saat startup, create_all):

   docker exec -i studex-e2e-pg2 psql -U studex -d studex_e2e -q \
     <<'SQL'
   DROP SCHEMA public CASCADE; CREATE SCHEMA public;
   SQL

2. Jalankan sweep:

   .venv/bin/python backend/tests/e2e_local/run_e2e_local.py

   PENTING: reset DB (DROP SCHEMA / hapus file sqlite) WAJIB sebelum rerun
   e2e — user fixture 409 bila data lama tersisa (temuan auditor).

   Exit 0 = 100/100 check PASS. Tabel hasil tercetak ke stdout dan
   results.jsonl.

Via gerbang pytest: `cd backend && ../.venv/bin/python -m pytest tests/e2e_local -v`
(test skip otomatis bila PG :55433 tidak jalan; terdaftar marker `slow`).

## Akun sintetis (DB LOKAL, bukan prod)
- user_a@example.test / E2eLocal!Passw0rd — tenant A (workspace "Tenant A", project "Proj A")
- user_b@example.test / E2eLocal!Passw0rd — tenant B (workspace "Tenant B", project "Proj B")

## Env saat run
- DATABASE_URL=postgresql+psycopg://studex:studex_e2e@localhost:55433/studex_e2e
- RESEARCH_LLM_PROVIDER=extractive (deterministik, tanpa LLM berbayar)
- STUDX_AUTOPILOT_DISABLED=1, STUDX_STT_DISABLED=1, STUDX_CLEANUP_DISABLED=1

Catatan jaringan: discovery paper memakai Crossref publik; Semantic Scholar /
OpenAlex kena 429 saat pengujian (rate limit publik) — Crossref saja cukup
untuk happy path save-paper. Tidak ada data produksi yang disentuh.
