# W19 BE — backend-report.md

## 0. Konteks

Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex (backend/). Basis: commit WIP d2911ae. Laporan inkremental; baris terakhir file ini memuat RUN_ID.

## 1. Diagnosis test_full_run_completed_versions_verify_artifacts (gagal di d2911ae)

Gejala: run macet status `running`, current_stage `search`, `stages_completed: 1`, timeout 60s.

Bukti (probe pytest + dump sqlite run_events/autopilot_runs):
- Event log: `stage_completed` "search" muncul 1x, `stage_started` "search" muncul berulang (2x dalam 15 dtk, 8x dalam 60 dtk), `completed_stages` tetap `["plan"]`.
- ProjectSource duplikat: 22 baris = 2 sumber mock x 11 re-run tahap search (test gagal menunjukkan `sources_selected: 22` — mock `_patch_network` JUGA dipatch dan terpanggil 8x; bukan jaringan nyata).

AKAR MASALAH (kode, bukan tes): `app/autopilot_worker.py` loop `_run_one`:
```
state = run.state or {}            # run.state kolom JSON, tanpa MutableDict
...
state.setdefault("completed_stages", []).append(stage)
run.state = state
db.commit()
```
`SessionLocal` pakai `expire_on_commit=False`; `run.state` adalah objek Python yang sama tiap iterasi. Setelah tahap pertama, `state = run.state` menghasilkan objek IDENTIK; `.append()` mutasi in-place; `run.state = state` assign objek yang sama ke dirinya sendiri → SQLAlchemy tidak mendeteksi perubahan (net change None) → UPDATE tidak menyertakan kolom `state` → `completed_stages` tidak pernah bertambah di DB → worker re-run tahap "search" selamanya.
Tahap "plan" lolos murni kebetulan: `run.state` masih `{}` (falsy) → `or {}` membuat dict baru → assignment `run.state = state` benar-benar mengganti objek → terdeteksi.
Bug kelas sama ada di `app/autopilot_stages.py:382-385` (`_stage_verify` menulis state.verify) dan `app/autopilot_routes.py:369-375` (`retry_stage`).

Falsifikasi: probe 4 memanggil `_stage_search` langsung — lulus 0.00s, 2 ProjectSource; probe 5/6 lewat worker thread penuh — macet di search, membuktikan bug ada di loop worker, bukan di stage/tTes.

## 2. Butir 0 — fix state tidak persisten (commit 8e29c1d)

Hipotesis OWL TERVERIFIKASI: salinan dangkal TIDAK cukup. Bukti empiris (SA 2.1.9, session `expire_on_commit=False`):
```
r.state = {"completed_stages": ["plan"]}          # ter-commit
st = dict(r.state)                                 # shallow copy
st.setdefault("completed_stages", []).append("search")  # mutasi list LAMA
r.state = st; db.commit()
# sesi baru membaca: {"completed_stages": ["plan"]}  <- TIDAK tersimpan
```
List bersarang hasil `dict()` masih objek sama dengan nilai committed; `new_dict == old_dict` untuk SQLAlchemy → UPDATE kolom `state` dilewati.

Fix dipilih: `copy.deepcopy` via helper tunggal `_copy_state()` di `app/autopilot_worker.py` (paling sederhana & konsisten — satu aturan untuk semua kunci nested; alternatif `flag_modified` menuntut import `sqlalchemy.orm.attributes` dan tetap meninggalkan mutasi-in-place berbahaya di masa depan; alternatif list-baru per kunci = 3 salinan manual yang mudah telanjur lupa saat kunci baru ditambah). Tiga lokasi diperbaiki:
- `autopilot_worker.py` `_run_one` (completed_stages/stage_results/stage_completed_at)
- `autopilot_stages.py` `_stage_verify` (state["verify"])
- `autopilot_routes.py` `retry_stage` (dict copy; hanya kunci top-level → cukup, dibuat konsisten memakai deepcopy via helper)

TES (tests/test_w19_state_persist.py, RED dulu → GREEN):
- (a) `test_completed_stages_persisted_per_stage`: setelah tahap 2, sesi DB baru membaca `completed_stages == ["plan","search"]` — GAGAL pada shallow copy (`['plan']`), hijau setelah deepcopy.
- (b) `test_stage_not_repeated`: `stage_started` tepat 8x, tanpa duplikat tahap.
- (c) `test_retry_stage_persists_state` + `test_verify_persists_state`: state tersimpan lintas sesi DB baru.
RED asli (3 failed, 91.93s): test_stage_not_repeated/test_retry_stage_persists_state/test_verify_persists_state. GREEN: 18 passed.

