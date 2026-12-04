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
