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

## 6. Butir 4 (A) — tahap-6 verifikasi sitasi (commit 5..)

ARTI VERIFIED (didokumentasikan di docstring `_classify_per_source` dan `_stage_verify`): verified = 'DOI terdaftar di Crossref/OpenAlex' (respons 200 + JSON valid). BUKAN klaim bahwa sitasi/klaim isi cocok dengan paper yang dikutip.

A1 — status hasil per sumber (`_classify_per_source`, input = (status, json) Crossref + OpenAlex):
- verified | retracted | no_doi | missing | uncertain | invalid_doi
- ATURAN: retracted bila SALAH SATU layanan menyatakan (prioritas tertinggi). verified bila ada 200+JSON-valid. missing HANYA 404/404. 404+5xx, 404+timeout, 3xx, JSON rusak, 429 habis retry, layanan down, budget habis = uncertain (tidak ada layanan memberi jawaban pasti).

A2 — RETRACTED (field nyata per OWL):
- Crossref GET /works/<doi>: `message['updated-by']` list objek; HANYA `type=='retraction'` dihitung ('correction' dll tidak). Sinyal tambahan tidak sendirian: `message['title'][0]` diawali 'RETRACTED:'.
- OpenAlex GET /works/doi:<doi>: boolean top-level `is_retracted`.
- Retracted -> dibuang dari draf (marker [Jn] -> [unsupported], baris referensi dibuang) + event claim_checked status retracted.
- Kontrol: 10.1038/nature14539 is_retracted False (test_control_doi_not_retracted); DOI retracted uji: 10.1016/S0140-6736(97)11096-0.

A3 — NO_DOI TIDAK dibuang diam-diam: tetap di draf, marker body `[J3 — tidak dapat diverifikasi otomatis]`, baris referensi ditambah ` — [tidak dapat diverifikasi otomatis].` Dihitung terpisah di event review_ready (field no_doi) dan methods.verification_summary (no_doi, uncertain, retracted, missing, invalid_doi, verified). uncertain: marker diganti [unsupported] + dihitung sebagai uncertain (tidak pernah verified). invalid_doi TIDAK PERNAH masuk draf.

A4 — batas waktu/konkurensi/cache/laju:
- per request timeout 8 dtk (VERIFY_TIMEOUT); budget total tahap-6 60 dtk (VERIFY_BUDGET, deadline loop.time; sumber belum dicek saat budget habis = uncertain); asyncio.Semaphore(5) (VERIFY_CONCURRENCY); cache per DOI dalam satu run (satu future per DOI unik — DOI sama = 1 panggilan, dibagi semua sumber).
- Sopan: User-Agent 'Studex/1.0 (mailto:aisdev9@gmail.com)' semua request; OpenAlex param mailto; 429 dihormati: maks 1 retry, tunggu min(Retry-After, 5) dtk, selebihnya uncertain (test_429_retry_after_honored, test_429_persistent_uncertain).

Benchmark A4 (scripts/bench_w19_verify.py; 40 sumber, mock latensi realistis Crossref ~300ms / OpenAlex ~200ms, ~30%/25% 404, 2 DOI 5xx lambat 3 dtk; nol jaringan nyata; MockTransport async):
```
N sources: 40 unique DOIs checked: 40
per-request p50: 0.302s  p95: 0.308s        (max = 3.0s DOI 5xx lambat)
BARU (konkuren 5, budget 60s) wall: 2.32s
LAMA (sekuensial) wall: 11.33s             -> ~4.9x lebih cepat
BARU statuses: {'verified': 34, 'missing': 6}
LAMA statuses: {'verified': 37, 'missing': 3}
```
(selisih status: RNG per-DOI; jalankan 2x konsisten: 2.32s vs 11.33-11.35s)

A5 — tests/test_w19_citation_verify.py (25 tes, mock httpx.MockTransport via `_TRANSPORT_OVERRIDE`, NOL jaringan nyata): (1) invalid_doi tidak pernah di draft.md artifact; (2) semua timeout -> uncertain bukan verified, tidak ada di draf sebagai terverifikasi, methods.summary uncertain=1/verified=0; (3) 5xx kedua -> uncertain; (4) JSON rusak 200 (kedua layanan) -> uncertain; (5) redirect 302 -> uncertain; (6) 404/404 -> missing; (7) retracted via OpenAlex saja / Crossref saja -> dibuang + event claim_checked retracted (+ kontrol: correction tidak dihitung, kontrol non-retracted verified); (8) no_doi tetap di draf dengan penanda + review_ready.no_doi=1 + verification_summary.no_doi=1; (9) cache DOI sama 2 sumber = 1 panggilan per layanan; (10) budget habis -> sisanya uncertain, stage selesai < batas (assert el < 60; budget 0 -> 0 request); (11) 429 Retry-After dihormati (2 panggilan, tunggu min(RA,5)) + 429 persisten -> uncertain.

UJI SENSITIVITAS WAJIB (scripts/sens_w19.py — patch sementara `_classify_per_source` agar verified saat layanan down):
```
baseline=PASS: (2) all-timeout -> status uncertain, NOT verified -> uncertain   (exit 0)
broken=FAIL:   (2) all-timeout -> status uncertain, NOT verified -> 'verified'  (exit 1)
```
Tes (2) GAGAL pada kode yang di-patch broken, hijau pada baseline; kode dikembalikan (git diff bersih dari patch sens).

Catatan: BUTIR A dipecah — commit ini: status+retracted+no_doi+invalid_doi+uncertain+missing (A1-A3) + tes A5 + uji sensitivitas. Konkurensi/budget/cache/laju + benchmark = bagian commit ini juga (A4, satu kesatuan _verify_all). Suite lama w19 tetap hijau (21 passed).

## 7. Butir B — state run di DB, tanpa disk lokal (commit 'test')

Verifikasi (kode sudah benar dari butir 0/1; tes baru memakuinya):
- Semua state = kolom DB: autopilot_runs.state (JSON), run_events (RunEvent, LargeBinary payload JSON), draft_versions (content Text), artifacts (content LargeBinary). TIDAK ada file state run di disk (grep open/write/json.dump di autopilot_worker/stages/routes = hanya csv StringIO + hashlib).
- tests/test_w19_state_db_only.py:
  - test_no_local_state_files: run completed -> baris DB (run.state non-null, >=8 events, >=2 versions, >=4 artifacts) + walk STUDX_WORKSPACE_DIR: 0 file run/event/artifact/draft.
  - test_running_without_worker_interrupted_on_startup: run 'running' (3 tahap di state DB) tanpa worker -> startup worker baru: notice 'run interrupted (process restart)', resume dari tahap ke-4, selesai 8 tahap, tanpa re-run plan/search.
- 2 passed (sqlite).
