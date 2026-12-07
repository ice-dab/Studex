# GOAL ROUND-2: Selesaikan hero animation (pekerjaan round-1 sudah 90% ada di tree)

RUN_ID=hero-20261207-owl

Pekerjaan round-1 SUDAH ADA di working tree (jangan ulang dari nol, jangan revert): src/components/landing/motion.ts (konstanta terpusat), Hero.tsx (timeline + heroReady), bits.tsx, DemoSection.tsx, package.json + package-lock (framer-motion ^12.43.0 — dependensi ini DISETUJUI lead, pertahankan). Screenshot tersimpan di ~/qa-workspace/situdex/evidence/hero-20261207/ (mobile-390-mid/final.png @756px, desktop-1440-*.png, desktop-1280-*, reduced-motion-final.png).

Sisa pekerjaan (dari catatan round-1 sendiri):
1. FIX BUG: Bar di DemoSection tidak mengisi (scaleX stuck 0 meski in viewport). Kandidat akar: parent Reveal (opacity-0 awal) menelan IntersectionObserver child useInView — opsi: turunkan state inView dari Reveal ke Bar, atau naikkan useInView ke level section, atau amount/margin disesuaikan. Cek juga apakah Bar di RubricSection terkena akar sama (periksa kelas bug, bukan satu site saja). Verifikasi donut (strokeDashoffset) terisi + reset saat ganti paper.
2. Tulis 3 evidence file ke ~/qa-workspace/situdex/evidence/hero-20261207/ (masing-masing SERTAKAN baris literal RUN_ID=hero-20261207-owl):
   - fe-diff.md: diff per file (Hero, bits, DemoSection, motion.ts, package.json) + penjelasan singkat
   - fe-timeline.md: penjelasan timeline orchestrated + mekanisme heroReady (onAnimationComplete parent variants + staggerChildren)
   - fe-lighthouse.md: skor Lighthouse Perf mobile (dev server localhost:3300 atau port lain); bila Lighthouse CLI tak tersedia, jalankan alternatif (npm exec lighthouse bila bisa di-install tanpa ubah package.json, atau laporkan compensating checks: grep no setInterval, no animasi width/height/top/left, hanya transform+opacity) — laporkan metode apa adanya, JANGAN mengarang skor.
3. Screenshot 390px SEJATI via headless (Playwright/Puppeteer bila tersedia di lingkungan atau npx tanpa menyentuh package.json; bila tidak, dokumentasikan kendala + fallback). Reduced-motion test ulang bila perlu setelah fix Bar.
4. Verifikasi CLS=0 (fixed height board + masker line) dan keyboard access tombol langkah.
5. COMMIT SPESIFIK hanya file ini: src/components/landing/motion.ts, src/components/landing/Hero.tsx, src/components/landing/bits.tsx, src/components/landing/DemoSection.tsx, package.json, package-lock.json. Pesan: feat(hero): orchestrated hero + board animation (RUN_ID=hero-20261207-owl). TANPA push, TANPA git add -A.
6. npm run lint + typecheck untuk file yang diubah.

Batasan round-2:
- TIDAK mengubah copy/warna/tipografi/layout. Hanya perilaku+animasi.
- Backup: /tmp/hero-fe2.<epoch>.<namafile>.orig — nama unik, jangan sentuh backup lain.
- next build (bila perlu): NEXT_DIST_DIR=.next-hero.
- Working tree punya file modified lain (bukan milikmu) — hanya add file milikmu.
- Deadline: freeze 09:00 besok.
