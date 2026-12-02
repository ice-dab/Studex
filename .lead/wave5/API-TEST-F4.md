RUN_ID=78b1da8f-01bb-4680-8928-00db83ef064a

# API-TEST-F4 — POST /api/research/ask + pendukung (upload/download/cleanup)

Tanggal: 2026-12-02 | Target: http://127.0.0.1:8210 (live, lead-owned, tidak di-restart) | Akun QA dibuat sendiri: qa-72b86e57-a / qa-72b86e57-b @apitest.local
Metode: black-box, script httpx (path di bawah). Tidak ada commit, tidak ada perubahan kode.

## Ringkasan verdict per paket

| Paket | Uji | Verdict |
|---|---|---|
| P1 Kontrak skema | happy path upload md -> ask -> 200 | GATE: PASS |
| P2 Status/error mapping | 401/404/422/400, upload .exe, ask kind image, cleanup clamp | GATE: PASS |
| P3 Isolasi 2 akun | A ask file B -> 404, no leak | GATE: PASS |
| P4 Perf kasar | doc 195KB/50 "page" -> ask 0.03s | GATE: PASS |
| P5 No-spending | provider ILMU :20128 / extractive, tanpa API berbayar | GATE: PASS |
| P6 20 ask beruntun | 20x200, total 0.7s | GATE: PASS |

Verdict keseluruhan: GATE: PASS (6/6 paket).

## Tabel hasil (http code + JSON ringkas)

| # | Request | Status | Response (ringkas) |
|---|---|---|---|
| 1 | POST /api/auth/signup (A, B) | 201 | {token, user_id, email} x2 |
| 2 | POST /api/files/upload doc-a.md (A) | 201 | {file_id: "4f4ab0f4…", kind: "txt"} |
| 3 | POST /api/research/ask {file_id, question} (A) | 200 | {answer, mode: "extractive", citations: [3x {page:1, snippet, segment_index}]} — skema valid (field lengkap, tipe benar) |
| 4 | GET /api/files/download/{id} (A) | 200 | bytes=8824, content-type text/markdown (round-trip OK) |
| 5 | POST /api/research/ask tanpa token | 401 | {detail: "Missing bearer token"} |
| 6 | POST ask file_id sampah | 404 | {detail: "File not found"} |
| 7 | POST ask file_id milik B, auth A | 404 | {detail: "File not found"} — SECRET_B TIDAK muncul di response (leak=False) |
| 8 | POST ask question "" | 422 | {detail: [{type: "string_too_short", loc: [body, question]}]} |
| 9 | POST ask question 10.000 chars | 422 | {detail: [{type: "string_too_long", max 2000}]} |
| 10 | POST upload evil.exe | 400 | {detail: "Unsupported file type: .exe"} |
| 11 | POST ask file kind=image (png) | 400 | {detail: "File kind not supported for research ask"} |
| 12 | POST ask file_id uuid valid (row terhapus/simulasi) | 404 | {detail: "File not found"} |
| 13 | POST /api/files/cleanup?ttl_hours=0 (A) | 200 | {deleted: 0, ttl_hours: 24.0} — clamp TTL bekerja, file fresh tidak terhapus massal |
| 14 | P4: upload big.md 195.707 bytes (50 page) + ask | 200/200 | upload ~0s, ask 0.03s (<30s), mode extractive, n_cit=3 |
| 15 | P6: 20x POST ask beruntun user A | 20x200 | total 0.7s, avg 0.03s/ask, tidak ada 500, tidak ada degradasi |
| 16 | GET /api/research/ask | 405 | {detail: "Method Not Allowed"} |

Catatan environment: ILMU :20128 hidup tanpa key -> composer fallback "extractive" (sesuai kontrak: tidak pernah 503). mode="extractive" pada semua ask = diharapkan di environment ini.

## P5 Kepatuhan no-spending (inspeksi read-only kode)

- backend/app/research.py:91-92 — provider LLM hanya ILMU_BASE_URL (default http://localhost:20128/v1) + ILMU_API_KEY env; tidak ada import/URL OpenRouter/OpenAI/Anthropic di research_assistant.py / research.py / pdfstudio.py (grep: 0 temuan).
- Semua response JSON aktual (results file) tidak menyebut API eksternal; mode hanya "extractive".
- Tidak ada request keluar selain ke 127.0.0.1:8210 dan :20128 (script httpx tidak melakukan fetch eksternal).

## Temuan

| ID | Severity | Temuan | Rekomendasi |
|---|---|---|---|
| F4-001 | INFO | Latensi semua ask ~0.03s karena mode extractive (ILMU tanpa key). Latensi mode "ilmu" belum terukur di env ini. | Ukur ulang saat ILMU ber-key aktif. |
| F4-002 | INFO | file .md disimpan sebagai kind="txt" (EXT_TO_KIND map). Kontrak ask menerima kind pdf/txt/docx/pptx — md tetap lolos via kind txt. Bukan bug. | Tidak ada aksi. |
| F4-003 | INFO | cleanup?ttl_hours=0 di-clamp ke 24h (audit T1) — terverifikasi {deleted:0, ttl_hours:24.0}. | Tidak ada aksi. |

Tidak ditemukan temuan dengan severity MEDIUM ke atas. Tidak ada 500 di seluruh 40+ request.

## Bukti

- Script: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/wave5/scripts/api_test_f4.py
- Hasil lengkap JSON (status + body + latensi per case): /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/wave5/scripts/api_test_f4_results.json
- Log eksekusi final: exit_code=0, 16/16 case tereksekusi (lihat stdout di riwayat terminal).
- Backend dijalankan oleh lead; tidak di-restart/diubah. git: tidak ada commit, tidak ada perubahan kode repo (hanya file baru di .lead/wave5/scripts/ dan laporan ini).

Quality Status: PASS
Release Readiness F4 (gerbang keamanan): GO
