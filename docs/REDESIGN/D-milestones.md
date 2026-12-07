RUN_ID=ba5426b6-d989-4328-a30c-e2f7492f5231
(RUN_ID delegasi internal: 8d8daf4a-7d47-413f-8f32-dc9609fa490c)

# D — Rencana Milestone M1..M11 (Fase 1, dokumen saja)

Basis: branch `production`, HEAD `965effe`. Input: `A-audit.md`, `B-architecture.md`, `C-journey.md`, `E-acceptance.md`, `REVIEW-R1.md` (tidak diubah). Path diverifikasi `ls`/`grep` 2026-12-04; yang belum ada ditandai BARU atau UNVERIFIED.

## 0. Aturan lintas-milestone

Berlaku untuk SEMUA milestone, tidak diulang di tiap bagian:
- Eksekusi BERURUTAN satu per satu. M(n+1) mulai hanya setelah M(n) lolos gerbang + bukti dicatat. Tidak paralel.
- Gerbang tiap milestone (E-18): `npm run build` exit 0; `npm run typecheck` (`tsc --noEmit`) 0 error; `npm run lint` exit 0; `cd backend && python -m pytest -q` 0 failed; jumlah tes sesudah >= sebelum (catat angka awal pada M1 sebagai baseline).
- Konservasi (E-19/E-20): TIDAK mengubah `backend/app/scoring.py`, `credibility.py`, kriteria/probe `advisor.py`, BM25 (`research_assistant.py` `bm25_rank`/`doc_chunks`/`ask_question`). Tes `test_w13_*`, `test_w14_f6_grounding.py`, `test_wave6.py`, `test_w19_*`, `test_w21_*`, `autopilot_*` TIDAK dimodifikasi; tes baru = file baru terpisah.
  Cek tiap milestone: `git diff production..HEAD --stat -- backend/app/scoring.py backend/app/credibility.py 'backend/tests/test_w13_*' 'backend/tests/test_w19_*' 'backend/tests/test_w21_*'` = kosong.
- EVOLVE modul existing. File BE baru hanya: `backend/app/filetypes.py` (metadata, bukan kapabilitas paralel) dan satu Alembic revision (M6). Next 14, tanpa upgrade major.
- Tanpa push, tanpa deploy, tanpa `git add`/commit oleh pelaksana kecuali instruksi lead; deploy HANYA di M11.
- Tidak ada secret di kode/laporan/log (E-31). Vercel/Render tidak diubah, hanya berhenti direferensikan di kode FE.
- Tiap milestone menutup dengan update `docs/DECISIONS.md`, `BLOCKERS.md`, `docs/RECOMMENDATIONS.md` bila ada keputusan/blocker/rekomendasi (E-32), entri bertanggal.
- FE test: repo TIDAK punya vitest/jest/playwright di `package.json` (`grep -iE "playwright|vitest|jest" package.json` = kosong). Tes FE = skrip Python Playwright di `scripts/qa-shots/` (pola yang sudah dipakai repo) + browser nyata. Menambah dependency FE test = keputusan lead, bukan default.
- Viewport bukti: 390, 768, 1440. Screenshot disimpan di luar repo atau `scripts/qa-shots/out/` (jangan commit biner besar tanpa izin lead).

### Keputusan kontrak (menutup GAP REVIEW-R1; dicatat di DECISIONS.md pada milestone terkait)

| Keputusan | Nilai | M |
|---|---|---|
| Source of truth allow-list | `backend/app/filetypes.py` (BARU); `workspace.ALLOWED_EXTS` dan `media.MEDIA_EXTS` derive. E-14 dibaca: 1 definisi BE = `filetypes.py` | M3 |
| `GET /api/filetypes` | 200, publik, tanpa auth, body `{document, image, audio, video, research_ask, converter, max_mb}`; FE fallback statis bertanda komentar bila fetch gagal | M3 |
| Respons ask (additive, klien lama tidak rusak) | `mode: "ilmu"\|"extractive"\|"general"`, `grounded: bool`, `degraded_reason: null\|"llm_unavailable"\|"llm_timeout"`; `mode="general"` -> `grounded=false` | M2 |
| Pemetaan error Q&A di FE | 422 -> `validation`; 504/408/AbortError -> `timeout`; `degraded_reason` terisi -> `llm_unavailable`; `mode="general"` tanpa degraded -> `no_documents` (label, bukan error); fetch gagal -> `offline` | M2 |
| Role session | enum `search\|assistant\|advisor`; body ask menerima `role` opsional; list sessions `?role=`; respons memuat `role`; autopilot tanpa role (pakai runs endpoint sendiri) | M6 |
| Klarifikasi Literature Search | turn chat biasa pada `role=search`; BE menjawab `needs_clarification: bool` + `clarify_questions: list[str]` bila instructions kosong; state di riwayat session (tanpa tabel baru) | M7 |
| STT status | `GET /api/media/config` -> `{stt_configured: bool}`; `POST /api/media/transcribe` tanpa key -> 503 `{"code":"stt_not_configured"}` | M10 |
| Nav E-01 | 6 item + History = 7 entri di grup quick-use; Settings = tautan terpisah di luar grup (tidak dihitung E-01), tetap ada | M5 |
| Redirect final | URL yang hilang: `/research/advisor`, varian query scope project; `/research/new` keluar nav (route tetap/redirect). `/workspace`, `/workspace/[id]`, `/tools/*`, `/transcriber`, `/rubric`, `/dashboard2` tetap hidup (200/redirect). Mengikuti B; klaim A L38 "akan hilang" dikoreksi di sini | M8 |
| Onboarding | TANPA auto-create workspace (W20, `projects.py:258-260`); C J1 langkah 4 dikoreksi: workspace dibuat eksplisit di J2 | M5 (catat) |
| Storage key `studex-*` | TIDAK diganti (logout massal); dicatat DECISIONS.md | M4 |

