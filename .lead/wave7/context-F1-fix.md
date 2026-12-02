# CONTEXT: Wave 7 penutup — fix F-1

REPO: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex (branch main, kerja dari root repo).
Backend: FastAPI + SQLAlchemy + sqlite, kode wave7: backend/app/projects.py (router /api, 14 endpoint), skema 5 tabel baru di backend/app/db.py (Workspace, Project, Document, AskSession, AskResult).
Tests: backend/tests/test_wave7.py (23 test, pytest run penuh baseline 127 passed). Fixture client di test_wave7.py reload modul + sqlite per-test; RESEARCH_LLM_PROVIDER=extractive offline.

## Temuan F-1 (api-tester, LOW, non-blocking — SECURITY-GATE-W7-API.md)
POST /api/workspaces/{wid}/projects dengan name="   " -> 201. Pydantic min_length=1 lolos karena "   " panjang 3, lalu .strip() di create_project (projects.py:169, `Project(workspace_id=wid, name=req.name.strip()[:200])`) menghasilkan nama kosong "".
Kelas bug sama ada di: create_workspace projects.py:122, rename_workspace projects.py:136, rename_project projects.py:183 — semuanya `.strip()[:200]` tanpa tolak hasil kosong.

## O-1 (INFO, biarkan by-design)
Nama duplikat per workspace diperbolehkan — tanpa unique constraint. Cukup didokumentasikan, JANGAN diubah.

RUN_ID: 2ae3ce5b-f0d2-4c8a-9db5-987e78856cd0 (tulis literal ke laporan).
Gerbang wave7 semua PASS: appsec (SECURITY-GATE-W7-APPSEC.md), ai-code-auditor (SECURITY-GATE-W7-AICODE.md, pytest 127 pass), api-tester 56/56 (SECURITY-GATE-W7-API.md).
Catatan sesi: server dev lead mungkin jalan di port 8210 — jangan di-restart/dimatikan.
