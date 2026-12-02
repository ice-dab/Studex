# CONTEXT: Wave 7 penutup — verifikasi ulang UI /workspace pasca fix F-1

REPO: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex. Branch main, banyak file uncommitted — JANGAN commit/stash.
Frontend: Next.js src/, i18n di src/i18n/index.tsx (key wave7 sudah ada: nav.workspace dsb), halaman wave7 di src/app/workspace/, komponen AskPanel.tsx, klien API src/lib/workspace.ts.
Backend fix F-1 baru ditambah: nama whitespace-only kini 422 — form UI create/rename project/workspace harus menangani error 422 dengan pesan rapi (perilaku error sudah diuji QA sebelumnya untuk nama kosong; pastikan tidak ada crash).
QA sebelumnya: .lead/wave7/QA-REPORT.md (33/33 + 16/16), skrip scripts/qa-shots/wave7-e2e.py. Ikuti pola run QA wave itu (port frontend 3111, NEXT_DIST_DIR terpisah — jangan tabrak `.next` dev).
Run ID tugas ini: 2ae3ce5b-f0d2-4c8a-9db5-987e78856cd0 — tulis literal RUN_ID=2ae3ce5b-f0d2-4c8a-9db5-987e78856cd0 ke laporan.
Server lead jalan port 8210. Dev server user mungkin jalan — JANGAN di-restart. Screenshot simpan ke .lead/wave7/shots/.