## Ringkasan urutan

| M | Nama | E yang ditutup |
|---|---|---|
| M1 | Base URL tunggal + CSP + sisa nama lama | E-21, E-22, E-27, E-18 |
| M2 | Q&A: kontrak error/mode, FE mapping, mode "general", search di 0-dokumen | E-15, E-16, E-18 |
| M3 | Allow-list tunggal (`filetypes.py`, GET endpoint, pptx+xlsx) | E-12, E-13, E-14, E-18 |
| M4 | Konsolidasi shell + /dashboard2 + brand Situdex | E-23, E-18 |
| M5 | Navigasi global baru (7 entri, History bawah) | E-01, E-02, E-03, E-18 |
| M6 | Migrasi DB `ask_sessions.role` + parameter role di BE | E-28, E-29, E-17, E-18 |
| M7 | Halaman proyek 3 panel + chat role-sessions | E-04..E-08, E-17, E-18 |
| M8 | Merge Scope + Advisor ke proyek + redirect URL lama | E-10, E-11, E-18 |
| M9 | Autopilot UI di proyek | E-09, E-18 |
| M10 | STT not-configured + landing overflow + responsif semua halaman | E-24, E-25, E-26, E-18 |
| M11 | Verifikasi penuh + deploy bergerbang | E-18..E-20, E-24, E-27, E-30..E-32 |

---

## M1 — Base URL tunggal + CSP + sisa nama lama

Tujuan: bug-fix paling murah dulu. Hilangkan fallback `localhost:8000` di 8 file FE; arah ke `https://api.situdex.space`.

Scope IN:
- `src/lib/api.ts` (L20) jadi satu-satunya export base URL (`API_BASE`), default `https://api.situdex.space` (env `NEXT_PUBLIC_API_BASE_URL` tetap override untuk dev).
- 7 file lain mengimpor; hapus `?? "http://localhost:8000"` duplikat.
- `next.config.mjs`: `connectSrc` tambah `https://api.situdex.space` eksplisit; entri `localhost:8210`/`localhost:8000`/`127.0.0.1:8210` hanya bila `NODE_ENV !== "production"`.
- `.env.example` L10: contoh ke `https://api.situdex.space` + komentar dev override.
- Retest File Converter di https://situdex.space (E-27; UNVERIFIED di A). Perbaiki hanya bila masih gagal setelah M1.
Scope OUT: brand text (M4), error mapping (M2), perubahan backend.

File disentuh: `src/lib/api.ts`, `src/lib/workspace.ts`, `src/lib/research-ai.ts`, `src/lib/profile.ts`, `src/app/library/page.tsx`, `src/app/tools/pdf/page.tsx`, `src/app/tools/research/page.tsx`, `src/components/dashboard-v2/shared.ts`, `next.config.mjs`, `.env.example`. README L18 = doc dev, opsional.

Tes:
- Baru: `scripts/qa-shots/m1_network_hosts.py` — Playwright rekam request pada build produksi lokal (`npm run build && npm start`, env base URL tidak diset): semua host API = `api.situdex.space`.
- Existing: build, typecheck, lint, `pytest -q` (catat jumlah tes = baseline).
Bukti:
- `grep -rnE "studex-app\.vercel\.app|onrender\.com|localhost:8000" src next.config.mjs amplify.yml | wc -l` = `0`.
- Output skrip Playwright (host unik).
- `curl -s -o /dev/null -w "%{http_code}" https://api.situdex.space/api/health` = 200 (read-only).
- Header CSP build lokal: `connect-src` memuat api.situdex.space tanpa localhost.
Risiko -> mitigasi:
- CSP terlalu ketat memblokir API -> uji browser nyata, CSP violation di console = 0.
- Dev lokal pecah karena fallback hilang -> `.env.example` + catatan `.env.local`.
- Converter masih "Failed to fetch" -> bukan masalah base URL; catat BLOCKERS.md, naikkan ke lead (CORS/Caddy = infra, jangan ubah).

---

## M2 — Q&A: kontrak error/mode, FE mapping, mode "general", literature search di 0-dokumen

Tujuan: tutup gap A "Q&A 0-dokumen" (a)-(d) tanpa menyentuh BM25.

