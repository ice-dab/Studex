RUN_ID=78b1da8f-01bb-4680-8928-00db83ef064a

# REPORT WAVE5 F4 — AI Research Assistant (grounded ask over docs, no paid API)

Tanggal: 2026-12-02 · Lead: engineering-lead (Web Studio). Status: SELESAI, gate PASS.

## Arsitektur retrieval (yang dibangun)

- Endpoint: POST /api/research/ask {file_id, question} → {answer, mode, citations[{page, snippet, segment_index}]}. Menerima pdf/md/txt/docx (upload via pipeline F1 existing, per-user isolation via owned_file, cleanup TTL 24h reuse F1). Backend: backend/app/research_assistant.py (BARU), router di main.py; commit 6b70380e.
- Retriever: chunking paragraf (fallback blok ~1200 char) + BM25 pure-stdlib (0 dependency baru); chunk menyimpan page (PDF 1-based via fitz per-page) + segment_index global. Query question → top-k chunk.
- Composer interface (retrieve → compose) 2 provider via env RESEARCH_LLM_PROVIDER = ilmu | extractive | auto (default auto):
  - ilmu: reuse ILMU internal gratis (http://localhost:20128/v1, model il/ilmu-glm-5.3) — prompt menyertakan chunk + nomor halaman, sitasi dipost-validasi (page+segment harus cocok chunk nyata; snippet substring/overlap verifikasi).
  - extractive (deterministik): quote chunk teratas + sitasi; answer selalu berprefix label "extractive mode (no AI)" — jujur, bukan fake AI.
  - auto: ILMU (timeout 60s) → gagal/timeout → fallback extractive 200, TIDAK PERNAH 503.
- Tidak ada jalur ke API berbayar (dipegang ILMU_BASE_URL/ILMU_API_KEY env saja).
- UI: src/app/tools/research (auth guard, upload pdf/md/txt/docx, input pertanyaan, panel jawaban + badge mode jujur, sitasi klik → snippet ter-highlight mark + scroll+focus, aria lengkap; mobile 390 + desktop rapi). Nav hanya di AppShell authenticated (landing tidak disentuh). Fix bonus aksesibilitas: .field-input text-base→text-[1rem] text-ink (kontras input putih-di-putih, pre-existing).
- Fix integrasi F1 QA: .env.local NEXT_PUBLIC_API_BASE_URL localhost:8000 → http://127.0.0.1:8210; CORS backend default kini localhost/127.0.0.1 × port 3000/3111 (CORS_ORIGINS env tetap override) — eskalasi QA F1 teratasi, QA E2E verifikasi preflight 200.

## Hasil uji (semua terverifikasi bukti di disk)

- Backend TDD (RED→GREEN): backend/tests/test_wave5_f4.py 16 passed; full regression pytest tests -q: 127 passed, 1 skipped.
- QA independen (test-automation-engineer, builder≠verifier): E2E 27/27 PASS — .lead/wave5/GOAL-F4-QA-RESULT.md, log .lead/wave5/f4qa-run.log, 9 screenshot .lead/wave5/shots/f4qa-*.png (upload→ask→answer+sitasi+klik highlight, PDF multi-halaman sitasi page benar, guard 401, error state, mobile). Commit QA 48c327a.
- Frontend: typecheck lulus, build lulus (NEXT_DIST_DIR .next-f4), unit 6/6. Lint N/A: eslint tidak ter-install di repo (pre-existing).
- Live curl E2E QA + api-tester ke 8210: mode extractive (server lead tanpa ILMU_API_KEY) — fallback jalan sesuai desain; mode ilmu diverifikasi backend-engineer + ai-code-auditor via TestClient dengan key (jawaban grounded, sitasi page benar).

## Gerbang keamanan: PASS (workspace_delegator --gate exit 0)

- appsec-engineer: GATE PASS 8/8 (IDOR 404 teruji 2 akun, path traversal 0, XSS 0, prompt-injection probe gagal menipu sitasi). Temuan AI-01 MEDIUM prompt-injection residual saat mode ilmu aktif (mitigasi system/user role separation + post-validation ada; rekomendasi output-filter saat aktivasi key), AI-02/03 LOW (CORS dev, no rate limit pre-existing), AI-04 INFO (SSRF via env — bukan vuln). .lead/wave5/SECURITY-GATE-F4-APPSEC.md
- ai-code-auditor: GATE PASS (16/16 pytest, 0 kredensial tercommit, label extractive jujur, provider whitelist). Temuan A-01..A-04 MEDIUM/LOW non-blocking (fallback sitasi chunk[0] saat validasi kosong, cabang validasi snippet overlap-3-token longgar, kegagalan ILMU tidak di-log, regex strip array) — daftar rekomendasi 1-commit-per-fix di .lead/wave5/AI-AUDIT-F4.md untuk wave berikut. A-10: endpoint kini juga menerima pptx (wave6 paralel) — sinkron kontrak.
- api-tester: GATE PASS 6/6 (kontrak skema, error mapping 0×500, isolasi, perf 195KB/50 halaman 0.03s, no-spending grep 0 endpoint berbayar, 20 ask beruntun 0.7s). .lead/wave5/API-TEST-F4.md
- Gate file: .lead/wave5/TASK-F4-GATE.md (SECURITY_GATE: PASS + 3 GATE_EVIDENCE memuat RUN_ID).

## Opsi LLM + estimasi biaya untuk sir (TIDAK diaktifkan — docs/LLM-OPTIONS-F4.md)

1. ILMU internal (localhost:20128): Rp 0 — status quo. Catatan: tidak reachable dari Render production; butuh key ILMU_API_KEY dijalankan backend dev, dan saat aktif disarankan output-filter AI-01.
2. OpenRouter free-tier (mis. glm-4-flash/llama): Rp 0 + risiko rate limit/kualitas.
3. OpenAI gpt-4o-mini: ~$0.15/1M input + $0.60/1M output ≈ Rp 24rb per 1000 pertanyaan (asumsi 8k in/500 out).
4. Zhipu glm-4-flash: ~Rp 18-20rb per 1000 pertanyaan.
Rekomendasi dokumen: tetap ILMU/extractive untuk dev; keputusan produksi = sir.

## Sisa wave (F2/F3)

- F2 AV transcript: backend + /transcriber sudah ada (mlx_whisper local); sisa verifikasi end-to-end + batas durasi (open question whisper di Render Linux).
- F3 OCR: TIDAK ADA — butuh keputusan sir (tesseract di image Render vs defer) sebelum dibangun.

## Catatan lingkungan/insiden

- ILMU :20128 hidup sepanjang wave. Backend 8210 lead-owned, tidak direstart anak; server jalan tanpa ILMU_API_KEY → mode extractive di E2E (diharapkan).
- Profil api-tester 3× gagal start (model default "Sonnet" + placeholder env key → 401); diperbaiki lead (config default → il/ilmu-glm-5.3, resolve key literal, bersih auth cache) — attempt 4 sukses, laporan lengkap.
- Dev server 3111 korup (stale .next, milik sesi OWL lain) — tidak dibunuh; QA pakai port sendiri (3112/3113) lalu dimatikan.
- Commit F4 frontend sebagian terbawa commit paralel a22df04 (agent auth-rev2 commit `git add` semua file modified); kode utuh di repo (diverifikasi git show), commit F4 bersih e238a6b berisi dokumen+fix.
- Working tree saat serah: ada modifikasi wave6/wave7/onboarding milik tugas paralel lain (belum selesai) — TIDAK disentuh F4.

## Keputusan yang butuh sir

1. Aktivasi ILMU_API_KEY + output-filter AI-01 (jika mode ilmu mau live di dev/produksi).
2. CORS_ORIGINS eksplisit untuk deploy Render.
3. F3 OCR: tesseract vs defer. F2: batas durasi 60 menit.
4. Push GitHub + deploy produksi (NO push sampai "lanjut").
