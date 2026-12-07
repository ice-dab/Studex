# CONTEXT: Hero animation Situdex

- Repo: ~/Documents/project_tunedintech.com/Studex-prod, branch production (worktree terisolasi; commit lokal OK, TANPA push).
- Baru saja commit e831036 (chore: pemisahan rebrand logo in-flight) — tree landing sekarang BERSIH untuk 3 file target. Jangan revert e831036.
- Stack: Next.js (App Router) + TypeScript + Tailwind. framer-motion SUDAH terpasang — cek package.json versi; gunakan API yang tersedia di versi itu (motion, useInView, useMotionValue, animate, useAnimationFrame, useReducedMotion).
- Style ivory #F8F7F2 / ink #1A1A18 / hijau #0A6847 — JANGAN ubah warna/tipografi/layout/copy. Hanya perilaku+animasi.
- File landing: src/app/landing/page.tsx, src/components/landing/bits.tsx, src/components/LandingHeader.tsx (header TIDAK disentuh).
- Skill WAJIB dimuat: web-design-standard, web-motion-standard (bila nama persisnya beda, cari di daftar skill: web-*, motion*).
- AGENTS.md repo: versi Next.js ini punya breaking changes — baca node_modules/next/dist/docs/ jika ragu API.
- Working tree punya file modified lain (bukan milikmu) — jangan git add -A, hanya add file yang kamu ubah.
- Evidence dir: ~/qa-workspace/situdex/evidence/hero-20261207/ (buat bila belum ada).
- Akun QA prod: qa_s1b@example.test / QaS1b!20261207 (untuk login bila perlu; landing bisa tanpa login). JANGAN print token apapun.
- Delegator timeout ~3000s: kerjakan efisien, kode dulu, verifikasi lalu.