Scope IN:
- BE (additive): `backend/app/general_ask.py` — `ask_general()` mengembalikan `grounded=false` + `degraded_reason` (`llm_unavailable`/`llm_timeout`), tidak lagi menelan sebab dengan `except Exception: pass` (tetap never raises). `backend/app/projects.py` cabang `if not all_chunks` (L813-822): teruskan field; tambah hasil literature search lewat fungsi search existing (scoring TIDAK diubah, hanya dipanggil); `citations` tidak mengklaim dokumen. Bila search baru ada sebagai route saja, ekstrak helper tanpa mengubah isi scoring; bila itu menuntut menyentuh `scoring.py` -> BERHENTI, naikkan ke lead.
- FE: `src/lib/workspace.ts` — `WsAskResponse.mode` (L63) tambah `"general"`, field `grounded`, `degraded_reason`; `errorKind` (L145 — di `workspace.ts`, BUKAN `api.ts`, koreksi R1) diperluas ke `no_documents | llm_unavailable | timeout | validation` + 4 kind lama; teks + kode unik per kind di `src/i18n/index.tsx` (EN/BM). `src/components/AskPanel.tsx`: badge "not document-grounded", mode indicator, fallback ditandai.
Scope OUT: role session (M6/M7), ranking, `research_assistant.py`.

File disentuh: `backend/app/general_ask.py`, `backend/app/projects.py`, `backend/app/models.py` (skema respons bila ada), `src/lib/workspace.ts`, `src/components/AskPanel.tsx`, `src/i18n/index.tsx`.

Tes:
- Baru: `backend/tests/test_m2_ask_contract.py` (file baru; JANGAN edit `test_w21_ask_zero_docs*.py`): 0 dokumen -> 200, `mode=general`, `grounded=false`, tanpa citation dokumen; `ilmu_chat` dipatch raise -> `degraded_reason="llm_unavailable"`; timeout dipatch -> `llm_timeout`; body invalid -> 422.
- Baru: `scripts/qa-shots/m2_error_kinds.py` — mock route Playwright (status/body) untuk 4 kind; assert 4 teks berbeda + badge terlihat.
- Existing: seluruh `test_w21_*`, `test_w14_f6_grounding.py` lulus tanpa edit.
Bukti: output `pytest -q backend/tests/test_m2_ask_contract.py backend/tests/test_w21_ask_zero_docs.py backend/tests/test_w14_f6_grounding.py` hijau; 4 string error unik; screenshot badge 390/1440.
Risiko -> mitigasi:
- Respons berubah memecah klien lama -> hanya field tambahan; `mode` lama valid; tes w21 sebagai penjaga.
- Search di jalur ask menambah latensi -> timeout kecil + degradasi ke jawaban general tanpa search (label tetap benar).
- Godaan menyentuh scoring -> larangan keras; ekstrak helper saja.

---

## M3 — Allow-list tunggal (`filetypes.py` + GET endpoint + pptx/xlsx)

Scope IN:
- `backend/app/filetypes.py` (BARU, ext -> kind/endpoint). `backend/app/workspace.py` L22 `ALLOWED_EXTS` / L23 `EXT_TO_KIND` derive dari sana (nama konstanta tetap agar import lama tidak putus); `backend/app/media.py` L35 `MEDIA_EXTS` derive.
- `GET /api/filetypes` di `backend/app/main.py` (publik, 200).
- `xlsx`: tambah `openpyxl` ke `backend/requirements.txt`; cabang ekstraksi di `doc_chunks` (`research_assistant.py`) — hanya tambah handler, BM25/ranking tidak diubah. `.xlsx` malformed -> dilewati, nama ke `skipped_files` (pola `test_w21_ask_malformed_files.py`), bukan 500. `pptx` sudah didukung (`research_assistant.py:125`); pastikan masuk kategori `research_ask`.
- FE: `src/lib/accepted.ts` baca endpoint (fetch sekali, cache, fallback statis bertanda komentar "offline fallback"); `src/app/transcriber/page.tsx` hapus `MEDIA_EXTS` lokal (L12) + `accept=` (L244) dari data; `accept=` di project page (L241), `tools/pdf/page.tsx` (L210), `tools/research/page.tsx` (L172) dirender dari data. `helpers.ts` (pdf, research) tetap re-export.
Scope OUT: provider STT (M10), batas 25 MB.

File disentuh: `backend/app/filetypes.py` (BARU), `backend/app/workspace.py`, `backend/app/media.py`, `backend/app/research_assistant.py` (hanya cabang xlsx di `doc_chunks`), `backend/app/main.py`, `backend/requirements.txt`, `src/lib/accepted.ts`, `src/app/transcriber/page.tsx`, `src/app/tools/pdf/page.tsx`, `src/app/tools/pdf/helpers.ts`, `src/app/tools/research/page.tsx`, `src/app/tools/research/helpers.ts`, `src/app/workspace/[id]/project/[pid]/page.tsx`.

