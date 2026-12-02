# LLM Options — F4 AI Research Assistant (Studex)

Status: **dokumen keputusan — TIDAK ADA yang diaktifkan.** Semua opsi berbayar di bawah hanya estimasi; tidak ada key baru, tidak ada subscribe, tidak ada perubahan provider production. Implementasi saat ini: ILMU internal (gratis) + fallback extractive deterministik.

## Asumsi volume (untuk estimasi biaya)

- 1 pertanyaan ≈ **8.000 token input** (chunks BM25 + prompt) + **500 token output**
- Per 1.000 pertanyaan ≈ **8M token input + 0,5M token output**

## Opsi

| # | Opsi | Biaya per 1.000 pertanyaan | Catatan |
|---|------|---------------------------|---------|
| 1 | **ILMU internal** (`http://localhost:20128/v1`, model `il/ilmu-glm-5.3`) | **Rp 0** (infra internal, sudah berjalan) | Sudah terpasang di `app/research.py` (`ilmu_chat`). Timeout 60s. Keterbatasan: hanya reachable dari jaringan lokal Mac — server Render production TIDAK bisa memanggil localhost ini. Cocok untuk dev/staging, bukan production multi-user. |
| 2 | **OpenRouter free-tier** (mis. `meta-llama/llama-3.1-8b-instruct:free`, `qwen/qwen-2.5-7b-instruct:free`) | **Rp 0** nominal, tapi: rate limit ketat (~20 req/menit, model bisa hilang kapan saja), kualitas grounding & sitasi rendah pada model 7-8B, latency tidak menentu | Butuh OPENROUTER_API_KEY baru (gratis dibuat) + perubahan `ilmu_chat` → provider param. Risiko: 429 di beban nyata → fallback extractive terus-menerus, UX "AI" hilang. |
| 3 | **gpt-4o-mini** (OpenAI) | ~8M input × $0.15/M + 0.5M output × $0.60/M = **$1.20 + $0.30 = ~$1.50 / 1.000 tanya (~Rp 24rb)** | Kualitas sitasi & instruksi-following terbaik di kelas harga ini. Butuh OPENAI_API_KEY + billing aktif = **spending baru → butuh approval sir**. |
| 4 | **glm-4-flash** (Zhipu) | Harga promo pernah Rp 0 / sangat murah; harga reguler ~¥0.001/1k token → ~**¥8-9 / 1.000 tanya (~Rp 18-20rb)**; bila masih di tier gratis → Rp 0 | Endpoint berbeda dari ILMU internal (api.zhipuai / open.bigmodel.cn), butuh key + verifikasi harga terkini sebelum dipakai. Risiko geopolitical/regional akses. |

## Rekomendasi (tanpa mengaktifkan apa pun)

1. **Sekarang (sudah terimplementasi, Rp 0):** provider `auto` = ILMU internal → fallback extractive. ILMU dipakai di dev/lokal; extractive menjamin endpoint tidak pernah 503 dan jawaban selalu grounded.
2. **Saat naik ke production Render (butuh keputusan sir):** ILMU localhost tidak reachable dari Render. Dua jalur realistis:
   - a) Ekspos ILMU internal via tunnel/endpoint privat milik kita (biaya hosting tunnel ~Rp 0–100rb/bln, bukan per-token), atau
   - b) Aktifkan gpt-4o-mini (~Rp 24rb per 1.000 pertanyaan — tripwire budget: set alert di $5/bln).
3. **OpenRouter free-tier** hanya layak untuk uji coba kualitas, bukan production (rate limit).
4. **glm-4-flash** menarik bila tier gratis masih berlaku — verifikasi harga dulu, jangan asumsi.

Semua jalur berbayar = menunggu "lanjut" dari sir. Tidak ada yang diaktifkan oleh dokumen ini.
