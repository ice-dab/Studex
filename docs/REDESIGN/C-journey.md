RUN_ID=ba5426b6-d989-4328-a30c-e2f7492f5231

# C — User Journey Utama Redesign Situdex Fase 1

Enam journey utama, urut sesuai brief. Route & endpoint konsisten dengan B-architecture.md (dan Deliverable E untuk error states). Semua path dirujuk dari struktur nyata `src/app/` (verifikasi §B-12).

Konvensi tiap journey: Langkah → Halaman/Route → State penting → Error state.

---

## Journey 1 — Pengguna baru: sign-up → onboarding → Literature Search quick use (tanpa proyek)

| # | Langkah | Route | State penting | Error state |
|---|---|---|---|---|
| 1 | Buka situdex.space → landing | `/` → `/landing` | Landing identity "instrument panel akademik" (dipertahankan, B §10) | Offline/BE down: landing tetap render (static), CTA login tetap berfungsi |
| 2 | Klik sign-up | `/(auth)/signup` | form: email, password; validasi client; submit `POST /api/auth/signup` (main.py L348) | email dipakai (409/duplicate) → pesan spesifik; network → "offline" message; 429 rate-limit (auth_rate_limit) → pesan coba lagi |
| 3 | Login otomatis / login manual | `/(auth)/login` | `POST /api/auth/login` (L363) → token disimpan (useAuth) | kredensial salah → inline error; 429 → rate-limit message |
| 4 | Onboarding 3 langkah | `/onboarding` | step 0: field+department (wajib field); step 1: research topic; step 2: level, study year, preferred language; submit `POST /api/profile` (L394) + `GET /api/workspaces` (auto-create workspace default, idempotent) | profil gagal simpan → tetap bisa lanjut (error banner, retry); BE down → ApiError offline state; redirect ke `/login` bila token expired (sudah ada useAuth guard) |
| 5 | Dashboard pertama kali | `/dashboard` | empty state: tanpa workspace/project → CTA "Literature Search" + "Media Transcribe" + "File Converter" (quick use tanpa proyek — B §2); nav global flat, History paling bawah | `GET /api/dashboard` 5xx → ErrorBlock + retry; loading → skeleton (pola SkeletonRows existing) |
| 6 | Literature Search quick use | `/search` | input query → `POST /api/search` (L248, via src/services/search.ts + cache); hasil: list paper + CredibilityBadge; simpan ke workspace/project via picker (`savePaperToProject`) atau "My Library" | query kosong → disable submit; 0 hasil → empty state "coba istilah lain / perluas tahun"; BE/timeout → ErrorBlock offline; hasil besar → loading skeleton per baris |

Catatan: pengguna BARU boleh memakai semua tool global tanpa proyek (Dashboard, My Library, Literature Search, Research Assistant, Media Transcribe, File Converter, History). Journey berakhir di: hasil search tersimpan (opsional) atau lanjut Journey 2.

---

## Journey 2 — Membuat proyek → upload files + instructions → Literature Search DI PROYEK

| # | Langkah | Route | State penting | Error state |
|---|---|---|---|---|
| 1 | Buat workspace (bila belum) | `/workspace` → `/workspace/[id]` | `POST /api/workspaces` (projects.py L279); tipe workspace menentukan template saran project (`GET /workspaces/{wid}/templates` L389) | nama kosong → validasi; duplicate nama → 400 spesifik; offline → ErrorBlock |
| 2 | Buat project | `/workspace/[id]` | `POST /workspaces/{wid}/projects` (L442); field: name, purpose (satu baris "kenapa proyek ini ada" — db.py L303); suggestion template | validasi nama; 404 workspace; offline |
| 3 | Masuk halaman proyek 3 panel | `/workspace/[id]/project/[pid]` | Panel KANAN: Project Files (upload `POST /workspaces/{wid}/projects/{pid}/upload` L544, MAX 25 MB), Project Instructions (file rubrik/aturan bab — upload sama, ditandai instruction; kind apa pun yang bisa diparse), Research Assets; Panel TENGAH: chat role-sessions kosong → CTA pilih role | 404/403 project (not found/forbidden — errKey existing); upload ditolak ext (validasi client via GET /api/filetypes, B §7) → pesan `Unsupported file type .ext. Allowed: …`; >25 MB → pesan ukuran; unparseable file → per-file skip warning dari BE (skipped_files) — TIDAK 500 |
| 4 | Pilih role "Literature Search" di panel kiri | project page (session role `search`) | Bila BELUM ada dokumen instruksi (Project Instructions kosong): agent MEMBUKA PERCAKAPAN dan bertanya klarifikasi bertahap: (1) topic, (2) research question, (3) field, (4) level (undergraduate/masters/phd — selaras Profile), (5) year range, (6) publication types, (7) language; DEFAULT 25 hasil, atau jumlah yang user minta. Bila instructions/rubrik ADA: agent derives criteria dari dokumen itu dan bertanya lebih sedikit (ADDENDUM §1) | chat submit saat BE down → error-kind "offline" (bukan generic); ILMU unavailable → mode fallback terlabel ("extractive"/general, mode indicator di composer); LLM timeout → pesan retry spesifik |
| 5 | Agent menjalankan search | project page, stage "searching" | memakai `POST /api/search` yang SAMA dengan global (B §6); hasil diringkas di chat dengan sitasi; paper dipilih → `POST /api/projects/{pid}/documents/from-paper` (L592) masuk Research Assets; dokumen menjadi konteks untuk role Assistant/Advisor | 0 hasil → agent mengusulkan broadening (tahun, istilah) di chat, bukan empty error; save gagal → toast spesifik (403/404/duplicate) |
| 6 | Lanjut ke Journey 3 (assistant/advisor) atau 4 (autopilot) | project page | state: project punya files + instructions + saved papers | — |