Tes:
- Baru: `backend/tests/test_m3_filetypes.py`: GET 200 memuat `pptx` dan `xlsx`; `ALLOWED_EXTS` == derive; fixture `.pptx` + `.xlsx` valid -> 201 + ask menghasilkan sitasi file itu; `.xlsx` malformed -> 200 + `skipped_files`; `MEDIA_EXTS` tetap {mp3,wav,m4a,mp4}.
- Existing: `test_media_*`, `test_w15_library_workspace.py`, `test_w21_ask_malformed_files.py`, `test_w14_f6_grounding.py` tanpa edit.
Bukti: `grep -rnE '"mp3".*"wav"|ACCEPTED_EXTS =|MEDIA_EXTS =' src backend/app` -> BE 1 definisi data (`filetypes.py`) + turunan, FE 0 kecuali fallback bertanda; `curl localhost:8000/api/filetypes` memuat pptx,xlsx; pytest hijau.
Risiko -> mitigasi:
- `openpyxl` belum terpasang di EC2 -> import lazy di cabang xlsx; tanpa lib, xlsx masuk `skipped_files` (bukan 500); langkah `pip install` masuk checklist deploy M11.
- Endpoint publik membocorkan sesuatu -> isi hanya daftar ext + max_mb.
- Fetch endpoint gagal -> fallback statis.
- Beda rumusan A/B/E-14 -> keputusan `filetypes.py` dicatat di DECISIONS.md.

---

## M4 — Konsolidasi shell + /dashboard2 + brand Situdex

Scope IN:
- `/dashboard2` TETAP redirect permanen (`src/app/dashboard2/page.tsx`; `AppChrome.tsx:30` deteksi path dibiarkan). Tidak ada konsolidasi konten tambahan.
- Satukan shell: page `tools/pdf`, `tools/research` pindah dari `src/components/AppShell.tsx` ke shell dashboard-v2 (`Sidebar.tsx` + `v2/AppChrome.tsx`); hapus `AppShell.tsx` setelah `grep -rn AppShell src` tanpa pemakai.
- Brand teks tampil "Studex" -> "Situdex": `src/app/layout.tsx:14`, `src/app/dashboard/page.tsx:4`, `src/app/landing/page.tsx:5,8,12`, `src/app/(auth)/login/page.tsx:2`, `src/app/(auth)/signup/page.tsx:2`, `src/components/dashboard-v2/Sidebar.tsx:136`, `src/components/landing/Hero.tsx:180`, nilai i18n `l2.openStudex` (`Footer2.tsx:17`, `Hero.tsx:316`, `Header2.tsx:44`; nama key boleh tetap).
- Satukan sumber nama: greeting (`Sections.tsx` Welcome `firstName`) dan kartu sidebar (`Sidebar.tsx:124` `display_name` > name) lewat satu helper.
Scope OUT: ganti storage key `studex-token`, `studex-paper-*`, `studex-hist-size`, `studex-w14-advisor` (DILARANG tanpa migrasi; catat DECISIONS.md); nav (M5); identitas visual landing tidak berubah (`docs/reconstruction/redesign-direction.md`).

File disentuh: daftar di atas + `src/components/AppShell.tsx` (hapus), `src/app/tools/pdf/page.tsx`, `src/app/tools/research/page.tsx`.

Tes:
- Baru: `scripts/qa-shots/m4_brand_name.py` — title/sidebar/login/signup/landing memuat "Situdex"; teks greeting == kartu sidebar (akun uji dengan `display_name`).
- Existing: build/typecheck/lint/pytest; `scripts/hero-fidelity.test.py`.
Bukti: `grep -rn "Studex" src` hanya storage key/komentar yang tercatat di DECISIONS.md (daftar dilampirkan; string tampil = 0); `curl -sI http://localhost:3000/dashboard2` -> 307/308 ke `/dashboard`; screenshot 3 viewport tools/pdf di shell baru.
Risiko -> mitigasi:
- Layout `tools/*` pecah saat ganti shell -> screenshot sebelum/sesudah 390/768/1440.
- `AppShell.tsx` masih dipakai tersembunyi -> hapus hanya bila grep 0; bila tidak, biarkan + catat.
- Ganti brand merusak tes landing -> bila `hero-fidelity.test.py` gagal murni karena teks brand, lapor lead sebelum ubah ekspektasi.

---

## M5 — Navigasi global baru

Scope IN: `src/components/dashboard-v2/nav.tsx` + `Sidebar.tsx` (+ `i18n.ts`):
- Urutan persis: Dashboard (`/dashboard`), My Library (`/library`), Literature Search (`/search`), Research Assistant (`/tools/research`), Media Transcribe (`/transcriber`), File Converter (`/tools/pdf`), History (`/history`, paling bawah, grup `mt-auto`).
- Hapus `RESEARCH_OPTIONS` + dropdown (L32-39) dan entri "New workspace" + `NewWorkspaceModal` dari sidebar global (`NewProjectModal` tetap). `/research/new` keluar nav, route tetap hidup (M8).
- Settings = tautan terpisah di luar grup quick-use.
- `aria-current="page"` pada item aktif; tap target >= 44 px di drawer 390.
- Akses workspace/project lewat Dashboard (`DashboardApp`: daftar workspace/recent projects + CTA buat workspace). Dokumentasi: onboarding tanpa auto-create workspace (W20) — empty state Dashboard punya CTA create.
Scope OUT: nav dalam project (M7).

