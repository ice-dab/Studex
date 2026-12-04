# DECISIONS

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
