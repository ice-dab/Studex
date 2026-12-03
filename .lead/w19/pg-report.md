# W19 — Uji suite tes terhadap Postgres 14 lokal (read-only terhadap kode produksi)

Env: PostgreSQL 14.18 @127.0.0.1:55432, DB `studex_test_suite` (createdb dari /opt/homebrew/opt/postgresql@14/bin), SQLAlchemy 2.1.9, psycopg3, Python 3.14.4.
Metode: rsync backend -> ~/.hermes/profiles/database-engineer/cache/scratch/studex/backend (repo asli TIDAK diubah). Di salinan: semua `sqlite:///{tmp_path}/test*.db` di tests/*.py diganti env `STUDEX_PG_URL`; fixture autouse di conftest salinan menjalankan `DROP SCHEMA public CASCADE; CREATE SCHEMA public` sebelum tiap tes (skema bersih per tes). Kode app tidak diubah.
Catatan: tes `test_migration_adds_columns_to_old_users_table` (test_w17_profile.py:181) tetap SQLite (pakai modul sqlite3 langsung) — 1 tes itu tidak diuji di PG; digantikan uji migrasi PG manual di bagian 2. 1 tes skip bawaan.

## 1. Hasil suite penuh di Postgres

Run A (apa adanya, kode app asli): `22 failed, 266 passed, 1 skipped in 104.89s`
Run B (kode app asli + 1 baris patch SEMENTARA di salinan): `288 passed, 1 skipped in 99.30s`

Run A gagal 22 tes, SEMUA akar masalah sama:
  psycopg.errors.ForeignKeyViolation: insert or update on table "documents" violates foreign key constraint "documents_file_id_fkey"
  DETAIL: Key (file_id)=(...) is not present in table "workspace_files".

Akar: backend/app/projects.py:611-612 (endpoint POST /api/projects/{pid}/documents/from-paper, fungsi add_document_from_paper):
    db.add(row)                                   # WorkspaceFile, line 611
    db.add(Document(file_id=row.id, project_id=pid))   # line 612
    db.commit()
  Satu flush, tanpa relationship() antara Document dan WorkspaceFile -> urutan INSERT tidak dijamin; Document di-INSERT sebelum WorkspaceFile. SQLite tidak menegakkan FK (PRAGMA foreign_keys off) sehingga bug tersembunyi. Di Postgres/Neon produksi endpoint ini 500 (IntegrityError). Efek: from-paper = fondasi Library -> semua alur library/paper-AI/grounding/synthesis rusak di PG.
Perbaikan (TIDAK diterapkan ke repo; hanya diuji di salinan): `db.add(row); db.flush()` di line 611 -> Run B hijau 288/288. Alternatif: db.flush() setelah add(row), atau relationship().
Tes terdampak (22):
  test_w14_f5_paper_ai.py (5): test_paper_ai_endpoint_extractive_mode, _cache_idempotent, _404_other_user, _llm_path_used_when_key_and_json, _llm_malformed_falls_back  (via _library_paper, line 60)
  test_w14_f6_grounding.py (7): test_grounding_supported_answer_cites_library, _no_support_says_so_and_offers_search, _answers_in_ui_language_ms, _doi_missing_marked_unverified, _crossref_error_fail_graceful, _llm_marker_binding, _llm_down_falls_back_extractive  (via _lib, line 58)
  test_w14_f7_synthesis.py (5): test_export_endpoint_all_styles, test_export_other_users_paper_404, test_compare_table, test_review_extractive_with_gap, test_review_llm_path  (via _lib line 63 / _two_papers line 72)
  test_w15_library_workspace.py (4): test_attach_list_delete, test_attach_idempotent, test_cross_user_isolation, test_library_filter_and_regression
  test_wave10.py (1): test_happy_path_201_document_visible_in_project  (test_wave10.py:85 from_paper)
Tidak ada kegagalan lain (tipe, boolean, JSON, UNIQUE, race test_w702 semua lolos di PG).
(Catatan jujur: run awal sempat parsial karena sed tidak kena semua file; angka final di atas dari run penuh setelah semua file dialihkan ke PG; tes autopilot W19 `tests/test_w19_autopilot.py` untracked di repo dan tidak ikut salinan rsync saat itu — di luar 288.)

## 2. _ensure_columns / init_db di Postgres (DB pra-W20)

DB `studex_mig`: tabel users + workspaces dibuat tanpa level/field_of_study/last_opened_at (skema pra-W20), 1 baris data lama. Skrip `import app.db; init_db(); init_db()`:
  before ['citation_style','created_at','description','id','name','output_language','type','updated_at','user_id']
  run1   [... 'field_of_study','last_opened_at','level' ditambah ...]
  run2   [identik run1]  idempotent: True
  old row: old ws None None None   (data lama utuh, kolom baru NULL)
information_schema:
   last_opened_at | timestamp without time zone | YES | (no default)
   field_of_study | character varying           | YES |
   level          | character varying           | YES |
Hasil: JALAN. Tabel lain yang belum ada dibuat create_all; ALTER ADD COLUMN idempoten (cek via inspector).

## 3. Keamanan tipe di Postgres

a) DateTime vs TIMESTAMP — TEMUAN (risiko menengah, belum rusak karena tidak ada perbandingan Python):
   - Model: DateTime(timezone=True) -> kolom create_all = timestamptz (fresh DB). Tapi _COLUMN_ADDITIONS memakai "TIMESTAMP" (= timestamp WITHOUT time zone) untuk projects.last_opened_at dan workspaces.last_opened_at. DB hasil migrasi != DB fresh (drift skema).
   - Bukti: workspaces.last_opened_at (hasil ALTER) = timestamp without time zone; projects.last_opened_at (create_all) = timestamp with time zone.
   - Tulis aware 2026-12-03 10:00+08:00 ke kolom naive -> tersimpan 10:00 (offset dibuang), baca balik `datetime(2026,12,3,10,0) tzinfo=None`. Bandingkan dengan datetime.now(timezone.utc) -> `TypeError: can't compare offset-naive and offset-aware datetimes`.
   - Kolom timestamptz dibaca balik aware, tapi tzinfo = timezone sesi PG (ZoneInfo Asia/Kuala_Lumpur), bukan UTC.
   - Dampak sekarang: kode hanya `.isoformat()` (projects.py:228,236,704) dan order_by SQL; app menulis _utcnow() (UTC) sehingga nilai naive benar UTC, tapi isoformat() tanpa "+00:00" -> klien JS menafsir sebagai waktu lokal (geser jam) di DB hasil migrasi. Filter SQL aware-vs-naive memakai timezone sesi (bisa geser bila sesi != UTC).
   - Saran: ubah DDL jadi "TIMESTAMP WITH TIME ZONE" untuk projects.last_opened_at & workspaces.last_opened_at (DB yang sudah terlanjur: ALTER COLUMN ... TYPE timestamptz USING x AT TIME ZONE 'UTC'). Tidak diterapkan (read-only).
b) Boolean: AMAN. users.onboarding_done/personalize_ai, topic_journals.is_retracted, doi_ref_checks.exists = boolean. Kirim True/False OK; filter `.is_(True)`, `== False`, `.is_(None)` benar (NULL tidak sama False: tri-state onboarding_done None=belum dipertahankan). Default: `default=` hanya sisi Python; tidak ada server_default (column_default NULL di information_schema) -> INSERT SQL mentah tanpa kolom = NULL, bukan false. Integer 1 ke boolean ditolak PG (`DatatypeMismatch`) — SQLite menerimanya; ORM aman, raw SQL tidak.
c) ALTER ADD COLUMN boolean default: kolom ditambah nullable tanpa default (users.onboarding_done/personalize_ai BOOLEAN) — aman, metadata-only. Uji `ALTER TABLE users ADD COLUMN zz boolean NOT NULL DEFAULT false` di PG14: sukses, baris lama = false (2 baris) — PG11+ fast default tanpa rewrite. Tidak ada kolom default boolean di _COLUMN_ADDITIONS saat ini.
d) String vs Text: String(n)->varchar(n) ditegakkan PG (SQLite tidak): email 300 char -> StringDataRightTruncation (varchar(255)); level 40 char ke varchar(32) -> StringDataRightTruncation. Jadi input panjang tanpa validasi di Pydantic menjadi 500 di PG, bukan truncate/lolos seperti SQLite. Text 100k char OK. Karakter NUL (\x00) di kolom Text/String ditolak PG (`PostgreSQL text fields cannot contain NUL`) — sanitasi input (mis. teks PDF hasil ekstrak) bila disimpan ke Text.
e) id: String(32) = varchar(32), `uuid4().hex` = 32 char pas muat. Bukan tipe UUID (tidak ada validasi format). `get()` dengan id 40 char tidak error (lookup, tidak insert) -> None. INSERT id >32 char akan ditolak PG.
f) FK: PG menegakkan FK (SQLite tidak) — itulah sumber 22 kegagalan. Perlu audit pola "add parent + child dalam satu flush tanpa relationship()" lain: projects.py:529 & 549 aman (parent sudah commit); hanya 611-612 yang bermasalah.

## Rekomendasi (urut prioritas)
1. Perbaiki projects.py:611 (flush setelah add(row)) — blocker produksi Neon untuk from-paper.
2. DDL `TIMESTAMP` -> `TIMESTAMP WITH TIME ZONE` di _COLUMN_ADDITIONS (db.py) untuk last_opened_at x2.
3. Tambah job CI tes terhadap Postgres (env DATABASE_URL + schema bersih per tes); SQLite menyembunyikan FK, varchar length, NUL, tipe boolean.
4. Batas panjang Pydantic untuk kolom String(n).

Artefak sementara (di luar repo): ~/.hermes/profiles/database-engineer/cache/scratch/studex/{pytest-pg.txt,mig.py,typecheck.py,typecheck.out}.

RUN_ID=67c3dadd-5cab-408b-a4f8-f3dc98cdb4c6