File disentuh: `src/components/dashboard-v2/nav.tsx`, `Sidebar.tsx`, `i18n.ts`, `NewWorkspaceModal.tsx` (lepas dari sidebar; hapus file hanya bila grep tanpa pemakai lain), `DashboardApp.tsx` bila perlu CTA.

Tes:
- Baru: `scripts/qa-shots/m5_nav.py` — E-01 (7 link urut, `count("New Workspace")=0`, `[aria-haspopup]` di sidebar = 0), E-02 (`boundingBox().height >= 44` di 390), E-03 (klik 7 item, assert URL + `aria-current="page"`, status 200).
Bukti: output skrip (7 link urut), screenshot 390/768/1440 (drawer + desktop), hasil `grep -rn "NewWorkspaceModal" src`.
Risiko -> mitigasi:
- User kehilangan jalur buat workspace -> empty state Dashboard + `/workspace` punya CTA create; diverifikasi di skrip.
- `AppChrome` active-state salah pada alias -> tes klik tiap item.
- Ambiguitas 7 vs 8 entri -> keputusan Settings tertulis di tabel kontrak.

---

## M6 — Migrasi DB `ask_sessions.role` + parameter role di BE

Scope IN:
- `backend/app/db.py` `AskSession` (L338): kolom `role` String nullable default NULL (session lama = plain ask). Tanpa drop/rename data.
- Alembic revision BARU di `backend/alembic/versions/` (setelah `baseline_baseline.py`, `stt_jobs_001.py`): `upgrade()` add_column; `downgrade()` drop_column `role` (hanya kolom baru, bukan data user lama).
- `backend/app/projects.py`: body ask menerima `role` opsional (enum, invalid -> 422), disimpan di session; `GET .../ask/sessions` (L883) filter `?role=`; `_sessions_out` (L857) mengembalikan `role`. `role=advisor` memanggil jalur grounded `advisor.py` yang ada (kriteria tidak diubah); `role=assistant` = ask existing; `role=search` = M7.
- `backend/app/models.py`: skema request/response.
Scope OUT: UI (M7), logika klarifikasi (M7).

File disentuh: `backend/app/db.py`, `backend/alembic/versions/<revision_baru>.py`, `backend/app/projects.py`, `backend/app/models.py`; `deploy/neon-migrate.sh` hanya dibaca.

Tes:
- Baru: `backend/tests/test_m6_ask_role.py`: role valid tersimpan; invalid -> 422; `?role=` memfilter; session lama (NULL) tetap muncul tanpa filter; respons memuat role.
- Migrasi (E-28): `alembic upgrade head` -> `alembic downgrade -1` -> `alembic upgrade head` pada DB uji lokal tanpa error.
- Neon (E-29): buat branch dari Studex-Sydney; upgrade+downgrade+upgrade di branch; `SELECT count(*)` tabel user (users, projects, ask_sessions, workspace_files) sebelum = sesudah. Produksi baru di M11.
Bukti: log alembic (id branch Neon, tanpa secret), tabel count sebelum/sesudah, pytest hijau termasuk `test_w20_*`, `test_w702_attach_race.py`, `test_w21_*`, `test_wave6.py` tanpa edit.
Risiko -> mitigasi:
- Migrasi merusak data produksi -> kolom nullable tambahan saja; uji branch Neon dulu; produksi tidak disentuh sebelum M11.
- Revision bentrok head -> `alembic heads` = 1.
- Advisor berubah perilaku -> golden `test_wave6.py` (E-20) hijau tanpa edit; diff `advisor.py` hanya jalur panggil (review manual).
- Neon tak terjangkau pelaksana -> BLOCKED di BLOCKERS.md; E-29 belum lulus; jangan klaim lulus.

---

## M7 — Halaman proyek 3 panel + chat role-sessions