Batas waktu/interval worker dapat diatur (satu commit dengan butir 0):
- `WORKER_POLL_INTERVAL` (default produksi 0.5s) dan `HEARTBEAT_SECONDS` (default 5s) — keduanya module constant yang bisa di-monkeypatch; env `STUDEX_TEST_WORKER_FAST=1` (hanya dipakai tes) menurunkan keduanya ke 1ms/50ms.
- Dua bug ikutan yang muncul saat loop dipercepat (ditemukan lewat probe): (1) `_claim_next` bisa double-claim run `queued` (status belum `running` saat poll berikut) → dua thread emit seq sama → UNIQUE(run_id,seq) violation; fix: skip run yang sudah ada di `_runs`. (2) Pola tes lama memasang monkeypatch SEBELUM `make_client()` me-reload modul → patch hilang → stage memakai network nyata; fix: urutan dibalik (client dulu, baru `_patch_network`) + re-patch setelah reload kedua di test restart.
- Durasi suite `test_w19_autopilot.py`: SEBELUM 213.55s (2 failed: test_full_run, test_worker_restart) → SESUDAH 11.51s, 18/18 passed (kedua file w19). `test_pause_resume_stop` sendiri: 47s → 0.97s.

## 3. Butir 1 — ProjectSource tidak duplikat saat search diulang (commit berikut)

Kunci stabil dipilih: `doi` (ProjectSource tidak punya paper_id; DOI identitas sumber lintas-run). Sumber tanpa DOI didedup di level aplikasi pada (title, year); constraint DB = partial unique index supaya no-doi tetap boleh >1:
```
CREATE UNIQUE INDEX IF NOT EXISTS uq_project_sources_project_doi
  ON project_sources(project_id, doi) WHERE doi IS NOT NULL
```
- `app/db.py` `_ensure_unique_project_sources()` dipanggil dari `init_db()`: dedupe baris lama (simpan baris TERTUA per project_id+doi; tiebreak id) lalu buat index. Idempoten (IF NOT EXISTS; dedupe no-op saat bersih).
- `app/autopilot_stages.py` `_stage_search`: check-before-insert (existing DOIs + (title,year) tanpa DOI) — dipilih daripada upsert karena ProjectSource tidak punya natural key mutlak untuk ON CONFLICT di semua kasus.
- Tes sqlite (tests/test_w19_search_dedup.py): re-run search 3x → 2 baris (bukan 6); 2 run beda di project sama → 2 baris; migrasi DB lama (index di-drop, dup disisipkan) → init_db 2x → 1 baris tertua tersimpan + insert dup ditolak IntegrityError. RED: 3 failed → GREEN: 3 passed.
- Uji Postgres lokal 14.18 @127.0.0.1:55432 (DB sementara `studex_mig_w19b`, dibuat & di-drop; venv database-engineer psycopg 3.3.9):
```
rows after: 2
kept created_at: 2020-01-01 00:00:00+00:00
dup insert rejected OK: duplicate key value violates unique constraint "uq_project_sources_project_doi"
db dropped
```

## 4. Butir 2 (C) — flush() induk sebelum anak di projects.py (commit 3)

Fix: `backend/app/projects.py` `add_document_from_paper` (titik :611-612): `db.add(row)` (WorkspaceFile) diikuti `db.flush()` EKSKLISIT sebelum `db.add(Document(file_id=row.id, ...))`. Tanpa relationship() SQLAlchemy tidak menjamin urutan INSERT; Postgres menolak anak duluan (ForeignKeyViolation documents_file_id_fkey), SQLite tidak menegakkan FK sehingga bug tersembunyi.

Tes regresi: `tests/test_w19_from_paper_flush.py` — listener `before_cursor_execute` membuktikan urutan INSERT `workspace_files` SEBELUM `documents` + Document benar tertaut (201, file_id cocok).

