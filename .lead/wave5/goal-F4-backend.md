# GOAL F4 BACKEND — AI Research Assistant (grounded ask over docs), no paid API

Role: backend-engineer, Web Studio. Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex (branch main, commit LOKAL saja, NO push/deploy). Backend FastAPI: backend/app, venv backend/.venv. TDD wajib: test gagal dulu (file baru backend/tests/test_wave5_f4.py).

## Hasil yang diinginkan

Endpoint BARU (chatpdf.py wave-4 PDF-only tidak diubah, jangan regresi):
- POST /api/research/ask  body {file_id: str, question: str} → 200 {answer: str, mode: "ilmu"|"extractive", citations: [{page: int, snippet: str, segment_index: int}]}
- Endpoint menerima SEMUA format F1 (pdf/md/txt/docx) — file upload via /api/files/upload yang sudah ada, per-user isolation via ws.owned_file (pola pdfstudio.py).
- Auth bearer wajib (current_user), file milik user lain → 404.

## Arsitektur WAJIB (no spending)

1. Retriever: chunking paragraf (fallback blok ~1200 char) + BM25 pure-python (tanpa lib eksternal baru; boleh stdlib math/collections; jangan tambah dependency ke requirements.txt). Simpan nomor halaman (PDF: per-page text via fitz seperti chatpdf.page_texts; md/txt/docx: page=1 atau page yang ter-convert) + segment_index.
2. Composer interface: `compose(question, chunks) -> {answer, mode}` dengan 2 provider:
   - "extractive" (deterministik): quote paragraf/segmen teratas BM25 + sitasi; label jelas di answer: prefix baris "extractive mode (no AI)".
   - "ilmu": reuse app/research.py ilmu_chat (gratis, internal, http://localhost:20128/v1, model il/ilmu-glm-5.3) — prompt menyertakan chunks + nomor halaman, wajib sitasi; post-validasi sitasi (pola chatpdf.py: buang sitasi yang pagenya tidak ada / snippet tidak ada di teks asli).
   - Pemilihan via env RESEARCH_LLM_PROVIDER, nilai: "ilmu" | "extractive" | "auto". DEFAULT "auto": coba ILMU (timeout 60s via httpx/ilmu_chat), gagal/timeout → fallback extractive tanpa error 503. Tidak pernah memanggil API berbayar.
3. CORS: ubah DEFAULT_CORS di backend/app/main.py supaya default mencakup http://localhost:3000, http://127.0.0.1:3000, http://localhost:3111, http://127.0.0.1:3111 (CORS_ORIGINS env tetap bisa override).

## Dokumen keputusan sir (artefak wajib)

Tulis docs/LLM-OPTIONS-F4.md: opsi LLM (ILMU gratis internal; OpenRouter free-tier; gpt-4o-mini; glm-4-flash) + estimasi biaya per 1000 pertanyaan (asumsi ~8k token input, ~500 token output per tanya) + rekomendasi TANPA mengaktifkan apa pun.

## Batasan

- LANDING PAGE tidak disentuh. Tidak menambah dependency berbayar; deps baru gratis pun hindari (BM25 pure-python).
- Jangan restart uvicorn 8210 bila hidup; jangan matikan uvicorn 8000 (sesi lain).
- Reuse cleanup TTL F1 (file workspace sudah kena cleanup job — tidak perlu kerja tambahan).
- Backup: bila perlu backup file di /tmp, pakai nama unik bertimestamp (mis. /tmp/f4bck.<epoch>.orig), JANGAN menimpa file /tmp milik tugas lain.

## Bukti yang dikembalikan (tulis ke .lead/wave5/GOAL-F4-BACKEND-RESULT.md, sertakan baris literal RUN_ID=78b1da8f-01bb-4680-8928-00db83ef064a di baris pertama)

1. Output pytest: cd backend && .venv/bin/python -m pytest tests/test_wave5_f4.py -q (minimal: ask md → answer mengandung quote sumber + ≥1 sitasi valid; ask PDF → sitasi page benar; provider env "extractive" → mode=extractive + label; file user lain → 404; unauth → 401; ILMU mati (simulasi base URL salah) → fallback extractive bukan 503). Regression: pytest tests -q semua hijau.
2. curl contoh nyata (request+response JSON) ke server lokal yang lead jalankan di 8210 — bila 8210 mati, tulis hasil via TestClient saja dan catat itu.
3. Path docs/LLM-OPTIONS-F4.md.
4. Commit lokal (hash) — pesan commit "feat(wave5-f4): ...".