Scope IN: evolusi `src/app/workspace/[id]/project/[pid]/page.tsx`:
- KIRI: daftar session (reuse pola session list `AskPanel.tsx`) + route role (Literature Search, Research Assistant, Research Advisor; slot Autopilot ditambah M9) + all sessions + back to workspace.
- TENGAH: satu `ChatPanel` dengan prop `role` (evolusi `AskPanel.tsx` + `AdvisorPanel.tsx`, bukan komponen paralel); composer dengan mode indicator + error kinds M2.
- KANAN (tabs/accordion, `role=region` + aria-label): Project Files (upload/detach existing `uploadProjectFile`/`detachProjectFile` di `src/lib/workspace.ts`), Project Instructions (file instruksi + `Project.purpose` db.py L303; form purpose/status inline), Research Assets (`source='search_saved'`, `workspace_papers`, matrix/synthesis/draft versions via endpoint existing).
- Literature Search di proyek: `role=search` memakai `/api/search` + `POST /api/projects/{pid}/documents/from-paper` (projects.py L592); klarifikasi bertahap (topic, research question, field, level, year range, publication types, language) bila instructions kosong, lebih sedikit bila ada (E-06/E-07); default 25 hasil atau N permintaan user. Mekanisme: turn chat `needs_clarification` + `clarify_questions`. Default field/level/language dari profile (`src/lib/profile.ts`).
- Research Assistant/Advisor: konteks = files + instructions proyek; sitasi `file_id` milik project (E-08); tanpa dukungan dokumen -> tanpa sitasi palsu.
- Responsif: kiri = drawer, kanan = sheet di 390/768; tombol toggle; overflow 0.
Scope OUT: autopilot (M9), hapus halaman advisor (M8), kriteria advisor/BM25.

File disentuh: `src/app/workspace/[id]/project/[pid]/page.tsx`, `src/components/AskPanel.tsx`, `src/components/AdvisorPanel.tsx`, komponen panel kanan baru kecil di `src/components/` bila perlu, `src/lib/workspace.ts`, `src/lib/research-ai.ts` (`postGroundedAdvisor`), `backend/app/projects.py` + helper klarifikasi rule-based (ILMU opsional), `src/i18n/index.tsx`.

Tes:
- Baru: `backend/tests/test_m7_search_clarify.py` (instructions kosong -> `clarify_questions` >= 5 dari 7; dengan instructions -> lebih sedikit; hasil == 25 default / N); `backend/tests/test_m7_project_citations.py` (citations `file_id` milik project; tanpa dukungan -> kosong).
- Baru: `scripts/qa-shots/m7_project_page.py` — E-04 (3 region berlabel), E-05 (`scrollWidth - clientWidth = 0` di 390/768, toggle panel berfungsi).
- Existing: seluruh suite; `test_w20_workspace_flow.py`, `test_w14_f6_grounding.py` tanpa edit.
Bukti: pytest, skrip Playwright, screenshot 3 viewport, `grep -rn "def ask_question\|def evaluate\|def bm25_rank" backend/app` = 1 definisi masing-masing (E-17).
Risiko -> mitigasi:
- Milestone terbesar -> commit internal per panel (kiri/tengah/kanan), gerbang build tiap commit; tanpa tambah scope.
- Duplikasi logika ChatPanel vs AskPanel -> AskPanel di-EVOLVE/diganti, bukan berdampingan; grep pemakai lama = 0 sebelum hapus.
- LLM klarifikasi tak tersedia -> daftar pertanyaan deterministik + label fallback.
- Layar sempit tak muat -> E-05 jadi pintu keluar.

---

## M8 — Merge Project Scope + Proposal Advisor ke proyek + redirect URL lama

Scope IN:
- Tabel checklist fungsi lama vs baru (dilampirkan di laporan): `src/app/research/advisor/page.tsx` (grounded advisor; STORE_KEY `studex-w14-advisor` tetap), field scope (`purpose`/`status`), `AdvisorPanel`. 100% tercentang sebelum hapus.
- Hapus `src/app/research/advisor/page.tsx` dan fungsi scope lama di `src/app/workspace/[id]/page.tsx` yang sudah pindah (halaman daftar project dipertahankan atau jadi redirect; putuskan lewat checklist). Catatan: "Project Scope" sebagai halaman bernama tidak ada (`grep "Project Scope" src` = 0); yang digabung = fungsi scope tersebar.
- `next.config.mjs` tambah `redirects()`: `/research/advisor` -> `/workspace` (atau project terakhir lewat halaman perantara client bila user punya project), `/research/new` -> `/dashboard`, query scope legacy dibersihkan.
- Tetap hidup (200/redirect): `/dashboard2`, `/workspace`, `/workspace/{id}`, `/workspace/{id}/project/{pid}`, `/tools/research`, `/tools/pdf`, `/transcriber`, `/rubric`.
Scope OUT: kriteria advisor; hapus data user.

File disentuh: `src/app/research/advisor/page.tsx` (hapus), `src/app/workspace/[id]/page.tsx`, `src/app/research/new/`, `next.config.mjs`, `src/components/AdvisorPanel.tsx`, `docs/DECISIONS.md`.

Tes:
- Baru: `scripts/qa-shots/m8_redirects.py` — 10 URL daftar E-11, assert bukan 404/5xx; tabel hasil.
- Existing: build/typecheck/lint/pytest (`test_wave6.py` golden tanpa edit).
Bukti: `find src/app -name page.tsx` tanpa `research/advisor` dan scope lama (E-10); `curl -sI -o /dev/null -w "%{http_code}"` per URL (lokal; diulang di produksi M11); tabel checklist fungsi 100%.
Risiko -> mitigasi:
- Bookmark lama 404 -> redirect semua URL E-11.
- Hapus page sebelum fungsi hidup -> urutan M7 hidup -> checklist -> hapus.
- Redirect loop -> `curl -L --max-redirs 3`.

