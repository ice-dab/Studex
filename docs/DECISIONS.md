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

## 2026-12-04 — M1: single base URL + CSP
- API_BASE tunggal di `src/lib/api.ts`, default `https://api.situdex.space`; 8 file FE import; fallback `localhost:8000` dihapus (E-21 grep = 0).
- CSP `next.config.mjs`: `connect-src` memuat `https://api.situdex.space` eksplisit; localhost hanya `NODE_ENV!=="production"`.
- E-27 converter: "Failed to fetch" di uji lokal (port 3100) = artefak CORS (origin lokal tidak di allow-list, opsi preflight 400). Di produksi https://situdex.space: konversi PDF->md SUKSES ("Result m1-retest.md Download"), host API = api.situdex.space saja. Tidak ada perubahan infra.
- Baseline gerbang M1: build rc=0, typecheck rc=0, lint rc=0, pytest 373 pass / 4 fail pre-existing (test_media_child/test_media_queue, env ffmpeg lokal, sama sebelum perubahan M1 — diverifikasi ulang tanpa diff).