Bukti RED→GREEN di Postgres 14.18 lokal @127.0.0.1:55432 (DB sementara studex_mig_w19; salinan scratch, repo tidak diubah saat uji):
- KODE TANPA flush() + DATABASE_URL=postgresql://...: `tests/test_w14_f6_grounding.py + test_w14_f7_synthesis.py` → 12 failed, 17 passed; error: `psycopg.errors.ForeignKeyViolation: insert or update on table "documents" violates foreign key constraint "documents_file_id_fkey"` (contoh: file_id=75f01917... tidak ada di workspace_files).
- KODE DENGAN flush() (fix) + PG yang sama: 29 passed.
- Tes baru di SQLite (repo): 1 passed; suite terdampak `test_w15_library_workspace.py + test_wave10.py`: 11 passed.

## 5. Butir 3 (D) — kolom naive -> timestamptz + migrasi (commit 4)

Perubahan `backend/app/db.py`:
- `_COLUMN_ADDITIONS`: `("projects","last_opened_at","TIMESTAMP")` dan `("workspaces","last_opened_at","TIMESTAMP")` -> `"TIMESTAMP WITH TIME ZONE"` (dialek-aware: SQLite menerima nama tipe apa pun, tetap jalan; Postgres tidak lagi drift vs hasil create_all).
- Fungsi baru `_ensure_timestamptz()` dipanggil dari `init_db()`: migrasi idempoten untuk kolom yang SUDAH naive di Postgres — deteksi via `information_schema.columns data_type='timestamp without time zone'`, lalu `ALTER TABLE {t} ALTER COLUMN last_opened_at TYPE timestamptz USING last_opened_at AT TIME ZONE 'UTC'`. SQLite = no-op (dialect != postgresql). ASUMSI DITULIS di komentar kode: nilai naive lama = UTC, karena app selalu menulis `_utcnow()` (aware UTC) dan kolom naive membuang offset; tidak ada server_default/now()/CURRENT_TIMESTAMP di backend/app (semua default sisi Python — pemeriksaan OWL, pg-report.md §3b).

Tes repo (sqlite): `tests/test_w19_tz_migration.py` — ADD COLUMN "TIMESTAMP WITH TIME ZONE" diterima SQLite, init_db 2x idempoten, _ensure_timestamptz no-op. 1 passed.

Uji migrasi Postgres 14.18 lokal @127.0.0.1:55432 (DB sementara `studex_mig_w19`, skrip scratch `mig_w19_tz.py`, repo asli tidak diubah):
```
before: [('projects','timestamp without time zone'), ('workspaces','timestamp without time zone')]
value before: [('w1', datetime(2026,12,3,2,0))]           # naive 02:00 (= UTC, offset dibuang)
run1:   [('projects','timestamp with time zone'), ('workspaces','timestamp with time zone')]
value run1: [('w1', datetime(2026,12,3,10,0, tzinfo KL))]  # sesi server TZ=KL -> 02:00Z = 10:00+08 ✓ nilai TERJAGA
run2 (init_db kedua): sama -> IDEMPOTEN
KL session read (SET TimeZone='Asia/Kuala_Lumpur'): 10:00+08 (aware) — instan waktu identik dengan UTC 02:00
as-UTC: 2026-12-03 02:00:00+00:00 | if old value had been KL local: 2026-12-03 10:00:00+00:00
aware write readback ('2026-12-03 02:00:00+00'): 2026-12-03 10:00:00+08:00 aware: True
```
Skenario sesi TimeZone: sebelum migrasi, nilai naive 02:00 dibaca polos (tanpa tz) dan `isoformat()` tanpa offset -> klien JS menafsir sebagai waktu lokal (geser 8 jam untuk UTC+8). Sesudah migrasi, sesi UTC membaca `02:00+00:00`, sesi KL membaca `10:00+08:00` — instan waktu sama, offset eksplisit.
AKIBAT BILA ASUMSISI SALAH (nilai lama sebenarnya waktu lokal KL 10:00): `AT TIME ZONE 'UTC'` menandai 10:00 sebagai UTC -> instan sebenarnya `10:00+00` (= 18:00 KL), geser +8 jam dari kebenaran. Bukti baris "if old value had been KL local". Mitigasi: app selalu menulis UTC (grep `_utcnow` / default Python) -> asumsi valid untuk DB Studex.
DB uji studex_mig_w19 di-drop setelah selesai (lihat §10).