---

## M9 — Autopilot UI di proyek

Scope IN (FE saja; endpoint existing `backend/app/autopilot_routes.py`): panel Autopilot di project page:
- Brief `GET/PUT /api/projects/{pid}/brief`; start `POST /api/projects/{pid}/autopilot/runs` (202); timeline 8 stage (plan, search, read, outline, draft, verify, revise, export) via `GET /api/runs/{id}` + `/events` (polling `after`/`limit`/`has_more`, backoff); `pause`, `resume`, `stop`, `retry-stage`; `disclosure`.
- Hasil di Research Assets: `/artifacts`, download, `/versions` + restore, `PUT /api/projects/{pid}/draft`; sitasi bermasalah dari verify ditampilkan, tidak dibuang diam-diam.
- Client baru kecil `src/lib/autopilot.ts` (pembungkus fetch; bukan implementasi BE paralel).
Scope OUT: backend autopilot, tes `autopilot_*`/`test_w19*`, stage/prompt.

File disentuh: `src/lib/autopilot.ts` (BARU), komponen panel baru di `src/components/`, `src/app/workspace/[id]/project/[pid]/page.tsx`, `src/i18n/index.tsx`. Backend: 0 file.

Tes:
- Baru: `scripts/qa-shots/m9_autopilot.py` — E-09: stub endpoint atau run di BE lokal; request hanya ke `/api/projects/{pid}/autopilot/runs` dan `/api/runs/{id}*`; 8 stage tampil; pause/resume/stop memanggil endpoint benar; disclosure terbuka.
- Existing: `pytest backend/tests/test_w19_*` jalan; 0 diff pada file itu.
Bukti: `git diff --stat -- backend/` untuk M9 kosong; log network; screenshot timeline 390/1440.
Risiko -> mitigasi:
- Run nyata memanggil LLM/biaya -> stub atau satu run kecil lokal; produksi hanya smoke di M11.
- Polling membebani t4g.small -> interval >= 2 s + backoff + berhenti saat tab tersembunyi.
- Kontrak menyimpang dari dokumen -> baca `autopilot_routes.py` langsung saat implementasi, bukan dari A/B.

---

## M10 — STT not-configured + landing overflow + responsif semua halaman

Scope IN:
- STT: `GET /api/media/config` -> `{stt_configured}`; `POST /api/media/transcribe` tanpa key -> 503 `stt_not_configured`, tanpa job menggantung (`backend/app/media.py`; swap point `transcribe_audio` L66 tidak diganti kecuali provider + key diputuskan lead). FE `src/app/transcriber/page.tsx`: state "transcription not configured", upload dinonaktifkan. Provider -> `docs/DECISIONS.md`; nama env key -> `BLOCKERS.md` (tanpa nilai). `ffmpeg -version` di EC2 UNVERIFIED, dicek di M11 (E-26 BLOCKED bila key belum ada).
- Landing overflow: ukur `scrollWidth - clientWidth` 390/768/1440; perbaiki di wrapper marquee/dekorasi `src/components/landing/` tanpa mengubah bahasa desain.
- Responsif 11 halaman x 3 viewport (E-24): landing, login, dashboard, library, search, assistant, transcribe, converter, project, history, settings.
Scope OUT: integrasi provider hosted bila key belum ada; STT lokal Whisper.

File disentuh: `backend/app/media.py`, `src/app/transcriber/page.tsx`, `src/components/landing/*` (hanya yang overflow), halaman lain bila overflow.

Tes:
- Baru: `backend/tests/test_m10_stt_config.py` (tanpa env key -> `stt_configured=false`, 503, 0 row job); `scripts/qa-shots/m10_overflow.py` (tabel 11x3 overflow = 0).
- Existing: `test_media_stt.py`, `test_media_child.py`, `test_media_queue.py` tanpa edit.
Bukti: tabel overflow 11x3, screenshot, pytest hijau, skrip E-25.
Risiko -> mitigasi:
- Perilaku "tanpa key = 503" memutus tes media existing -> gate aktif hanya saat provider hosted dipilih; default lama dipertahankan sampai lead memutuskan; konfirmasi ke lead sebelum mengubah. Jangan edit tes media.
- Fix overflow merusak identitas landing -> bandingkan dengan `redesign-qa.md` + `scripts/hero-fidelity.test.py`.
- E-26 tak bisa lulus tanpa key -> status BLOCKED jujur.

---

## M11 — Verifikasi penuh + deploy bergerbang