Klarifikasi agent = pertanyaan chat bertahap dengan quick-reply chips (state disimpan di session chat, bukan form terpisah) — nilai default diambil dari Profile bila sudah diisi saat onboarding (field, level, language).

---

## Journey 3 — Research Assistant / Research Advisor di proyek (3 panel)

| # | Langkah | Route | State penting | Error state |
|---|---|---|---|---|
| 1 | Pilih role "Research Assistant" di panel kiri | `/workspace/[id]/project/[pid]` | chat tengah: konteks = files + instructions proyek (BM25 grounding — research_assistant.py `ask_question` via `projects.py` ask L843); session persist (`AskSession.scope_type='project'`, + kolom `role` — B §3); composer menampilkan mode indicator (ilmu/extractive) | 0 DOKUMEN di scope: BE sudah menjawab via `ask_general` (projects.py L813) dengan JAWABAN TERLABEL "bukan dari dokumen Anda" — FE merender label terlihat (mode general + disclaimer), BUKAN error; ILMU unavailable → fallback extractive/general + label; timeout → retry message; file unparseable → skipped_files tampil sebagai catatan kecil (bukan error) |
| 2 | Baca jawaban + sitasi | chat tengah | sitasi [n] → klik men-scroll ke file sumber di panel kanan; provenance file/page tampil | sitasi tanpa sumber (rare) → marker "[unsourced]" terlabel jujur (aturan no-fabrication) |
| 3 | Pilih role "Research Advisor" | panel kiri → role `advisor` | advisor memakai `advisor.py` grounded (`POST /api/research/advisor/grounded` L373): probe rubrik deterministik BM25 (criteria PRESERVE) + diskusi ILMU di atas checklist, TIDAK menggantikan checklist; panel kanan menampilkan dokumen rubrik yang dipakai | probe 0 dokumen rubrik → advisor bilang perlu upload rubrik/instructions dulu, tawarkan quick-link upload panel kanan; LLM unavailable → checklist deterministik tetap tampil (advisor fallback path) + label |
| 4 | Kelola konteks | panel kanan | Project Files: upload/detach (`uploadProjectFile`/`detachProjectFile`); Project Instructions: tandai file sebagai instruction (rubrik, aturan bab — merge Project Scope: form purpose/status inline, B §5); Research Assets: papers, matrix, synthesis, drafts | detach file yang dipakai session aktif → session berjalan dengan scope docs terbaru (BE rebuild chunks per ask) |

Error FE mapping WAJIB ter-petakan per kind (ADDENDUM §4): no documents (→ labeled general answer), LLM unavailable (→ fallback + label), timeout (→ retry), validation/file rejected (→ pesan spesifik .ext/ukuran). Tidak ada satu generic message.

---

## Journey 4 — Autonomous Research Agent (autopilot 8 stages) dari halaman proyek

| # | Langkah | Route | State penting | Error state |
|---|---|---|---|---|
| 1 | Buka panel "Autopilot" di panel kiri project | `/workspace/[id]/project/[pid]` | Brief proyek: `GET /projects/{pid}/brief` (autopilot_routes.py L130), editable `PUT /projects/{pid}/brief` (L149); prasyarat disarankan: instructions + files ada | brief kosong → wizard kecil inline (bukan page baru); project 404/403 |
| 2 | Mulai run | project page | `POST /projects/{pid}/autopilot/runs` (L190, 202 async) → worker 8 stages: plan → search → read → outline → draft → verify → revise → export; progress via `GET /runs/{run_id}/events` (L284); stage verify = cek DOI + retraction tiap sitasi via Crossref/OpenAlex | LLM unavailable mid-run → stage error terlabel, `POST /runs/{run_id}/retry-stage` (L362); worker down → status "paused/error" + resume |
| 3 | Pantau progress | panel tengah (mode autopilot) | per-stage: status pending/running/done/failed + disclosure jujur (`GET /runs/{run_id}/disclosure` L511 — AI-assisted labeling); pause/resume/stop (L312/L326/L340) | stage failed → tampil alasan stage + retry per-stage (bukan restart total); events timeout → polling backoff + status stale indicator |
| 4 | Ambil hasil | panel kanan Research Assets | `GET /runs/{run_id}/artifacts` (L396) + download (L412); versions + restore (L432-L473); draft edit `PUT /projects/{pid}/draft` (L488) | artifact hilang (pruned) → empty state + explanation; verify menemukan sitasi gagal → tampil daftar sitasi bermasalah (bukan silently drop) |

