# GOAL F4 AI CODE AUDIT — audit kode buatan AI untuk AI Research Assistant

Role: ai-code-auditor (Web Studio, gerbang keamanan). Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex. Audit kode F4 buatan AI (builder: backend+frontend-engineer):
- backend/app/research_assistant.py (BARU) + router POST /api/research/ask di main.py; test backend/tests/test_wave5_f4.py.
- frontend src/app/tools/research/ (page.tsx, helpers.ts).
- docs/LLM-OPTIONS-F4.md.
- Commit: 6b70380e, e238a6b (sebagian terbawa a22df04), QA 48c327a.

Environment: backend live http://127.0.0.1:8210 (lead-owned, JANGAN restart). Working tree ada tugas paralel wave6/wave7 — audit HANYA file F4 di atas. Review-only: jangan commit, jangan ubah kode.

Fokus audit (kode buatan AI):
1. Halusinasi grounding: apakah jawaban/sitasi benar-benar divalidasi terhadap teks dokumen (post-validation) — atau ada jalur di mana answer/snippet bisa dikarang? Uji baca kode + (bila perlu) TestClient black-box.
2. Logika BM25/chunking: bug off-by-one page/segment, div-by-zero dokumen kosong, regex catastrophic backtracking pada dokumen jahat.
3. Fallback extractive: label jujur "extractive mode (no AI)" selalu muncul saat mode extractive; tidak ada fake-AI.
4. Provider env: RESEARCH_LLM_PROVIDER parsing (nilai aneh → apa yang terjadi), tidak ada jalur ke API berbayar.
5. Kredensial: tidak ada key/token hardcoded atau tercommit (cek git show 6b70380e e238a6b; grep ILMU_API_KEY dsb).
6. Quality AI-code: dead code, asumsi salah format, error handling menyembunyikan kegagalan penting.
7. Frontend: state race (ask ganda, upload saat ask), escaping, aria.

Bukti: laporan .lead/wave5/AI-AUDIT-F4.md — baris pertama literal RUN_ID=78b1da8f-01bb-4680-8928-00db83ef064a. Verdict: GATE: PASS|FAIL, temuan (ID, severity, lokasi file:baris, bukti), rekomendasi. Tidak ada commit.