Scope IN:
1. Gerbang lokal penuh: `npm run build`, `npm run typecheck`, `npm run lint`, `cd backend && python -m pytest -q` (0 failed; jumlah >= baseline M1). E-19: `git diff production..HEAD --stat -- backend/tests/test_w13_* backend/tests/test_w19_* backend/app/scoring.py backend/app/credibility.py` kosong; diff `advisor.py` direview manual; golden E-20.
2. Matriks E-01..E-32: tabel lulus/gagal/BLOCKED + bukti per kriteria. Tanpa bukti = belum lulus.
3. Scan: E-21 grep; E-31 `grep -rnEi "(api[_-]?key|secret|token)\s*[:=]\s*['\"][A-Za-z0-9_\-]{16,}" docs src backend/app` = 0; diff tanpa file deploy Vercel/Render.
4. GERBANG DEPLOY (semua wajib hijau sebelum push): build+test green; verifikasi browser nyata 390/768/1440; `GET https://api.situdex.space/api/health` 200 sebelum deploy; persetujuan lead untuk push/deploy produksi.
5. Urutan deploy: (a) Alembic M6 ke produksi SETELAH uji Neon branch lulus (E-29) + hitung baris sebelum/sesudah; (b) pasang `openpyxl` di EC2 + catat `ffmpeg -version`; (c) push `production` -> Amplify `d2rrd2o95zce4`; backend lewat mekanisme existing `deploy/update.sh`/`studex-update.timer` (infra/DNS/MX/SPF tidak disentuh).
6. Pasca-deploy (E-30): `curl` `https://situdex.space` 200 dan `/api/health` 200; tabel `curl` 10 URL E-11 di produksi; E-22 rekam host network (semua `api.situdex.space`); E-27 konversi PDF di situdex.space (screenshot + 200 `/api/pdf/convert`); tail log backend tanpa error baru; screenshot 390/768/1440.
7. Rollback: regresi -> `git revert` + redeploy; Alembic `downgrade -1` (aman, kolom nullable); dicatat.
8. Update `docs/DECISIONS.md`, `BLOCKERS.md`, `docs/RECOMMENDATIONS.md` (E-32): provider STT, nama key, kelemahan scoring/advisor (rekomendasi saja, tidak diubah).
Scope OUT: fitur baru; perubahan setelah lulus tanpa mengulang gerbang.

File disentuh: tidak ada kode baru; hanya laporan verifikasi dan DECISIONS/BLOCKERS/RECOMMENDATIONS, plus rilis.

Tes: seluruh suite + semua `scripts/qa-shots/m*_*.py` dijalankan ulang pada build final.
Bukti: tabel E-01..E-32, log perintah + exit code, output curl, screenshot, hasil pytest (lulus/total).
Risiko -> mitigasi:
- Amplify build gagal (env/dep) -> build produksi lokal sebelum push; `NEXT_PUBLIC_API_BASE_URL` sudah diset di console (amplify.yml L2) dan default M1 sebagai pengaman.
- Deploy backend memutus produksi -> hanya mekanisme update existing; health check; rollback siap.
- Migrasi Neon produksi berisiko -> E-29 lulus dulu; lead menyetujui.

---

## Peta E-xx -> milestone

| E | M | E | M |
|---|---|---|---|
| E-01 | M5, M11 | E-17 | M6, M7, M11 |
| E-02 | M5, M11 | E-18 | semua M |
| E-03 | M5, M11 | E-19 | semua M (cek diff), M11 |
| E-04 | M7 | E-20 | M6, M11 |
| E-05 | M7, M10 | E-21 | M1, M11 |
| E-06 | M7 | E-22 | M1, M11 |
| E-07 | M7 | E-23 | M4 |
| E-08 | M7 | E-24 | M10, M11 |
| E-09 | M9 | E-25 | M10 |
| E-10 | M8 | E-26 | M10 (BLOCKED bila key tak ada), M11 |
| E-11 | M8, M11 | E-27 | M1, M11 |
| E-12 | M3 | E-28 | M6 |
| E-13 | M3 | E-29 | M6, M11 |
| E-14 | M3 | E-30 | M11 |
| E-15 | M2 | E-31 | M11 (cek tiap M) |
| E-16 | M2 | E-32 | semua M, M11 |

32 kriteria terpetakan.

## Risiko utama keseluruhan

1. M7 terbesar (3 panel + role + klarifikasi): risiko scope creep. Commit per panel, gerbang per panel.
2. Ketergantungan eksternal: key STT/ILMU, `ffmpeg` dan `openpyxl` di EC2, akses Neon branch. Bila tak tersedia = BLOCKED jujur (E-26, E-29).
3. Konservasi: M2 (search di 0-dokumen) dan M6 (jalur advisor) dekat `scoring.py`/`advisor.py`. Hanya memanggil, bukan mengubah; cek diff tiap milestone.
4. Tidak ada framework FE test di repo: bukti FE bergantung skrip Playwright Python; tambah framework = keputusan lead.
5. Deploy produksi (migrasi + Amplify + EC2) hanya di M11 dengan gerbang dan persetujuan lead.

## UNVERIFIED (terbawa dari A/B/R1)

- `ffmpeg`, `ILMU_API_KEY`, `openpyxl` di EC2; perilaku converter di situdex.space; pemanggil FE `POST /api/literature/matrix`; nilai overflow landing; akses Neon branch oleh pelaksana.
- Fungsi search bisa dipanggil sebagai helper tanpa menyentuh `scoring.py` (M2) — cek saat implementasi.
