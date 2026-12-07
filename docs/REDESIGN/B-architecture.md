RUN_ID=ba5426b6-d989-4328-a30c-e2f7492f5231

# B — Arsitektur FE/BE Redesign Situdex Fase 1

Dokumen arsitektur (Deliverable B). Basis: branch `production`, Next 14, ADDENDUM 2026-12-03. Semua path diverifikasi dengan `ls`/`grep` pada repo (lihat §8 bukti). Prinsip: EVOLVE modul existing, tidak ada implementasi paralel, scoring/credibility/advisor criteria/BM25 grounding hanya DIREFERENSIKAN (konservasi penuh), landing identity dipertahankan (docs/reconstruction/redesign-direction.md), tanpa upgrade framework.

## 1. Struktur nyata `src/app/` (hasil ls, 2026-12-04)

```
(auth)/login, (auth)/signup          — auth
onboarding                            — 3 langkah profile (field, topic, level, bahasa)
dashboard/                            — DashboardApp (dashboard-v2), GET /api/dashboard
dashboard2/                           — legacy alias: redirect("/dashboard")
history/                              — topik riset + rerun, GET /api/history
library/ (+ synthesis/)               — My Library (workspace_files, paper AI)
search/ (+ [id])                      — Literature Search (/api/search) + topik detail
research/new, research/[id] (+draft), research/advisor  — pipeline F07 + grounded advisor W14
tools/pdf, tools/research             — File Converter, Research Assistant (upload 1 file)
transcriber                           — Media Transcribe (/api/media)
workspace/ (+ [id], [id]/project/[pid]) — workspaces, projects, project view
settings, rubric, drafts/[id]         — pendukung
```

Komponen kunci: `src/components/dashboard-v2/{Sidebar,nav,DashboardApp,i18n}`, `AskPanel.tsx` (chat panel shared), `AdvisorPanel.tsx`, `AppShell.tsx` (nav lama v1). FE modules API: `src/lib/{api,workspace,research-ai,profile}.ts`, `src/lib/accepted.ts` (satu source FE saat ini), `src/services/search.ts`.

## 2. (a) Navigasi GLOBAL — quick use tanpa proyek

Sidebar global (evolusi `src/components/dashboard-v2/nav.tsx` + `Sidebar.tsx`; `AppShell.tsx` hanya untuk page v1 non-dashboard bila masih dipakai — pindahkan ke nav baru):

