# GOAL: Hero + Illustrative Mockup Animation landing Situdex

Implementasikan animasi hero landing Situdex persis spesifikasi di bawah. Ini perubahan PERILAKU+ANIMASI SAJA — DILARANG mengubah copy, warna, tipografi, layout, markup struktural. Gunakan framer-motion yang sudah terpasang. Hanya properti transform+opacity. Wajib hormati prefers-reduced-motion: langsung state akhir tanpa gerak.

RUN_ID=hero-20261207-owl

## Spesifikasi WAJIB (ikuti persis)

1. Satu timeline orchestrated saat load:
   - 0ms: semua elemen hero hidden
   - 150ms: pill eyebrow
   - 250/400/550ms: headline 3 baris (stagger per baris)
   - 750ms: paragraf
   - 900ms: dua tombol
   - 1050ms: tiga statistik
   - Board kanan: fade + naik + scale 0.98->1, mulai ~100ms setelah teks pertama (~350ms)
   - SETELAH teks selesai (~1300ms) BARU animasi internal board dimulai: heroReady=true via onAnimationComplete pada parent variants + staggerChildren.
2. Headline reveal per BARIS (3 baris persis: "Credibility" / "you can" / "see."):
   - line mask overflow hidden per baris
   - y: 110% -> 0
   - easing cubic-bezier(0.22,1,0.36,1), durasi ~700ms
   - stagger ~150ms
   - elemen block per baris (aman mobile)
   - padding-bottom kecil untuk descender (g, y, p)
3. Progress board "SITUDEX / SEARCH" (mockup kanan):
   a. Titik berjalan antar langkah + garis terisi scaleX 0->1 transform-origin kiri.
   b. Segmented progress ala stories di bawah header board: segmen lewat = penuh, aktif = terisi (berjalan), berikutnya = kosong. Konstanta STEP_DURATION ~3.5s (terpusat).
   c. Interaksi klik segmen lain = langkah itu aktif, progress MULAI DARI AWAL, segmen sebelum penuh, sesudahnya kosong, bulatan pindah dengan spring. Klik segmen sama = restart. Auto-advance ke langkah berikut. Hover/focus pada board = pause; leave/blur = resume.
   d. Board mulai saat in-view (useInView amount 0.5, once) DAN heroReady=true. Scroll keluar viewport = pause; kembali = lanjut.
4. Section "Watch the badges": saat panel rubric muncul, ring skor (strokeDashoffset) + 4 bar signal (scaleX) terisi berurutan stagger ~120ms. Ulang dari nol setiap klik paper lain.
5. A11y + performa:
   - role="progressbar" + aria-valuenow pada elemen progress (atau aria-hidden bila dekoratif murni)
   - tombol langkah keyboard-accessible (button asli, focusable, Enter/Space)
   - CLS = 0: tinggi elemen tetap (board + masker line)
   - TANPA setInterval mentah — pakai Motion animate()/useAnimationFrame/controls atau CSS transform; pause/resume/restart bersih; bersihkan semua timer/subscription saat unmount
   - target 60fps; DILARANG menganimasikan width/height/top/left
   - hanya transform + opacity
6. Konstanta timing terpusat satu tempat (motionConfig object, mis. src/components/landing/motion.ts) — jangan angka timing tersebar.

## Batasan
- Repo: ~/Documents/project_tunedintech.com/Studex-prod, branch production.
- File yang boleh diubah HANYA: src/app/landing/page.tsx, src/components/landing/bits.tsx, file baru src/components/landing/motion.ts (konstanta+varian). LandingHeader.tsx TIDAK disentuh.
- Muat skill web-design-standard dan web-motion-standard (bila ada) sebelum kerja.
- Tanpa dependensi baru. Tanpa push. Tanpa deploy.
- Backup: sebelum edit tiap file, salin ke /tmp/hero-fe.<epoch>.<namafile>.orig (nama unik bertimestamp, JANGAN menulis ke backup milik tugas lain).
- NEXT_DIST_DIR: bila menjalankan next build, wajib NEXT_DIST_DIR=.next-hero agar tidak menabrak .next milik next dev. Jangan lakukan next build untuk .next utama.

## Output (bukti)
1. Diff per file (hero, board, demo section) — tulis ringkas ke ~/qa-workspace/situdex/evidence/hero-20261207/fe-diff.md (path file + ringkasan perubahan + snippet kunci; sertakan baris literal RUN_ID=hero-20261207-owl).
2. Penjelasan singkat timeline + mekanisme heroReady (fe-timeline.md, RUN_ID=hero-20261207-owl).
3. Screenshot mobile 390px + desktop hero (sebelum/sesudah animasi selesai) di folder yang sama.
4. Lighthouse Perf mobile >= 90 — catat skor di fe-lighthouse.md (jalankan terhadap dev server lokal; bila tool Lighthouse tak tersedia di lingkungan, laporkan itu apa adanya + compensating check: no width/height animation, no raw setInterval, transform+opacity only via grep + review).
5. Uji 390px tanpa jank (deskripsikan metode; Puppeteer/playwright bila tersedia, manual screenshot bila tidak).
6. Reduced-motion test: prefers-reduced-motion=reduce — semua elemen tampil state final tanpa gerak (screenshot + catatan).

## Commit
Commit SPESIFIK file hero/board/demo saja (git add path-file saja, BUKAN git add -A). Pesan commit: feat(hero): orchestrated hero + board animation (RUN_ID=hero-20261207-owl). TANPA push.

Deadline: selesai sebelum freeze 09:00 besok (2026-12-08).
