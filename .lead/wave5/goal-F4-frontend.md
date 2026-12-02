# GOAL F4 FRONTEND — Halaman /tools/research + fix env integrasi

Role: frontend-engineer, Web Studio. Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex (branch main, commit LOKAL, NO push). Next.js app router: src/app. Pola wajib ditiru: src/app/tools/pdf/page.tsx + helpers.ts (auth guard, upload, bearer blob download, pesan error, styling konsisten).

WAJIB load skill UI dulu: skill_view(name="web-design-standard") dan skill_view(name="web-ui-standard").

## Hasil yang diinginkan

1. Halaman src/app/tools/research:
   - Auth guard (redirect /login bila tanpa token — pola tools/pdf).
   - Upload dokumen (pdf/md/txt/docx) → POST /api/files/upload (sudah ada).
   - Input pertanyaan → POST /api/research/ask {file_id, question}.
   - Panel jawaban: render answer + badge mode ("ILMU (internal, free)" bila mode=ilmu; "extractive mode (no AI)" bila mode=extractive — label WAJIB jujur, bukan fake AI).
   - Daftar sitasi: tiap sitasi (page, snippet) bisa DIKLIK → snippet di-highlight (mis. panel expand + mark kuning / scroll+focus). Minimal: klik → snippet tampil penuh ter-highlight di bawah jawaban.
   - Error state jelas (401 → login; file bukan milik → pesan).
   - Mobile + desktop rapi (pola styling tools/pdf, tailwind yang sudah ada; TANPA library baru).
2. Fix integrasi env: .env.local baris NEXT_PUBLIC_API_BASE_URL → http://127.0.0.1:8210 (backend QA/lead live di 8210). Jangan ubah variabel lain.
3. Link/nav ke /tools/research HANYA dari dalam area authenticated app (mis. halaman tools lain / dashboard) — LANDING PAGE TIDAK DISENTUH (jangan tambah link di src/app/landing atau page.tsx publik).

## Kontrak API terkunci (backend sedang dibangun paralel — jangan nebak di luar ini)

POST {BASE}/api/research/ask  Authorization: Bearer <token>
body: {"file_id": "<uuid>", "question": "<teks>"}
200: {"answer": "str", "mode": "ilmu"|"extractive", "citations": [{"page": int, "snippet": "str", "segment_index": int}]}
Upload/download/file list: endpoint F1 yang dipakai tools/pdf (sama).

## Batasan

- Tanpa dependency npm baru.
- Dev server: jangan bunuh port selain yang kamu start sendiri. Kalau perlu dev server, pakai port 3111 hanya bila kosong; cek dulu (lsof -i :3111).
- Backup file /tmp: nama unik bertimestamp, jangan timpa milik tugas lain.

## Bukti (tulis .lead/wave5/GOAL-F4-FRONTEND-RESULT.md, baris pertama RUN_ID=78b1da8f-01bb-4680-8928-00db83ef064a)

1. Screenshot desktop (>=1200px) + mobile (390px) /tools/research: upload → tanya → jawaban + sitasi terlihat + klik sitasi ter-highlight. Simpan di .lead/wave5/shots/f4-*.png. Backend live di 127.0.0.1:8210 (dijalankan lead; bila mati, catat dan pakai screenshot dari TestClient-equivalent mock TIDAK diperbolehkan — minta lead hidupkan dulu).
2. npm run lint && npm run typecheck && npm run build output (semua lulus).
3. Diff .env.local (1 baris).
4. Commit lokal (hash) "feat(wave5-f4): ...".
