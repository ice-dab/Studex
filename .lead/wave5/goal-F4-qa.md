# GOAL F4 QA — E2E AI Research Assistant (verifikasi independen, builder bukan verifier)

Role: test-automation-engineer, Web Studio. Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex. F4 dibangun oleh backend+frontend-engineer; kamu verifier independen.

ENVIRONMENT:
- Backend live: http://127.0.0.1:8210 (uvicorn, lead-owned — JANGAN restart/bunuh).
- Frontend dev live: http://localhost:3112 (sehat; pakai ini). Port 3111 SEDANG KORUP (next dev milik sesi lain, hydration mati) — JANGAN dipakai, JANGAN dibunuh kecuali perlu; bila mau dev server sendiri, pakai port lain (mis. 3113).
- ILMU LLM lokal hidup di :20128 (mode "ilmu" aktif secara default, env RESEARCH_LLM_PROVIDER=auto).
- Commit yang diuji: e238a6b (frontend) + 6b70380e (backend) — catat HEAD aktual saat mulai.

## Skenario wajib (Playwright, pola skrip QA F1: scripts/qa-shots/)

1. Signup QA user baru via API (pola F1) → login UI → halaman /tools/research reachable dari nav authenticated.
2. Guard: /tools/research tanpa token → redirect /login.
3. E2E inti: upload dokumen md BERKONTEKS (mis. topik fotosintesis, ≥3 paragraf berbeda dengan kata kunci unik per paragraf + nomor halaman implisit) → tanya pertanyaan yang jawabannya ada di paragraf tertentu → jawaban panel muncul, badge mode terlihat ("ILMU (internal, free)" atau "extractive mode (no AI)"), minimal 1 sitasi {page, snippet}.
4. Klik sitasi → snippet ter-highlight (mark/expand) terlihat di bawah jawaban. Screenshot bukti desktop 1280 + mobile 390.
5. Grounding spot-check: kata/frasa kunci dari snippet sitasi HARUS ada di file sumber yang diupload (verifikasi via download API atau konten yang kamu tulis sendiri — kamu tahu isinya). Sitasi page harus konsisten dengan struktur dokumen.
6. PDF path: upload PDF multi-halaman (buat via pipeline F1 md->pdf atau fitz) → ask → sitasi page masuk rentang halaman nyata dokumen.
7. Negative: file milik user lain → pesan error jelas (bukan crash); token sampah → 401 → redirect login; upload .exe → ditolak.
8. Extractive fallback: bila memungkinkan tanpa menyentuh server 8210, verifikasi via unit/pytest TestClient (backend tests) bahwa RESEARCH_LLM_PROVIDER=extractive mengembalikan label "extractive mode (no AI)" — jalankan cd backend && .venv/bin/python -m pytest tests/test_wave5_f4.py -q dan laporkan angka pass.
9. Regression ringan: /tools/pdf masih jalan (1 konversi upload→convert), nav authenticated utuh.

## Bukti (.lead/wave5/GOAL-F4-QA-RESULT.md, baris pertama literal RUN_ID=78b1da8f-01bb-4680-8928-00db83ef064a)

- Tabel hasil per skenario (PASS/FAIL + bukti: http code, screenshot path, JSON snippet).
- Screenshot QA di .lead/wave5/shots/f4qa-*.png (desktop + mobile + klik sitasi + error state).
- Output pytest backend test_wave5_f4.py.
- Temuan bug apa pun → daftar + severity.
- Commit skrip QA lokal (NO push) "test(wave5-f4): e2e qa script" — boleh digabung dengan artefak laporan.
