# GOAL F4 API TEST — uji API AI Research Assistant (gerbang keamanan)

Role: api-tester (Web Studio, gerbang keamanan). Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex. Target: endpoint F4 BARU POST /api/research/ask (backend/app/main.py + backend/app/research_assistant.py). Plus endpoint pendukung: POST /api/files/upload, GET /api/files/download/{id}, POST /api/files/cleanup.

Environment: backend live http://127.0.0.1:8210 (lead-owned, JANGAN restart/bunuh). ILMU LLM :20128 hidup (server jalan tanpa key → mode extractive; itu diharapkan). Signup akun QA sendiri via POST /api/auth/signup. Working tree ada tugas paralel — JANGAN commit/ubah kode; testing black-box saja.

Paket uji (curl/httpx script, simpan script + output sebagai bukti):
1. Kontrak: happy path md upload → ask → 200 {answer, mode, citations[{page, snippet, segment_index}]}; skema valid (field lengkap, tipe benar).
2. Status/error: unauth 401; file_id user lain 404; file_id sampah 404; question kosong/panjang ekstrem (10k chars) — 4xx jelas bukan 500; ekstensi non-pdf/md/txt/docx di-upload ditolak; ask setelah file (simulasi) dihapus.
3. Isolasi: 2 akun, user A ask file B → 404 + tidak ada snippet konten B di response.
4. Perf kasar: ask dokumen 50-halaman/200KB md — responsif (<30s), tidak 500; catat latensi.
5. Kepatuhan no-spending: pantau bahwa response tidak pernah menyebut/memanggil API eksternal berbayar (baca kode provider env juga — read-only).
6. Rate/DoS ringan: 20 ask beruntun (satu user) — tidak ada unbounded memory crash迹象; catat.

Bukti: laporan .lead/wave5/API-TEST-F4.md — baris pertama literal RUN_ID=78b1da8f-01bb-4680-8928-00db83ef064a. Verdict GATE: PASS|FAIL per paket, tabel request/response (http code + JSON), temuan (ID, severity), script path (simpan di .lead/wave5/scripts/ atau cache/scratch profil, catat path absolut). Tidak ada commit, tidak mengubah kode.
