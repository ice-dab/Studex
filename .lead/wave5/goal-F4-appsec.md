# GOAL F4 SECURITY GATE — appsec review AI Research Assistant

Role: appsec-engineer (Web Studio, gerbang keamanan). Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex. Fitur F4 baru yang direview (builder: backend+frontend-engineer, sudah QA 27/27):
- backend/app/research_assistant.py (BARU), endpoint POST /api/research/ask di backend/app/main.py (router include), test backend/tests/test_wave5_f4.py.
- frontend src/app/tools/research/ (page.tsx, helpers.ts, helpers.test.mjs).
- Perubahan: CORS default backend/app/main.py (DEFAULT_CORS), .env.local NEXT_PUBLIC_API_BASE_URL, AppShell nav, i18n, globals.css .field-input.
- Commit: 6b70380e (backend), e238a6b (frontend; sebagian juga masuk commit paralel a22df04), QA 48c327a.

Environment: backend live http://127.0.0.1:8210 (lead-owned, JANGAN restart/bunuh), ILMU :20128. Working tree ada tugas paralel wave6/wave7 — review HANYA file F4 di atas; jangan commit apapun, jangan ubah kode (review-only, bukti via pengujian read-only/black-box curl + baca kode).

Fokus review:
1. AuthZ: file_id milik user lain → 404 (bukan data leak); tidak ada IDOR; token dipecah/validasi benar.
2. Injection: question masuk prompt ILMU (prompt injection lewat dokumen yang diupload — dokumen jahat bisa memerintahkan LLM; catat risiko + mitigasi bila ada), BM25 parser input, JSON sidecar.
3. Path traversal / akses file lintas user di retriever (baca file dari storage_path row).
4. Size/mime: ask pada file ekstensi aneh, file raksasa; rate/DoS kasar (pertanyaan 10MB?).
5. Info leak: error 500 mengekspos path/stack; snippet sitasi tidak bocor lintas user.
6. SSRF via ILMU_BASE_URL? (env-controlled — catat threat, bukan vuln).
7. XSS di frontend: render answer/snippet (dangerouslySetInnerHTML? escaping), sitasi klik.
8. CORS default baru: konsekuensi port 3000/3111 terbuka (dev-only; produksi override env).

Bukti: laporan .lead/wave5/SECURITY-GATE-F4-APPSEC.md — baris pertama literal RUN_ID=78b1da8f-01bb-4680-8928-00db83ef064a. Isi: verdict GATE: PASS|FAIL per area, temuan (ID, severity, exploit/bukti curl, lokasi file:baris), rekomendasi. TIDAK ada commit (gate report ditulis lead ke git). Gunakan akun QA signup sendiri untuk curl test black-box.
