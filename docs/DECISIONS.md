# DECISIONS

## 2026-12-04 — RUN_ID=746d7423-0ffd-41c8-801c-b9d457b49921: OOM post-mortem + EBS 16GB + swap 2G + MemoryMax (DevOps)
- Fakta OOM (VERIFIED, /var/log/kern.log + journalctl -k -b -1): OOM-kill uvicorn 2x pada 2026-12-03 18:10:15Z (pid 11259, anon-rss 1551748kB) dan 18:32:38Z (pid 11536, anon-rss 1541004kB), memcg system.slice/studex-backend.service. Kernel-uptime 27081s/28425s = 18:10/18:32Z, BUKAN 03:55/04:18Z (estimasi tugas salah; boot aktual 2026-12-03 10:39Z; journal persistent ada sehingga waktu log = waktu nyata). Pemicu: POST /api/media/transcribe 18:04Z (whisper kecil dimuat di proses uvicorn sebelum fix a474367 "STT child process" + 75ef876 "RLIMIT_AS 3500MB"). Service restart normal, bukan kill, di 03:55–04:20Z (update timer).
- SSM gagal pra-reboot (rc=1 tanpa output) = disk penuh: / 6.8G 100% (avail 976K), root cause swapfile 1.32G yang setengah jadi + cache HF 1.1G + venv 555M. Reboot 04:33:38Z oleh OWL memulihkan SSM.
- Fix (urut, tiap langkah diverifikasi via SSM): (1) EBS vol-039b194cd02d2e769 8->16G gp3 (modify-volume, optimizing; growpart nvme0n1 p1 14677983->31455199 sektor; resize2fs online) -> df 15G, avail 7.8G. (2) /swapfile 1.32G lama dibuang, dibuat ulang 2G (fallocate, chmod 600, mkswap UUID 9ce9fc4a, swapon), fstab `/swapfile none swap sw 0 0`, vm.swappiness=10 di /etc/sysctl.d/99-swap.conf -> swapon --show 2G, free Swap 2047MB, sisa disk 7.0G kosong. (3) Drop-in /etc/systemd/system/studex-backend.service.d/10-memory.conf: MemoryMax=1200M (systemctl show = 1258291200), Restart=always, RestartSec=3 -> unit active, /health 200.
- Drop-in masuk repo: `deploy/systemd/studex-backend.service.d/10-memory.conf` (tahan `git reset --hard` karena bukan file terlacak; dipasang manual di /etc, bukan di worktree /opt/studex, jadi timer update tidak menghapusnya).
- Sisanya >=3GB kosong terpenuhi (7.0G). Port 22/3000/8210/8000 tidak dibuka (semua via SSM; 8000 hanya 127.0.0.1).
- Rekomendasi lanjutan (belum, YAGNI): alarm CloudWatch disk% + mem% untuk instance ini; MemoryMax 1200M > RAM fisik 1834MB artinya cgroup-limit akan kena sebelum OOM global — pantau restart loop via journalctl.

## 2026-12-04 — Q&A latency: no SSE now
- Measured (prod, API with test account, project with docs, 3 asks): 3.7 s, 3.0 s, 4.6 s; workspace-level ask 3.1 s. Mode `ilmu`.
- Earlier "~120 s" = E2E harness artefact: wait-loop ran the full 120 s window and never broke on answer. Not a backend delay.
- Before: 120 s (artefact). After: no code change; real p50 ~3.7 s total, under the 30 s target and near the 5 s first-token target.
- Alternatives: SSE streaming, BM25 index cache. Rejected for now (YAGNI): BM25 over a few chunks is cheap, ILMU dominates and answer is short (max_tokens 700).
- Add SSE when answers exceed ~10 s (large docs, longer outputs). Re-measure per stage then.

## 2026-12-04 — STT segments empty
- Bug: `stt_child._segs` read faster-whisper segment objects as dicts, text came out empty. Fixed `ca1f814`, test added. Prod: "Selamat pagi, hari ini kita membahas metodologi penelitian kualitatif." in 17.7 s.

