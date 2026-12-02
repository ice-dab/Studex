# GOAL F4 FRONTEND — putaran 2: fix kontras input, bukti akhir, commit

Role: frontend-engineer, Web Studio. Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex (branch main). Putaran 1 kamu sudah menyelesaikan halaman /tools/research (src/app/tools/research/), nav link, .env.local, unit test, typecheck, build, screenshot. Log putaran 1: ~/workspace/deleg-logs/20261202-092331-engineering-lead-frontend-engineer-9fc31601.log.

PERHATIAN working tree: ada modifikasi PARALEL dari tugas auth-rev2 lain di src/app/globals.css (blok .ax-shell, BAGIAN AKHIR file), src/components/auth/AuthShell.tsx, dan src/i18n/index.tsx. JANGAN commit/hapus/timpa file atau hunk itu — commit HANYA file milikmu (src/app/tools/research/, src/components/AppShell.tsx, src/i18n/index.tsx hunk nav.research — bila i18n tercampur, gunakan `git add -p` dan pilih hanya hunk nav.research; hunk auth-rev2 dibiarkan unstaged).

## Tugas putaran 2

1. Fix aksesibilitas yang kamu temukan: .field-input di src/app/globals.css:58 — `text-base` menabrak token warna `base` (#FAFAF8) → teks input putih di atas putih. Ganti `@apply ... text-base ...` menjadi eksplisit: `text-[1rem] text-ink` (font-size 1rem + warna ink). Satu baris, di dalam rule yang sudah ada (jangan sentuh blok .ax-shell milik tugas paralel).
2. Verifikasi: dev server port 3111 bila kosong (lsof dulu; kalau dipakai proses lain JANGAN bunuh), buka /tools/research, login, cek computed color input ≈ warna ink (bukan rgb(250,250,248)). Screenshot 1 bukti: .lead/wave5/shots/f4-input-contrast-fixed.png (desktop, field terlihat terisi teks gelap).
3. Tulis laporan .lead/wave5/GOAL-F4-FRONTEND-RESULT.md — baris pertama literal: RUN_ID=78b1da8f-01bb-4680-8928-00db83ef064a. Isi: ringkasan putaran 1 (yang sudah diverifikasi) + hasil putaran 2 + catatan lint N/A (eslint tidak ter-install di repo, pre-existing — dicatat, bukan kegagalanmu).
4. Commit lokal (NO push): hanya file milikmu + fix globals.css BARIS .field-input saja. Bila `git add -p` globals.css terlalu berisiko karena hunk paralel: buat fix sebagai edit baris tunggal, lalu `git add src/app/globals.css src/components/AppShell.tsx src/app/tools/research` + `git add -p src/i18n/index.tsx` (pilih hunk nav.research saja). Pesan: "feat(wave5-f4): research assistant page /tools/research + input contrast fix".
5. npm run typecheck lulus ulang setelah fix (build tidak perlu diulang penuh bila tak ada perubahan struktur).

## Batasan
- Backend 8210 hidup (dijaga lead) — jangan restart.
- Tidak menambah dependency. LANDING tidak disentuh.
- Backup /tmp: nama unik bertimestamp, jangan timpa milik tugas lain.
