RUN_ID=1782240a-481d-43ba-b8b1-274a9bda1cf7

# SECURITY GATE W7 — AI Code Auditor (audit kode buatan AI, wave7 workspace→projects)

Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex (kode wave7 uncommitted di worktree, diaudit apa adanya di disk).
Scope: backend/app/projects.py, backend/app/db.py (tabel baru wave7), backend/app/pdfstudio.py (perubahan TTL), src/app/workspace/**, src/components/AskPanel.tsx, src/lib/workspace.ts, backend/tests/test_wave7.py.
READ-ONLY: tidak ada perubahan kode, tidak push, server 8210/3111/3112 tidak disentuh. Semua probe lewat TestClient instance lokal + DB sqlite terpisah di scratch dir (backend/.venv).

## SECURITY_GATE: PASS

Tidak ada temuan HIGH/CRITICAL. Tidak ada secret tercommit, tidak ada kebocoran data antar-user, ownership chain workspace→project→file→session terverifikasi 404 pada semua jalur cross-user. Temuan di bawah MEDIUM/LOW — perbaikan disarankan untuk commit berikutnya, tidak menghalangi rilis wave7.

## Ringkasan per area fokus

1. **Scope check / ownership** — SOLID. `_owned_workspace` (projects.py:57-61) dan `_owned_project` (projects.py:64-69) memvalidasi workspace.user_id == user DAN project.workspace_id == wid sebelum setiap operasi; tidak ada cabang yang melewatkannya (semua 11 endpoint project/workspace memanggil helper ini sebagai baris pertama). Session scope: `_do_ask` (projects.py:339-343) cek user_id + scope_type + scope_id cocok dengan endpoint — probe P2 (project session dipakai di project lain) dan P2b (project session di mode workspace) keduanya 404. Probe P6: session project-scope setelah project dihapus → 404 (AskSession ikut terhapus di delete_project).
2. **segment_index collision / renumbering** — BENAR. `_do_ask` (projects.py:363-375) memberi offset global per file: `provenance[seg_offset + c.segment_index] = (p, f)` lalu `c.segment_index = seg_offset + c.segment_index`, `seg_offset += len(chunks)`. Karena `_scope_docs` (projects.py:302-318) dedupe per file_id (workspace mode), tidak ada file yang dihitung dua kali → offset monoton naik, tidak mungkin collision. Probe P3b: file pertama (1 chunk) → seg 0, file kedua → seg 1 dengan file_id/provenance yang cocok. Dalam satu file, `doc_chunks` (research_assistant.py:107) sudah global `idx = len(chunks)`. BM25 rank + `_citations_with_provenance` (projects.py:321-334) lookup provenance per segment_index — 1:1, tidak ada mismatch. AI-typical bug "renumber lupa offset" TIDAK ada.
3. **Data integrity** — UNIQUE(file_id, project_id) ada sebagai constraint nyata (db.py:252, `uq_documents_file_project`) + dup-check app-level (projects.py:243-246) → 409. FK: Document.file_id→workspace_files.id, project_id→projects.id (db.py:255-256). delete_project membersihkan AskResult→AskSession→Document→Project dalam satu commit (projects.py:198-205). Probe P4 (attach race dua thread): 201/409, tanpa crash — tapi lihat temuan W7-02 untuk risiko multi-worker Postgres.
4. **Cleanup TTL** — perubahan pdfstudio.py:514-518 benar: `WorkspaceFile.id.not_in(select(DocumentRow.file_id))` — file yang ter-link project tidak dihapus reaper. Probe P7: file attach berumur 48 jam → cleanup 0; setelah detach (file kembali ephemeral) → cleanup 1. Race reaper-vs-ask: jika file di-unlink saat `doc_chunks` membacanya, HTTPException 400 di-skip oleh `except HTTPException: continue` (projects.py:367-370) — tidak crash. Pemanggil cleanup: loop per jam di main.py:110-118 (best-effort, log.exception), manual endpoint `/api/files/cleanup` di-clamp `ttl >= file_ttl_hours()` (pdfstudio.py:553-554) — tidak ada jalur mass-delete.
5. **Error handling / SessionLocal** — 404 vs 500 benar di semua jalur ownership (cross-user = 404, bukan 403 — tidak leak keberadaan resource; QA 33/33 + probe ini sepakat). SessionLocal pattern manual `db = _db(); try: ...; finally: db.close()` konsisten di SEMUA 11 endpoint baru projects.py — tidak ada jalur yang bocor session (beda dari beberapa pattern lama, `_save`/`_job`/`_open_owned_pdf` di pdfstudio juga finally-close). Commit/rollback: update+delete pakai satu commit; kegagalan mid-commit → exception sebelum commit, `db.close()` me-rollback implicit.
6. **Frontend** — AskPanel: double-click ask dicegah `busy` guard (AskPanel.tsx:60, `disabled={busy}` di input+button :128,:139, Enter juga lewat onAsk yang guard). Upload: `busyUpload` guard (project/[pid]/page.tsx:94,:218). Fetch error: semua `.catch` dengan 401→clearSession+redirect (handleAuthErr). Memory leak effect: tidak ada subscription/interval; state-update-after-unmount hanya React warning — minor. React aman: semua output server dirender via `{result.answer}`/`{c.snippet}` — auto-escaped.
7. **Skema migrasi Postgres Render** — db.py wave7 hanya tipe portable: String(n), Text, Integer, DateTime(timezone=True), JSON (SQLAlchemy generic → JSON/JSONB dialect-aware). Tidak ada tipe sqlite-only (tidak ada sqlite.JSON eksplisit, AUTOINCREMENT, PRAGMA). `DATABASE_URL` postgres → `postgresql+psycopg://` rewrite (db.py:294-296). `_uuid` uuid4().hex → String(32) portable. `not_in(subquery)` portable. create_all (bukan alembic) = deploy skema baru Render OK; skema lama sqlite dev tidak termigrasi — catatan, bukan bloker (keputusan lead "no migrations framework").

## Temuan (worst-first)

| ID | Severity | Lokasi | Temuan | CWE |
|----|----------|--------|--------|-----|
| W7-01 | MEDIUM | backend/app/projects.py:344-349 | **Orphan AskSession pada ask gagal-400**: session dibuat dan di-COMMIT sebelum validasi "No documents in scope" (:361,:377). Bila scope kosong (atau semua doc unsupported), endpoint 400 tapi baris AskSession sudah persist dengan result_count=0 — muncul di history sidebar sebagai judul pertanyaan yang tidak pernah dijawab. Bukti probe P1: ask 400 → sessions list = 1 entry ('q?', result_count 0). Perbaikan 1-commit: validasi `docs` dulu, baru buat/commit session. | CWE-459 (Incomplete Cleanup) |
| W7-02 | MEDIUM | backend/app/projects.py:243-247 | **TOCTOU attach → 500 di multi-worker**: dup-check SELECT lalu INSERT tidak atomik. Di sqlite single-worker aman (probe P4: 201/409), tapi di Postgres Render multi-worker dua attach concurrent melewati dup-check → IntegrityError dari `uq_documents_file_project` → 500, bukan 409. Perbaikan: catch IntegrityError → 409 (constraint sudah benar, tinggal terjemahkan). Medium-confidence (heuristic — tidak terpicu di dev sqlite). | CWE-367 (TOCTOU Race Condition) |
| W7-03 | LOW | src/components/AskPanel.tsx:169 | **i18n key salah: page label pakai `topic.year`** — citation utama menampilkan "Year 3" (EN) / "Tahun 3" (ID) padahal maksudnya "Page 3". Baris di openSession detail (:229) sudah benar literal `page`. Bukti: grep i18n/index.tsx → "topic.year": "Year"/"Tahun". Perbaikan: tambah key `workspace.page` dan pakai di :169. | quality (UI correctness) |
| W7-04 | LOW | src/components/AskPanel.tsx:126 vs backend/app/projects.py:50 | **Kontrak panjang pertanyaan mismatch**: input UI `maxLength={500}`, backend `max_length=2000` (kontrak WAVE7-API-CONTRACT 2000). User tidak bisa mengirim pertanyaan 501-2000 char dari UI — bukan bug keamanan, tapi kontrak drift. | quality |
| W7-05 | LOW | src/components/AskPanel.tsx:46 | **loadSessions menelan error non-401** → `setSessions([])` menampilkan "No sessions yet" padahal request gagal — misleading empty-state. Bandingkan page lain yang pakai `setError(true)` + role="alert". | CWE-754-ish (error handling) |
| W7-06 | LOW | backend/app/projects.py:261-264 | **project_upload dua commit**: `save_file_handle` commit file row (workspace.py:129-132) lalu `db.add(Document)` commit kedua — bila attach gagal (IntegrityError race W7-02), file fisik+row sudah tersimpan tapi tak ter-attach (orphan file). Termitigasi TTL 24 jam (source=upload ephemeral). | CWE-459 (minor) |
| W7-07 | INFO | backend/app/projects.py:313-317 + db.py docstring | Workspace-mode dedupe provenance deterministik (file duplikat di 2 project → provenance = project pertama by created_at) — semantik wajar, bukan bug. Docstring db.py:2-3 masih menyebut "SQLite for local dev / JSON1" — minor stale setelah dukungan psycopg. | n/a |
| W7-08 | INFO | src/i18n/index.tsx:38,422 | `workspace.noDocs` key ada tapi tidak dipakai komponen mana pun (dead key). | n/a |
| W7-09 | INFO | pdfstudio.py:501 + projects.py:193-194 | File yang di-detach dari semua project "kembali ke unfiled library" tapi library bersifat ephemeral TTL 24 jam — file lama (>TTL) akan hilang pada reaper berikutnya setelah detach (probe P7: cleanup=1). Konsisten dengan docstring/kontrak ephemeral, hanya catatan UX. | n/a |

Tidak ditemukan: secret/kredensial tercommit (hanya `process.env.NEXT_PUBLIC_API_BASE_URL` URL + `os.environ.get`), prompt injection posisi berisiko (pertanyaan user masuk role user "Question (data)" — pattern aman wave5 dipertahankan, tidak di-flag), akses antar-user (semua 404 teruji), SQL injection (semua via SQLAlchemy bound params), XSS (output React auto-escaped).

## Rekomendasi (1-commit masing-masing, urut prioritas)

1. W7-01: pindahkan pembuatan AskSession setelah validasi docs non-kosong (projects.py:352-361).
2. W7-02: bungkus INSERT Document dengan `except IntegrityError: raise HTTPException(409, ...)` di attach_document dan project_upload.
3. W7-03: key `workspace.page` ("Page"/"Hal.") untuk AskPanel.tsx:169.
4. W7-05: loadSessions non-401 → set error state, jangan `[]`.
5. W7-04: samakan maxLength input ke 2000.

## GATE_EVIDENCE

- Laporan ini: .lead/wave7/SECURITY-GATE-W7-AICODE.md
- Probe script: /Users/khalisalfaruq/.hermes/profiles/ai-code-auditor/cache/scratch/w7_probe.py (TestClient lokal, DB sqlite terpisah, RESEARCH_LLM_PROVIDER=extractive, server 8210/3111/3112 tidak disentuh).
- Output probe (verbatin, grep -Ev Warning):
  - P1 ask no-docs: 400 {'detail': 'No documents in scope'} — sessions setelah 400: 1 [('q?', 0)] → bukti W7-01.
  - P2 session scope mismatch: 404 · P2b project-session di workspace mode: 404.
  - P3 ws-ask citations: seg 0 file a.txt (dedup, provenance cocok) · P3b proj-ask seg: [1] file b.txt → renumbering benar, tidak collision.
  - P4 race attach (2 thread): {2: 201, 1: 409} — serial sqlite; lihat W7-02 untuk multi-worker.
  - P5 race autocreate workspace (2 thread user baru): {1: 1, 2: 1}, final list = 1 → idempotent, tidak double-create.
  - P6 delete project: 200 → ask dgn session lama 404, session detail 404.
  - P7 TTL: cleanup dgn link = 0; setelah detach file 48-jam = 1 (by design).
- pytest: `cd backend && .venv/bin/python -m pytest tests -q` → **127 passed, 1 skipped** (29.79s) — baseline kontrak terpenuhi, wave7 24 test termasuk.
- Baca kode: projects.py (469 baris), db.py (303), pdfstudio.py (556, diff TTL + not_in), research_assistant.py (329 pembanding), workspace.py (144), AskPanel.tsx (293), src/app/workspace/page.tsx (274), [id]/page.tsx (107), [id]/project/[pid]/page.tsx (297), lib/workspace.ts (184), test_wave7.py (427), main.py diff (+projects_router), i18n grep.
- git diff worktree: db.py (5 tabel baru), pdfstudio.py (import Document + klausa not_in), main.py (router). git status: kode wave7 uncommitted (7 modified, untracked projects.py/tests/src-app-workspace) — diaudit apa adanya.

## Cakupan & disclaimer

Audit kode-statis + probe TestClient lokal (deterministic extractive). TIDAK diuji: composer ILMU live (endpoint internal tidak disentuh), behavior model nyata (mode=ilmu), browser E2E QA (sudah 33/33 + 16/16 oleh test-automation-engineer di QA-REPORT.md), deploy Postgres Render nyata (analisis tipe portable dari kode saja — create_all belum dieksekusi terhadap postgres di probe ini). Race W7-02 bersifat heuristic medium-confidence (butuh dua worker nyata untuk terpicu). Ini bukan pernyataan kepatuhan atau persentase keamanan — hanya apa yang terlihat dari kode dan probe di atas.
