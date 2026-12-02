# CONTEXT: Wave 7 penutup — verifikasi ulang F-1 backend

REPO: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex. Branch main, banyak file uncommitted — JANGAN mengubah status git.
Backend FastAPI+SQLAlchemy sqlite di backend/ (venv backend/.venv). Router wave7: backend/app/projects.py, 14 endpoint /api/workspaces..., skema 5 tabel di backend/app/db.py.
Fix F-1: NameRequest di projects.py kini punya field_validator strip+tolak kosong ("name must contain non-whitespace characters") — memengaruhi POST/PATCH workspace & project. Suite: backend/tests/test_wave7.py 26 test, total 130 passed + 1 skipped.
Run ID tugas ini: 2ae3ce5b-f0d2-4c8a-9db5-987e78856cd0 — tulis literal RUN_ID=2ae3ce5b-f0d2-4c8a-9db5-987e78856cd0 ke laporan.
Server lead jalan port 8210 — pakai port lain (8331 disarankan). Database uji: sqlite file temp baru, JANGAN pakai DB manapun yang sudah ada.