| Urut | Item | Route | Backend yang dipanggil |
|---|---|---|---|
| 1 | Dashboard | `/dashboard` | `GET /api/dashboard` (projects.py L671) |
| 2 | My Library | `/library` | `library.py` (/api/library) |
| 3 | Literature Search | `/search` | `POST /api/search` (main.py L248) |
| 4 | Research Assistant | `/tools/research` | `research_assistant.py` `POST /api/research/ask` |
| 5 | Media Transcribe | `/transcriber` | `media.py` `/api/media/transcribe` |
| 6 | File Converter | `/tools/pdf` | `pdfstudio.py` (/api/pdf/*) |
| 7 (PALING BAWAH) | History | `/history` | `GET /api/history` (main.py L430) |
| tetap | Settings | `/settings` | `me.py` |

Perubahan konkret pada nav existing:
- HAPUS `RESEARCH_OPTIONS` dropdown (`nav.tsx` — "research" kini item datar "Literature Search"; bukan lagi dropdown trigger). Semua opsi dropdown jadi item sidebar flat.
- HAPUS `NewWorkspaceModal` dari sidebar global (entry `new` + `modal: true` di `RESEARCH_OPTIONS` dihapus; `NewProjectModal` tetap — itu kontekstual di dalam workspace, bukan global). Route `/research/new` TIDAK dihapus (lihat §5 redirect); hanya keluar dari nav.
- Workspace/Project TIDAK masuk nav global quick-use. Entry ke workspace = dari Dashboard (daftar workspace/recent projects di `DashboardApp`/`Sidebar` view dashboard). Ini sesuai ADDENDUM: global = quick use, project = serious work.
- "History PALING BAWAH": pisahkan sebagai grup `mt-auto` di kolom sidebar (sebelum Settings), label tetap i18n key `history` (sudah ada: dashboard-v2/i18n.ts L16).
- Rubric tetap di luar nav (keputusan w20 dipertahankan; route `/rubric` tetap ada).

## 3. (b) Navigasi dalam workspace/project

Di dalam project (`/workspace/[id]/project/[pid]`), tiga tool jadi PROJECT CHAT SESSIONS (bukan page terpisah):

| Tool | Wujud | Backend modul (SHARED, sama dengan global) |
|---|---|---|
| Literature Search | chat session role "search": agent bertanya klarifikasi bila belum ada instruction doc (lihat C §2), lalu menjalankan search dan menyimpan hasil ke project (`POST /api/projects/{pid}/documents/from-paper` — projects.py L592, sudah ada). | `main.py /api/search` + `sources.py`; kriteria dari `Project Instructions` di panel kanan |
| Research Assistant | chat session role "assistant": tanya-jawab atas files+instructions proyek (BM25 grounding dipertahankan — research_assistant.py). | `projects.py POST /workspaces/{wid}/projects/{pid}/ask` (L843) — jalur project; global `/tools/research` pakai `research_assistant.py /api/research/ask` (L313). SATU logika BM25 (research_assistant.py `ask_question`) — lihat §6 |
| Research Advisor | chat session role "advisor": probe rubrik BM25 + ILMU diskusi (advisor.py criteria KONSERVASI — hanya direferensikan, tidak diubah). | `advisor.py POST /api/research/advisor` + `/api/research/advisor/grounded` (L145/L373) |

Prasyarat BE (gap kecil, evolusi bukan rewrite): `AskSession.scope_type` saat ini `"workspace"|"project"` (db.py L339-346). Tambah enum scope kontekstual per-role session, opsi paling kecil: kolom `role` (atau reuse `title` prefix) pada `AskSession` + filter di `_sessions_out` (projects.py L857). Alternatif tanpa migrasi: satu session per role via konvensi `scope_id` — DITOLAK karena merusak data existing. Pilih: migration Alembic reversibel tambah kolom `role` nullable default NULL (session lama = plain ask). GET sessions existing (`/workspaces/{wid}/projects/{pid}/ask/sessions` L883) tinggal diberi filter `?role=`.

## 4. (c) Halaman proyek 3 panel

Route: `/workspace/[id]/project/[pid]` (page existing — evolusi `src/app/workspace/[id]/project/[pid]/page.tsx`).

```
+----------------+----------------------------------+---------------------------+
| KIRI (opsional)| TENGAH — percakapan              | KANAN — konteks proyek    |
| Daftar session | Chat aktif per role-session      | (tabs/accordion):         |
| + route cepat: | (Literature Search / Research    | - Project Files           |
| - Search       |   Assistant / Research Advisor / | - Project Instructions    |
| - Assistant    |   Autopilot progress)            |   (rubrik, aturan bab)    |
| - Advisor      | Composer bawah: input, mode      | - Research Assets         |
| - Autopilot    |   indicator, error ter-petakan   |   (paper tersimpan,       |
| - All sessions |   per error-kind (lihat C)      |    matrix, synthesis,     |
| (back to       |                                  |    drafts, artifacts)     |
|  workspace)    |                                  |                           |
+----------------+----------------------------------+---------------------------+
```

- KIRI: daftar role-session = reuse pola session list di `AskPanel.tsx` (sudah punya sessions sidebar, sessionId state) — diperluas jadi daftar route panel kiri (search/assistant/advisor/autopilot + all sessions). Bila layar sempit (mobile/tablet): kiri jadi drawer, kanan jadi sheet — sama pola drawer yang sudah ada di `Sidebar.tsx`.
- TENGAH: evolusi `AskPanel` + `AdvisorPanel` jadi satu `ChatPanel` dengan prop `role`; Autopilot panel baru (progress 8 stages, dari `autopilot_routes.py` L190-L511 endpoints yang SUDAH ADA — FE belum ada pemanggilnya, grep `autopilot` di src = 0 hasil).
- KANAN: Project Files = existing upload/docs UI di project page (uploadProjectFile, detachProjectFile — src/lib/workspace.ts); Project Instructions = files bertipe rubrik/pedoman (upload sama, tag `purpose` sebagai instruction — Project.purpose sudah ada db.py L303); Research Assets = dokumen `source='search_saved'` + `workspace_papers` + artifacts autopilot (`GET /runs/{run_id}/artifacts`).
- Merge Project Scope + Proposal Advisor (lihat §5): panel "Scope" jadi bagian chat Advisor + form kecil di panel kanan (purpose/status/rubrik — field sudah ada di model Project).

## 5. (d) Merge Project Scope + Proposal Advisor + redirect

Fakta repo: TIDAK ADA page/halaman bernama "Project Scope" di `src/app/` (grep "Project Scope" pada src = 0 hasil; fungsionalitas scope tersebar: `Project.purpose`/`status` di project page rename/detail, dan Proposal Advisor = `/research/advisor` page W14 grounded advisor). Maka:

- Target: halaman proyek baru (§4) menyerap: (1) field scope (purpose/status) — form inline panel kanan; (2) grounded advisor (`/research/advisor/page.tsx` logic → role session "Advisor" di chat tengah, reuse `postGroundedAdvisor` dari `src/lib/research-ai.ts`).
- Penghapusan `/research/advisor` page SETELAH fungsional advisor hidup di halaman proyek.
- Redirect map (tanpa 404, `redirect()` dari `next/navigation` seperti pola `/dashboard2`):

| URL lama | Redirect ke | Catatan |
|---|---|---|
| `/research/advisor` | `/workspace/[id]/project/[pid]` (workspace+project default/terakhir user) | advisor jadi role session; bila user tanpa project → `/workspace` |
| `/research/new` | `/dashboard` (atau `/search`) | keluar dari nav global; pipeline "guided research" lama dipertahankan via History/rerun |
| `/dashboard2` | `/dashboard` | SUDAH ADA (dashboard2/page.tsx redirect) — pertahankan |
| `/workspace/[id]/project/[pid]` (varian lama dengan query scope) | sama, tanpa query | bersihkan query string legacy |

Catatan: bila Deliverable E menemukan URL scope lain (mis. `/workspace/[id]/project/[pid]/scope`), tambahkan ke tabel ini saat implementasi. Saat penulisan dokumen ini, tidak ada route `scope` di `src/app/` (UNVERIFIED untuk varian lain).

## 6. (e) SATU backend modul dipakai global + project

Tabel modul BE → pemanggil (global & project). Tidak ada implementasi ganda — semua kolom "pemanggil project" adalah jalur/param pada modul yang sama:

| Modul BE (file, prefix) | Pemanggil GLOBAL | Pemanggil PROJECT | Catatan konservasi |
|---|---|---|---|
| `research_assistant.py` (prefix `/api/research`, `POST /ask` L313) | `/tools/research` (upload 1 file, file_id) | `projects.py _do_ask` memanggil `ask_question()` dari modul ini (BM25 grounding) | PRESERVE BM25 grounding |
| `projects.py` (prefix `/api`, workspaces/projects/ask) | Dashboard (`GET /dashboard` L671), workspace ask | semua CRUD project + `POST /workspaces/{wid}/projects/{pid}/ask` (L843) | bug 0 dokumen L813 kini sudah di-fix via `general_ask.py` (ask_general) |
| `workspace.py` (files) | `/tools/research` + library upload path | upload di project page (uploadProjectFile) | ALLOWED_EXTS → jadi source of truth §7 |
| `advisor.py` (`POST /api/research/advisor`, `/advisor/grounded` L145/L373) | `/research/advisor` page (grounded) | role session Advisor di project chat | PRESERVE criteria/checklist |
| `main.py` (`POST /api/search` L248, `/api/research/start` L528, run/prisma/citations/summary/draft) | `/search`, `/research/[id]`, History rerun | Literature Search di project memakai search yang sama + simpan via `POST /api/projects/{pid}/documents/from-paper` (L592) | honest citations rules |
| `autopilot_routes.py` + `autopilot_stages.py` + `autopilot_worker.py` + `autopilot_sources.py` + `autopilot_export.py` | — (belum ada FE caller; grep `autopilot` src = 0) | panel Autopilot di halaman proyek (brief L130, runs L190, events L284, pause/resume/stop/retry L312-L362, artifacts L396, versions L432-L473, disclosure L511) | tes `autopilot_*` TIDAK disentuh |
| `media.py` (`/api/media/transcribe` L169, jobs L210, summarize/export L236/L292) | `/transcriber` | — (quick-use only; artifact export bisa dilampirkan ke project via files) | STT provider swap point `transcribe_audio` L66 |
| `pdfstudio.py` (prefix `/api`) | `/tools/pdf` | — (quick use) | PyMuPDF only, converter |
| `library.py`, `synthesis.py`, `matrix.py`, `paper_ai.py`, `drafts.py`, `scoring.py`+`credibility.py`, `research.py`, `sources.py`, `chatpdf.py` | Library/synthesis page, `/search`, `/research/[id]` | Research Assets panel (matrix/synthesis/drafts artifacts per project) | scoring/credibility PRESERVE |

Pola akses: endpoint global memakai `file_id` milik user (upload quick-use); endpoint project memakai `scope_type='project'` + dokumen ter-attach (`documents` table = link, dedup per file_id — db.py L311). SATU pipeline, dua scope — sudah strukturnya begitu hari ini; arsitektur ini hanya menyatukan pemanggilan FE-nya (tidak fork modul BE baru).

## 7. (f) SATU sumber allow-list file

Fakta (grep nyata): 5 allow-list terpisah masih ada:
1. `backend/app/workspace.py` L22 `ALLOWED_EXTS = {pdf, docx, txt, md, png, jpg, jpeg, mp3, wav, m4a, mp4, pptx}`
2. `backend/app/media.py` L35 `MEDIA_EXTS = {mp3, wav, m4a, mp4}`
3. `src/lib/accepted.ts` `ACCEPTED_EXTS = [pdf, md, txt, docx, pptx]` (catatan di file: BE workspace menerima lebih luas; xlsx sengaja dikecualikan)
4. `src/app/tools/pdf/helpers.ts` + `src/app/tools/research/helpers.ts` — keduanya re-export `ACCEPTED_EXTS` dari `src/lib/accepted.ts` (sudah terkonsolidasi FE sejak BUG5)
5. `src/app/transcriber/page.tsx` L12 `MEDIA_EXTS` lokal duplikat BE; `accept=".mp3,.wav,.m4a,.mp4"` L244
6. Project page memakai `ACCEPTED_EXTS` dari `src/lib/accepted.ts` (single source, komentar BUG5 di page).

Rancangan (evolve):
- Backend source of truth BARU: modul kecil `backend/app/filetypes.py` (bukan tabel DB — YAGNI): struktur `{ext: {kinds: ["document"|"image"|"audio"|"video"|"data"], endpoints: ["workspace","media","research_ask"]}}`. `workspace.ALLOWED_EXTS` dan `media.MEDIA_EXTS` jadi derive dari modul ini (konstanta tetap eksis supaya import lama tidak putus; isinya dibaca dari filetypes).
- Endpoint GET baru: `GET /api/filetypes` (main.py, tanpa auth — metadata publik, bukan data user). Respons: `{document: [...], audio: [...], video: [...], image: [...], research_ask: [...], converter: [...]}` + `max_mb`.
- FE: hapus hardcode `src/lib/accepted.ts` → fetch sekali (React context/cache di layout, stale-while-revalidate) dengan fallback ke daftar statis bila API down; `transcriber/page.tsx` hapus `MEDIA_EXTS` lokal → baca kategori `audio|video` dari endpoint; attribute `accept=` di-render dari data.
- Penambahan ext sesuai ADDENDUM: `pptx` sudah ada di BE (python-pptx) — tinggal dipastikan masuk kategori research_ask (sudah: research_assistant.py menerima pptx); `xlsx` DITAMBAH di BE (openpyxl text/table extraction) → kategori document + research_ask. Media (png/jpg/jpeg/mp3/wav/m4a/mp4) hanya untuk workspace upload/transcriber, TIDAK untuk research ask (sesuai kind check research_assistant.py L313).

## 8. (g) Konsolidasi /dashboard vs /dashboard2

SUDAH TERKONSOLIDASI di repo (verifikasi): `src/app/dashboard2/page.tsx` = `redirect("/dashboard")` (Wave 8 comment); konten asli = `src/app/dashboard/page.tsx` → `DashboardApp` dari `src/components/dashboard-v2/`. Sisa pekerjaan:
- Hapus nav/link yang masih menarget `/dashboard2` bila ada (grep src: hanya `AppChrome.tsx` L30 match `p === "/dashboard2"` — itu deteksi path aktif, bukan link; pertahankan agar active-state alias benar).
- Keputusan: route `/dashboard2` TETAP sebagai redirect permanen (bookmark lama tidak 404), tidak dihapus. Tidak ada konsolidasi konten lagi yang perlu dilakukan.

## 9. (h) Sisa nama lama — temuan grep nyata + rencana

Grep `studex-app.vercel.app|onrender.com|localhost:8000` pada src/, backend/, scripts/, next.config.mjs, amplify.yml (node_modules & docs/reconstruction dikecualikan dari scope kode; laporan QA lama dibiarkan sebagai arsip):

| Lokasi nyata | Isi | Rencana |
|---|---|---|
| `src/lib/api.ts` L20 | fallback `?? "http://localhost:8000"` | fallback dihapus/ diganti `https://api.situdex.space` (nilai default aman untuk build produksi; dev override via `.env.local`) |
| `src/lib/workspace.ts` L6 | idem | idem |
| `src/lib/research-ai.ts` L5 | idem | idem |
| `src/lib/profile.ts` L8 | idem | idem |
| `src/app/tools/research/page.tsx` L12 | idem | idem |
| `src/app/tools/pdf/page.tsx` L25 | idem | idem |
| `src/app/library/page.tsx` L14 | idem | idem |
| `src/components/dashboard-v2/shared.ts` L86 | idem | idem |
| `next.config.mjs` (connectSrc) | `http://localhost:8210`, `http://localhost:8000`, `127.0.0.1:8210` + apiOrigin dari env | tambah `https://api.situdex.space` eksplisit; localhost entries tetap untuk dev (hanya di-build dev) — atau conditional `process.env.NODE_ENV` |
| `.env.example` L10 | `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000` | ganti contoh ke `https://api.situdex.space` + komentar dev override |
| `scripts/qa-shots/*.py` (wave5/wave7) | rewrite URL localhost untuk QA lokal | bukan kode produk; biarkan (arkip QA), tandai tidak di-deploy |
| `src/components/landing/*` (grep "Studex" greeting vs sidebar) | brand Studex vs Situdex | cek ADDENDUM bug name mismatch: samakan ke Situdex di copy UI non-file (verifikasi per file saat implementasi; saat penulisan ini grep "Studex" di src masih ada, contoh STORE_KEY w14, komentar) |
| TIDAK DITEMUKAN di kode produk | `studex-app.vercel.app` (0 hit di src/backend/config), `*.onrender.com` di kode FE/BE aktif (satu-satunya hit = laporan arsip `.lead/fix-sec/fe-headers-report.md` + skill docs `.agents/` — bukan kode yang dijalankan; UNVERIFIED apakah CSP prod masih menyertakan onrender — CSP dibangun dari `next.config.mjs` connectSrc yang sudah diverifikasi di atas, tidak berisi onrender) | — |

Aturan penggantian: semua referensi FE produk → `https://api.situdex.space` (Amplify sudah set `NEXT_PUBLIC_API_BASE_URL` di console — amplify.yml L2; jadi fallback localhost hanya berlaku bila env lupa). Vercel/Render deployment TIDAK dihapus/diubah — hanya berhenti direferensikan (fallback code path dihapus dari produk, akun/deployment tetap).

## 10. (i) Identitas visual + Next 14

- Landing identity "instrument panel akademik" (off-white paper #FAFAF8, serif display + mono label, hairline border, tier-green #127A52, marquee) — dipertahankan persis seperti docs/reconstruction/redesign-direction.md §2; app pages (dashboard/workspace/project) memakai token yang sama (v2-* classes, PageShell sudah konsisten). Tidak ada gaya baru yang bertentangan.
- Framework: Next 14 — TANPA upgrade. Semua rancangan di dokumen ini kompatibel Next 14 App Router (redirect() statis, route handler, client components). Perubahan Next major = DITOLAK kecuali wajib (tidak ada yang mewajibkan di scope ini).

## 11. Urutan implementasi singkat (detail di Deliverable D)

1. Backend kecil: `filetypes.py` + `GET /api/filetypes` + derive ALLOWED_EXTS/MEDIA_EXTS.
2. FE nav global (nav.tsx flat, tanpa dropdown, History bawah, tanpa New Workspace modal global).
3. Halaman proyek 3 panel (evolusi project page + AskPanel/AdvisorPanel → ChatPanel role-session; migrasi `AskSession.role` Alembic reversibel).
4. Autopilot panel FE (konsumsi endpoints existing autopilot_routes).
5. Redirect `/research/advisor` & `/research/new`; hapus page advisor setelah hidup di project.
6. Ganti fallback BASE_URL + next.config connectSrc + .env.example.
7. QA: build, tests, screenshot 390/768/1440 (pola QA redesign-qa.md).

## 12. Verifikasi & bukti (dijalankan saat penulisan)

- `ls src/app` — struktur §1.
- `ls backend/app` — daftar modul §6 (autopilot_* berupa file .py, BUKAN direktori `autopilot_routes/` — ADDENDUM menyebut `autopilot_routes/`; kenyataannya `autopilot_routes.py` + `autopilot_sources.py` + `autopilot_worker.py` + `autopilot_export.py`. Dokumen ini memakai path nyata).
- `grep -rn "studex-app.vercel.app|onrender.com|localhost:8000"` — tabel §9.
- `grep -n ALLOWED_EXTS/MEDIA_EXTS` — §7.
- `sed -n '813,824p' backend/app/projects.py` — fix 0 dokumen via ask_general sudah ada di production (bug L783/L799 ADDENDUM = kondisi SEBELUM fix; state saat ini sudah `ask_general`). Error FE mapping per error-kind tetap dibutuhkan (C §3).
- `grep -rn "Project Scope" src` = 0 hit → merge §5 berdasar fakta bukan halaman terpisah.