Catatan konservasi: tes `autopilot_*` dan `test_w19*` TIDAK disentuh (ADDENDUM). Autopilot FE belum ada sama sekali (grep src = 0) — panel ini konsumsi murni endpoint existing.

---

## Journey 5 — Media Transcribe / File Converter quick use

| # | Langkah | Route | State penting | Error state |
|---|---|---|---|---|
| 1 | Media Transcribe | `/transcriber` (nav global) | upload audio/video (accept dari `GET /api/filetypes` kategori audio|video — B §7, hapus hardcode lokal); `POST /api/media/transcribe` (media.py L169, 202 job) → poll `GET /api/media/jobs/{job_id}` (L210); hasil transcript → summarize (L236) / export (L292) | STT NOT CONFIGURED (provider key belum ada — hosted STT di swap point `transcribe_audio` L66): UI menampilkan "transcription not configured" + info key yang dibutuhkan (BLOCKERS.md), BUKAN error generik; file ditolak ext (mp3/wav/m4a/mp4 only) → pesan spesifik; ffmpeg/mp4 extract fail → pesan "audio stream tidak terbaca"; job stuck → timeout indicator + cancel |
| 2 | File Converter | `/tools/pdf` (nav global) | upload dokumen (allow-list converter dari /api/filetypes); operasi PyMuPDF (pdfstudio.py) | "Failed to fetch" → cek dulu di https://situdex.space (ADDENDUM: kemungkinan stale DNS — sudah di-flush); bila masih gagal: pesan network + retry, upload file ditolak → pesan ext/ukuran spesifik |
| 3 | (opsional) Lampirkan hasil ke proyek | dari transcriber/converter → picker workspace/project | hasil export masuk Research Assets proyek via files | picker error → toast spesifik |

---

## Journey 6 — History (paling bawah nav global)

| # | Langkah | Route | State penting | Error state |
|---|---|---|---|---|
| 1 | Buka History | `/history` (item PALING BAWAH sidebar global — B §2) | daftar topik riset: `GET /api/history` (main.py L430); rows: query, purpose (PURPOSE_LABEL), jumlah paper, tanggal, StatusPill; page size 25/50/100 (SIZES existing) | BE down → ErrorBlock + retry; 0 item → empty state "mulai Literature Search pertama Anda" + CTA ke /search |
| 2 | Buka detail topik | `/research/[id]` | `GET /api/topics/{topic_id}` (L478): ResultsList, PrismaFlow, CitationChart, summary; kredibilitas via CredibilityBadge | 404 topik → not-found state + back to history; offline → ErrorBlock |
| 3 | Rerun / lanjut | `/research/[id]` | `RunResearchInline` (`POST /api/research/{topic_id}/run` L548); draft via `/api/research/{topic_id}/draft` (L679) | rerun timeout → status + retry; LLM unavailable → honest fallback label |
| 4 | Simpan hasil ke Library/proyek | `/library` (My Library) | papers tersimpan (`source='search_saved'`), paper AI per-paper (paper_ai.py, cache) | — |

History juga mencatat entry untuk transcribe/converter jobs? SAAT INI tidak (GET /api/history = research topics). Keputusan (kecil, YAGNI): tetap research-only di fase 1; job media punya list sendiri di /transcriber. Dicatat sebagai rekomendasi lanjutan, bukan scope.

---

## Konsistensi lintas dokumen

- Route & endpoint: sama dengan B §2-§7 (nav global, 3 panel, modul shared, allow-list tunggal).
- Error states: selaras Deliverable E — FE memetakan error-kind {no documents, LLM unavailable, timeout, file rejected, STT not configured, offline/rate-limit} ke pesan BERBEDA (bukan satu generic). Kondisi "0 dokumen" = jawaban terlabel via `ask_general` (backend fix sudah ada di production — projects.py L813).
- Empty/loading/success/skeleton: tiap journey punya (pola existing: PageShell, SkeletonRows, ErrorBlock, StatusPill, ComingSoon).
- Semua journey mobile-responsive: panel kiri jadi drawer, kanan jadi sheet (pola drawer Sidebar.tsx).