## 2026-12-04 — Auto-deploy rollback
- `deploy/update.sh` already does: health check after restart, `git reset --hard` to previous commit on pip/alembic/restart/health failure. `deploy/test-update.sh` proves it locally (health dead -> HEAD back to v2). Real-server rollback test blocked on AWS login (BLOCKERS.md).

## 2026-12-04 — RUN_ID=1055500d: rollback prod test + public health gate (DevOps)
- OWL decision: proceed without asking. Rollback uji nyata di EC2 (i-0da832c2d3e7fe2a3, SSM only, no port 22/3000/8210/8000 eksternal terbuka).
- Kode versi: `/health` kini balas `{"status":"ok","build":<BUILD_VERSION>}` dari env `BUILD_VERSION` (commit 7b33ea2, di-revert jadi dea88d1 setelah uji — string build tetap aman, tidak menyentuh fitur).
- update.sh (commit d74c695): tambah `PUBLIC_HEALTH_URL` (default https://api.situdex.space/health) dicek SETELAH health lokal; gagal -> rollback() sama (git reset --hard + pip + restart). Override env tetap didukung.
- Uji nyata EC2 (klon /opt/studex + bare repo lokal, SSM command 54da3b6f): commit "intentional health fail" -> update.sh -> "GAGAL: health ... rollback ke d74c695" -> HEAD kembali d74c695, UPDATE_EXIT=1. Skenario publik (9999 mati) juga rollback. Log tercatat 02:44 UTC.
- Rollback end-to-end via git revert: 7b33ea2 -> dea88d1 (EC2 + Amplify job 9 SUCCEED, buildId FE berubah). Semua kembali ke status quo + update.sh baru.
- ffmpeg 6.1.1-3ubuntu5 ada; openpyxl 3.1.5 di-install ke /opt/studex/venv (tidak ada di requirements.txt — stream A perlu menambahkannya bila dipakai kode).
- Stream A: WIP lokal di-stash (`stream-A-wip ... RUN_ID=1055500d`) — jangan rebase paksa; restore dengan `git stash pop`.

## 2026-12-04 — M1: single base URL + CSP
- API_BASE tunggal di `src/lib/api.ts`, default `https://api.situdex.space`; 8 file FE import; fallback `localhost:8000` dihapus (E-21 grep = 0).
- CSP `next.config.mjs`: `connect-src` memuat `https://api.situdex.space` eksplisit; localhost hanya `NODE_ENV!=="production"`.
- E-27 converter: "Failed to fetch" di uji lokal (port 3100) = artefak CORS (origin lokal tidak di allow-list, opsi preflight 400). Di produksi https://situdex.space: konversi PDF->md SUKSES ("Result m1-retest.md Download"), host API = api.situdex.space saja. Tidak ada perubahan infra.
- Baseline gerbang M1: build rc=0, typecheck rc=0, lint rc=0, pytest 373 pass / 4 fail pre-existing (test_media_child/test_media_queue, env ffmpeg lokal, sama sebelum perubahan M1 — diverifikasi ulang tanpa diff).

## 2026-12-04 — M2: kontrak Q&A 0-dokumen (E-15/E-16)
- BE: respons ask additive `mode:"general"`, `grounded:false`, `degraded_reason`, `search_results` (literature search via helper murni; scoring.py/credibility.py hanya dipanggil, tidak diubah). 0-dokumen -> 200 (bukan 400).
- Pemetaan error FE: 422->validation, 504/408/Abort->timeout, degraded_reason->llm_unavailable, mode=general->no_documents (label "belum ada dokumen"), fetch gagal->offline. 4 kode unik EN/BM.
- TDD: test_m2_ask_contract.py RED 6 fail -> GREEN 10 pass; suite 383 pass / 4 pre-existing (media, ffmpeg env). w21/w14 tanpa edit: hijau.
- Bukti FE: m2_error_kinds.py 9/9 PASS (mock route, 4 kind + badge 390/1440 + daftar DOI search).

## 2026-12-04 — RUN_ID=8c60e0c5: model faster-whisper = small, compute_type=int8, language eksplisit
- Benchmark FLEURS dev (google/fleurs, CC-BY 4.0) di EC2 i-0da832c2d3e7fe2a3 (t4g.small, 2 vCPU, 1834 MB RAM), 12 utt/bahasa (id 166.1s, ms 140.5s audio), jiwer normalisasi lowercase+tanpa tanda baca, RTF median 3 run, ru_maxrss.
- WER% (id auto / id expl / ms auto / ms expl): tiny 57.24/53.71/58.51/56.43 — base 30.04/30.39/29.05/31.95 — small 14.84/14.84/14.11/13.69.
- RTF median (id expl / ms expl): tiny 0.132/0.386 — base 0.193/0.214 — small 0.561/0.614. Peak RSS: tiny ~390 MB, base ~391 MB, small ~719 MB.
- Keputusan: small + int8 + language eksplisit ("id"/"ms"). WER small ~14% vs base ~30% vs tiny ~55%; RTF 0.56–0.61 masih <1 (real-time); RSS 719 MB muat di 1834 MB (sisanya ~1.1 GB untuk OS + gunicorn/ILMU — perlu pemantauan swap saat konkurensi). Mode auto lebih lambat (deteksi bahasa per utt) dan WER lebih tinggi di tiny; deteksi bahasa whisper sering salah tebak id/ms (kembar dekat), jadi language eksplisit dari FE.
- Anomali "base 1.19 vs small 0.61" (satu run lama): TIDAK terulang. Pengukuran ulang 3x median: base 0.19–0.32, small 0.56–0.95, small selalu lebih lambat (konsisten ukuran model). Run 1.19 = noise single-run (CPU steal/load saat itu), bukan properti model.
- WER small id/ms < 30% → BLOCKERS medium-upgrade TIDAK dipicu.

## 2026-12-04 — M3: allow-list tunggal filetypes.py + GET /api/filetypes + xlsx (E-12/E-13/E-14)
- Source of truth ext -> kind/kategori = `backend/app/filetypes.py` (BARU). `workspace.ALLOWED_EXTS`/`EXT_TO_KIND` dan `media.MEDIA_EXTS` derive (nama konstanta tetap, import lama tidak putus). `_AUDIO_EXTS` (media.py) tetap literal lokal — detail internal ffmpeg decode, bukan allow-list.
- `GET /api/filetypes` (main.py): publik, tanpa auth, 200. Body `{document, image, audio, video, research_ask, converter, max_mb}` — hanya metadata ext + max_mb, tanpa rahasia.
- xlsx ditambahkan: kind "xlsx" di EXT_TO_KIND; kategori document + research_ask; ekstraksi openpyxl (lazy import, read_only + data_only) di `doc_chunks` — cabang baru saja, bm25_rank/doc_chunks ranking/ask_question tidak diubah. xlsx malformed/import gagal -> HTTPException 400 -> caller `_do_ask` lewatkan ke `skipped_files` (pola w21), bukan 500.
- `openpyxl>=3.1` masuk `backend/requirements.txt` (sudah terpasang lokal 3.1.5; EC2 /opt/studex/venv juga sudah 3.1.5 per catatan RUN_ID=1055500d).
- pptx: sudah didukung ekstraksi; kini eksplisit di kategori research_ask + document (semantik kode sudah benar, hanya dideklarasikan).
- FE: `src/lib/accepted.ts` fetch sekali (cache promise modul) + fallback statis bertanda komentar "offline fallback"; `ACCEPTED_EXTS`/`MAX_MB` tetap diekspor (nilai fallback) untuk validasi sinkron sebelum fetch selesai. helpers.ts (pdf, research) re-export dari accepted.ts; transcriber/project/pdf/research page render `accept=` dari state hasil fetch (bukan fallback) — QA lokal (PORT=3100, proxy route ke BE 8211) membuktikan /tools/pdf menerima `.pdf,.md,.txt,.docx` (tanpa xlsx) sementara fallback statis memuat xlsx = data-driven.
- `MAX_MB`/batas 25 MB tetap konstanta (scope OUT M3); CONVERTER_EXTS = input yang benar-benar diterima /pdf/convert (pdf, md, txt, docx) — B-architecture memuat image juga via target pdf; konverter UI FE hanya menerima 4 ext dokumen (kompatibel pdfstudio: image hanya via kind internal, bukan upload ext baru).

## 2026-12-04 — RUN_ID=0f727129: M4 commit + M7 sub-langkah
- M4: hero-fidelity 8 FAIL pra-ada identik di HEAD bersih & working tree (bukti docs/REDESIGN/m4-report.md). Ekspektasi header test = "situdex / search" (OWL).
- Commit M4 hanya file milik FE (src/, scripts/qa-shots, README, test fidelity, docs). Tidak menyentuh backend/app/pdfstudio.py, backend/tests/test_oom_fix.py, backend/scripts/qa_latency_bench.py.

## 2026-12-04 — STT child cgroup (RUN_ID=20bf99d4)
- Bukti: child `app.stt_child` (pid 5667) `/proc/<pid>/cgroup` = `0::/system.slice/studex-backend.service`, sama dengan uvicorn (pid 3142); `systemd-cgls -u studex-backend` menampilkan keduanya. Satu cgroup -> RSS child (~550-720 MB, peak model small) dihitung ke MemoryMax=1200M API; OOM cgroup bisa membunuh API.
- Keputusan: `systemd-run --scope -p MemoryMax=1000M -p MemorySwapMax=512M` (diff terkecil, tanpa unit baru) dibungkus di `media_worker._child_cmd`, opt-in env `STT_SCOPE_PROPS` (kosong = perilaku lama; test/dev macOS tak terpengaruh). User `studex` boleh `systemd-run --scope` system-level (rc=0 diuji; `--user` gagal tanpa bus, tidak dipakai). Drop-in backend + `MemorySwapMax=512M`. Tes `test_child_cmd_scope_opt_in`; pytest 394 pass / 1 skip.
- Terpasang EC2 (HEAD 4c17b54): drop-in 10-memory.conf, `STT_SCOPE_PROPS` di /etc/studex/backend.env, backend restart; MemoryMax=1200M, MemorySwapMax=512M, NRestarts=0, health 127.0.0.1 + api.situdex.space = 200.
- Konkurensi (API akun uji): 2x STT small id-speech.mp4 + 3x Q&A sample.pdf + 3x convert (md/txt/docx) bersamaan: semua 200, STT done 2/2 (slot tunggal, berurutan), 0 job hilang. Peak: scope STT #1 794 MB, #2 919 MB (swap peak 0), backend API memory.peak 131 MB (swap.peak 0), NRestarts=0, OOM kernel 0.
- Catatan: RSS child 919 MB < MemoryMax scope 1000M, margin tipis; naikkan hanya bila model diganti medium.
RUN_ID=20bf99d4-2109-4917-b408-e1a5ce509f6e
- M7 (RUN_ID=0f727129): halaman proyek diganti layout 3 kolom (src/components/project/*). Keputusan: (a) AppChrome memilih ProjectShell bila path = /workspace/{wid}/project/{pid} (Sidebar/TopBar global tidak dirender di sana; route lain tidak berubah). (b) Proposal Advisor + Project Scope = mode composer (Chat / Literature Search / Research Assistant / Research Advisor); Project Scope = mode Chat (askProject, cakupan proyek). Endpoint lama dipakai apa adanya: POST /workspaces/{w}/projects/{p}/ask, POST /api/search + POST /projects/{p}/documents/from-paper, POST /api/research/ask, POST /api/research/advisor. Tanpa perubahan backend. (c) Dropzone teks dari GET /api/filetypes (research_ask + max_mb) via lib/accepted. (d) Breakpoint: sidebar inline >=768, menu drawer <768; panel kanan inline >=1024, drawer <1024 (aturan 3 breakpoint 0/768/1024). (e) Palet token hijau Studex (--accent #0E6F59), serif Newsreader judul; bukan ungu. (f) Tab Settings = info read-only default workspace (belum ada endpoint ubah setelan proyek; tambahkan bila backend siap). (g) Quick Resources: Proposal Rubric -> mode Advisor; Guidelines/Outline -> prefill pertanyaan Chat (tidak ada dokumen template di backend).
- M7 verifikasi lokal: tsc 0, next build 0, lint 0 (2 warning lama), node --test logic.test.mjs 6/6. Sub-langkah M7a-d dikerjakan dalam satu rilis karena saling bergantung (shell, chat, panel memakai satu context); bukti browser per lebar di evidence/m7-*.png.

RUN_ID=0f727129-fcb2-41b4-a869-5e01f3377585

## 2026-12-04 — OOM: pemetaan endpoint + hardening raster PDF (backend-engineer)
- Pemetaan (journalctl -u studex-backend via SSM, read-only): kernel-uptime 27081s/28425s = 2026-12-03 18:10:15Z / 18:32:38Z (bukan 03:55/04:18Z 04-Des). Request sebelum kill: 18:02:43 & 18:04:08 `POST /api/media/transcribe` 202, 18:09:44 & 18:09:59 `POST /api/media/transcribe` 202 -> 18:10:15 `status=9/KILL result 'oom-kill'`; 18:32:08 `POST /api/media/transcribe` 202 -> 18:32:38 KILL. Penyebab = /api/media/transcribe (whisper di proses uvicorn), sudah diperbaiki a474367 (child process) + 75ef876 (RLIMIT_AS). Konfirmasi DevOps RUN_ID=746d7423.
- Pembanding: 18:00:53-18:01:34 `POST /api/pdf/convert` x4 = 200, tanpa kill (bukan pemicu). Sebelumnya 17:56-18:00 `POST .../projects/<id>/ask` 500 (pptx KeyError 'rId2'), bukan memori.
- Hardening terpisah (bukan penyebab OOM): pdfstudio `/api/pdf/convert` target=images dan `/api/pdf/compress` standard/strong render semua halaman. Fix: `PDF_MAX_PAGES=120` -> 413, `fitz.TOOLS.store_shrink(100)` per halaman, `del pix`. Ditemukan+diperbaiki bug: `doc.page_count` dipakai setelah `doc.close()` (ValueError) di cap compress.
- RSS file SAMA (PDF scan JPEG 1600x2200, dibuat `scripts/oom_rss_measure.py --make`; path `$TMPDIR/oom/scan100.pdf` 16.5MB/100 hal, `scan40.pdf` 6.6MB/40 hal; TMPDIR=/Users/khalisalfaruq/.hermes/profiles/backend-engineer/cache/scratch), peak ru_maxrss delta macOS, TestClient: images (scan100) SEBELUM 289MB (peak 494) -> SESUDAH 42MB (peak 246). compress standard (scan40) SEBELUM 580MB (peak 744) -> SESUDAH 315MB (peak 479); (respon 413 "File exceeds 25MB limit" di _save karena output PNG > 25MB, puncak diukur saat render). Catatan jujur: compress hanya turun ~46%, bukan terbatas penuh; fixture lokal macOS, bukan t4g.small.
- Tes `backend/tests/test_w22_oom_fix.py` (5): RED di kode lama = 5 fail (RSS 2x + cap 3x); GREEN setelah fix. Sensitif: revert pdfstudio.py ke HEAD -> gagal. Pytest penuh: 399 pass, 1 skip (baseline 393 + 5 baru + 1). Catatan: test_smoke.py bergantung urutan/modul-global; fixture test baru memakai `make_client` conftest agar tidak mencemari.
- `backend/scripts/qa_latency_bench.py` BUKAN milikku (stream lain) -> tidak di-commit.
- RUN_ID=19865565-d1d5-42fa-90e6-27dba9385bbc

## 2026-12-04 — M7r: tanpa penanda berbayar, radius 12, ikon, menu akun, Quick Resources, state dokumen (frontend-engineer)
- Keputusan sir 1 (tanpa fitur berbayar): kartu akun kini nama + peran ("Student"/"Pelajar"); `C.plan` dihapus; copy "Free plan/Pelan percuma" hilang. Tidak ada badge "Pro" di repo (grep Pro|Premium|Upgrade|plan|pricing|billing|subscribe|berlangganan|paket|pelan = hanya false positive: tier kredibilitas, subscribe useSyncExternalStore, "pelan" tak ada). Dibuang juga FAQ landing lama `landing.faq3Q/A` ("gratis semasa akses awal", key tak dipakai komponen) EN+BM dan label "ILMU (internal, free)" -> "ILMU (internal)". Tidak ada gate fitur by plan.
- Keputusan sir 2 (radius): token `--radius-md` 8->12 (kartu), `--radius-sm` 6->8 (tombol/chip/input); Tailwind literal `rounded-[8px]` kartu/modal(10) -> 12, `rounded-[6px]` -> 8.
- Keputusan sir 3 (ikon): tambah `chat`, `book`, `logout`, `check` ke PATHS `V2Icon` (stroke lucide-style 24x24). Tanpa library baru. Chat = tiap proyek di daftar Projects (sidebar proyek + kartu workspace); buku = empty state dokumen/proyek.
- Keputusan sir 4: `src/components/v2/AccountMenu.tsx` (Settings, bahasa EN/BM radio, Log out), `aria-haspopup=menu`, `aria-expanded`, panah/Home/End, Escape tutup + fokus balik, klik luar tutup. Dipakai di Sidebar dashboard dan ProjectSidebar.
- Keputusan sir 5 (Quick Resources): backend TIDAK punya tipe/tag dokumen instruksi (WsDocument hanya `kind` tipe file + `source`). Heuristik FE `isInstructionDoc` (nama berisi rubric/rubrik/guideline/garis panduan/instruction/arahan/assignment/brief/marking/grading/syllabus/requirement, source=upload). Keterbatasan: berbasis nama file; nama tak cocok = tidak terdeteksi; false positive mungkin. Bila ada, tampil dokumennya (klik -> mode Research Assistant, dokumen terpilih, prefill ringkas persyaratan); bila belum ada, template bawaan jadi saran. Backend tidak diubah.
- Keputusan sir 6 (state dokumen): empty state dokumen (ikon buku + judul + penjelasan); upload ditolak tipe (menyebut daftar tipe diizinkan), ukuran (batas + ukuran file), 400/413/415/422 dari server ("ditolak"), jaringan putus (status 0, "Connection lost"); semua `role=alert`. Logika `uploadErrorCode` + `isInstructionDoc` dites (node --test 8/8).
- Gerbang lokal: tsc 0, next lint 0 (2 warning lama), next build 0.
RUN_ID=0eff2f53-24f9-4508-9a98-94b74622b86b
- RUN_ID=9b2229d7-4508-4594-808b-ff060068c67d

## 2026-12-04 — Gerbang tes cepat: pytest-xdist + marker slow (backend-engineer)
- Tujuan: gerbang deploy `pytest -n auto -m "not slow"` < 2 menit di macOS; suite penuh tetap hijau sebelum milestone ditutup; tanpa menyentuh src/ dan tanpa mengubah logika aplikasi.
- Deps: `pytest-xdist>=3.6` ditambah ke `[project.optional-dependencies].dev` backend/pyproject.toml (dev saja; requirements.txt runtime tidak diubah; EC2 tidak terpengaruh). Terpasang di .venv lokal.
- Marker `slow` didaftarkan di `[tool.pytest.ini_options].markers`. Kandidat berdasar `--durations=0` (serial 6m59s): tes STT/media memakai stub (semua < 1.3s, TIDAK ditandai); lambat nyata hanya 2 tes RSS OOM di tests/test_w22_oom_fix.py (15.2s + 8.3s; membuat PDF 100/40 hal + ukur ru_maxrss proses terpisah) -> ditandai `pytest.mark.slow`. PDF besar lainnya (wave5/wave6) 30-85s per tes di serial, tapi hanya ~3s di bawah xdist karena paralel — ditandai akan mengecilkan jangkauan gerbang tanpa perlu; tidak ditandai.
- Keamanan xdist: semua fixture memakai `tmp_path` per-tes (sqlite + workspace terpisah, conftest + w19 own fixture), tidak ada DB/tmp bersama. Diverifikasi 2x penuh: GATE `not slow` = 397 pass/1 skip, 28.9s lalu 56.8s (target <120s ✓, margin >2x). FULL = 399 pass/1 skip, 51.0s lalu 93.0s. Banding baseline serial 393+ pass (sebelum w22): kini 399 pass = baseline + 6 (5 tes w22 + delta lain di HEAD 41b388c). Angka identik antar 2 run; 0 fail di kedua mode (1 flake `test_w19_autopilot.py::test_pause_resume_stop` UNIQUE run_events(run_id,seq) muncul sekali di run pengukuran pertama serial-mau-xdist; serial 4x berikut + 4 run verifikasi = hijau; race pause-vs-worker-event sudah ada sebelum xdist, bukan caused oleh xdist; dicatat, tidak diubah — di luar scope).
- Sensitivity: worktree /tmp/wt-sens @62d173c, `git checkout 6ff47d5 -- backend/app/pdfstudio.py` (revert fix OOM PDF) -> `pytest tests/test_w22_oom_fix.py` = 5 failed (2 RSS + 3 cap). Gerbang sensitif thd fix. Worktree dibersihkan.
- Perintah: gerbang deploy = `python -m pytest -n auto -m "not slow"`; suite penuh (background, output ke file) = `python -m pytest -n auto`.
- Commit file spesifik: backend/pyproject.toml, backend/tests/test_w22_oom_fix.py, docs/DECISIONS.md. `git add -A` tidak dipakai (file `backend/scripts/qa_latency_bench.py` untracked bukan milik task ini, tidak di-commit). Tidak push (OWL push).
RUN_ID=3d43d648-fc61-4955-a47c-27bbe583185c
- Verifikasi M7r (RUN_ID ini): Amplify production SUCCEED @27707d3. QA live scripts/qa-shots/{m7r_live,m7r_dom,m7r_pages}.py: hscroll 0 semua halaman/lebar (390/768/1440), console 0 (kecuali ERR_FAILED yang dibuat saat uji state galat), sentuh >=44px (kecuali skip-link sr-only), teks isi >=16px; radius DOM: kartu 12px, tombol/chip/input 8px; menu akun keyboard/Escape OK; 4 state dokumen terbukti live (upload .exe ditolak + daftar tipe diizinkan; 26MB PDF ditolak dengan ukuran; network abort -> alert + retry; MD upload sukses -> dokumen instruksi muncul di Quick Resources, mode Research Assistant). vision_analyze provider 503/403 (sama seperti M7) — bukti visual = screenshot + DOM, perbandingan mockup vs live oleh manusia/Claude ditunda. Diff tersisa: ~/workspace/p0/evidence/m7-diff.md.
- Kredensial QA dari creds.tmp tidak dicetak; akun uji dipakai apa adanya.
- git: commit d0c315c direbase jadi 27707d3, di-push ke production via branch sementara (tanpa menyertakan commit backend 62d173c milik backend-engineer; OWL yang push itu).
- M8 backend lanjutan (RUN_ID ini): regresi wave7 = `_do_ask` workspace tanpa session_id membuat thread baru padahal sesi 'General' sudah auto-dibuat -> 2 sesi. Fix kode: ask workspace-level tanpa session_id memakai sesi 'General' (projects.py). test_delete_account: hapus user via `delete(User).where(id)` (bukan db.delete(user) pada objek sesi lain) + fixture test reload `app.account` (SessionLocal basi = DB test lain). Gate pytest -n auto -m "not slow": 408 passed, 1 skipped, 0 failed (docs/m8-pytest-gate.txt). BELUM: UI hapus akun, UI sesi General (frontend). Tidak push.
RUN_ID=98875b88-adf3-444a-bf5d-74842ca79bf9
