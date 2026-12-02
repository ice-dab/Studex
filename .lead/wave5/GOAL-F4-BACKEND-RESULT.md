RUN_ID=78b1da8f-01bb-4680-8928-00db83ef064a

# GOAL F4 BACKEND — AI Research Assistant (grounded ask over docs) — HASIL

Tanggal: 2026-12-02. Repo: Studex, branch main. Commit LOKAL: `6b70380e2a81b18b4c781ea8b97052a227aabba8` (tidak di-push). Pesan: `feat(wave5-f4): AI research assistant — POST /api/research/ask ...`.

## File yang diubah/dibuat

- BARU `backend/app/research_assistant.py` — retriever BM25 (pure stdlib math/collections) + composer extractive/ilmu + endpoint.
- BARU `backend/tests/test_wave5_f4.py` — 16 test (TDD: ditulis duluan, RED via ModuleNotFoundError, lalu GREEN).
- `backend/app/models.py` — tambah `AskRequest`, `AskResultCitation`, `AskResponse`.
- `backend/app/main.py` — include router research_assistant + `DEFAULT_CORS` kini `http://localhost:3000,http://127.0.0.1:3000,http://localhost:3111,http://127.0.0.1:3111` (env `CORS_ORIGINS` tetap override).
- BARU `docs/LLM-OPTIONS-F4.md` — dokumen keputusan opsi LLM + estimasi biaya per 1.000 pertanyaan. TIDAK ADA provider berbayar yang diaktifkan.
- `chatpdf.py` TIDAK diubah (regression test khusus: `test_chatpdf_route_still_pdf_only_400`).

## 1. Output pytest

```
$ cd backend && .venv/bin/python -m pytest tests/test_wave5_f4.py -q
16 passed, 63 warnings in 3.04s
```

Cakupan minimal yang diminta, semua hijau:
- ask md → answer mengandung quote sumber ("thylakoid membrane") + ≥1 sitasi valid → `test_ask_md_extractive_quote_and_citation`
- ask PDF → sitasi page benar (rubisco di page 2) → `test_ask_pdf_page_citation`
- provider env "extractive" → mode=extractive + label "extractive mode (no AI)" → `test_provider_extractive_label_present`
- file user lain → 404 → `test_ask_other_users_file_404` (plus `test_ask_missing_file_404`)
- unauth → 401 → `test_ask_unauth_401`
- ILMU mati (ILMU_BASE_URL salah → port 1) → fallback extractive 200, BUKAN 503 → `test_auto_fallback_extractive_when_ilmu_down` dan `test_provider_ilmu_direct_never_503`

Regression seluruh suite:

```
$ cd backend && .venv/bin/python -m pytest tests -q
93 passed, 1 skipped, 331 warnings in 15.92s
```

Semua hijau. Uvicorn 8210 TIDAK direstart (dibiarkan hidup, kode lama di memorinya); uvicorn 8000 tidak disentuh.

## 2. Contoh request/response API (server lokal)

Server 8210 masih memuat kode lama (route `/api/research/ask` → 404 di sana karena server tidak direstart sesuai batasan). Bukti nyata request/response di bawah diambil via TestClient instance baru (proses terpisah, kode baru, ILMU live `il/ilmu-glm-5.3`):

```
LIVE 8210 /api/research/ask -> 404  (server lama di memori; tidak direstart)
```

POST /api/research/ask — file .md (ILMU live, provider auto):

```json
Request:  {"file_id": "<md file_id>", "question": "Where do the light reactions happen?"}
Response: 200
{
  "answer": "Thylakoid membrane.",
  "mode": "ilmu",
  "citations": [
    {"page": 1, "snippet": "The light reactions happen in the thylakoid membrane and produce ATP and NADPH.", "segment_index": 1}
  ]
}
```

POST /api/research/ask — file .pdf 3 halaman (ILMU live):

```json
Request:  {"file_id": "<pdf file_id>", "question": "Which enzyme fixes carbon?"}
Response: 200
{
  "answer": "Rubisco — fixes carbon in Calvin cycle, stroma.",
  "mode": "ilmu",
  "citations": [
    {"page": 2, "snippet": "The stroma hosts the Calvin cycle with rubisco enzyme fixing carbon.", "segment_index": 1}
  ]
}
```

(sitasi page=2 benar — kalimat rubisco memang di halaman 2; halaman 1 dan 3 tidak relevan.)

Tanpa Authorization header → 401.

Mode extractive (provider env / ILMU mati): answer selalu berprefiks `extractive mode (no AI) — top matching segments from the document:` diikuti quote segmen teratas BM25 dengan penanda `(page N, segment M)`.

## 3. Dokumen keputusan

Path: `docs/LLM-OPTIONS-F4.md` (opsi: ILMU gratis internal; OpenRouter free-tier; gpt-4o-mini ~$1.50 ≈ Rp 24rb per 1.000 tanya @8k in/500 out; glm-4-flash ~Rp 18-20rb atau tier gratis bila masih berlaku; rekomendasi TANPA mengaktifkan apa pun — jalur berbayar menunggu "lanjut" dari sir).

## Catatan teknis singkat

- Retriever: chunking paragraf (heading md digabung ke paragraf berikutnya agar heading tidak mengalahkan isinya di BM25), fallback blok ≤1200 char, PDF per-page via fitz, md/txt/docx page=1, tiap chunk bawa `page` (1-based) + `segment_index` global.
- BM25: stdlib saja (`math`, `collections.Counter`), k1=1.5, b=0.75, tanpa dependency baru — `requirements.txt` tidak berubah.
- Composer: interface `compose(question, chunks) -> {answer, citations}`; provider via `RESEARCH_LLM_PROVIDER` = `ilmu|extractive|auto` (default auto: ILMU timeout 60s via httpx/ilmu_chat, gagal/timeout apa pun → extractive tanpa 503).
- Post-validasi sitasi ILMU (pola chatpdf.py): buang sitasi yang segment/pagenya tidak ada di daftar chunk atau snippet tidak cocok teks asli.
- ILMU lokal butuh `ILMU_API_KEY`; key tersimpan di `~/.hermes/profiles/backend-engineer/.env` (var `CUSTOM_PROVIDER_LOCALHOST_20128_KEY`) — TIDAK dicetak/di-commit.
- Isolasi user via `ws.owned_file` (404 untuk file milik orang lain), auth bearer wajib.
- Cleanup TTL F1 reuse tanpa kerja tambahan (file workspace sudah kena cleanup job).
- LANDING PAGE tidak disentuh.
