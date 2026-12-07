# QA-006 — Migrasi CSP bertahap (report-only → enforce)

RUN_ID=34f672ef-04a4-4920-81e9-1e160d5d5ef2

Temuan auditor: `script-src 'self' 'unsafe-inline' 'unsafe-eval'`
(next.config.mjs) melemahkan proteksi XSS. Target akhir: nonce-based CSP
tanpa `unsafe-inline`/`unsafe-eval` di production.

## Kenapa inline/eval dipakai saat ini

1. **`unsafe-inline` (script-src)** — Next.js 14 App Router men-inject
   `<script>` inline bootstrap: flight/RSC payload, `__NEXT_DATA__`
   (pages router), hydration data. Tanpa nonce, semua ini diblokir CSP.
   Inline `<style>` Tailwind/Next juga butuh `unsafe-inline` di style-src
   (style-src TIDAK diubah tahap ini; risiko XSS via CSS jauh lebih kecil).
2. **`unsafe-eval` (script-src)** — dev: React Refresh + Next dev overlay.
   Prod: beberapa dep lama (belum diinventaris) — justru itu alasan
   report-only dulu: kumpulkan data pelanggaran nyata sebelum enforce.
3. Tidak ada styled-jsx custom di kode app yang kita temukan (App Router,
   styling via globals.css/Tailwind).

## Fase 1 (SEKARANG — aman, tanpa risiko break)

- `src/middleware.ts` men-set **`Content-Security-Policy-Report-Only`**
  (prod saja) berisi policy target: `script-src 'self' 'nonce-...' 'strict-dynamic'`
  + `report-uri /api/csp-report`.
- Nonce masih placeholder statis (`dev-nonce-placeholder`) — fase 1 hanya
  MENGUKUR, tidak memblokir apa pun. Header CSP lama (next.config.mjs)
  tetap aktif; keduanya bisa berdampingan (report-only tidak dieksekusi
  sebagai pemblokir).
- `Reporting-Endpoints` diarahkan ke `/api/csp-report` (endpoint FE).
- Browser yang mendukung mengirim laporan pelanggaran policy BARU ke
  endpoint tersebut; konsol DevTools menampilkan violation.

## Fase 2 (ENFORCE — gerbang, jangan asal lepas)

Checklist semua harus hijau sebelum mengubah header:

1. Deploy fase 1 ke prod, jalankan smoke Playwright di 15 rute protected
   (login test account) — pastikan `/api/csp-report` menerima laporan
   (`report-uri` 200, body JSON `csp-report` terisi).
2. Sprint observasi (min 1 minggu): hitung `blocked-uri` unik. Semua
   `blocked-uri` harus di-audit: inline script Next (harus dapat nonce
   per-request via middleware asli) vs script pihak ketiga.
3. Implement nonce per-request: `crypto.randomUUID()` di middleware,
   header `Content-Security-Policy` (bukan Report-Only), hapus
   `script-src` dari `next.config.mjs` (CSP lama dinonaktifkan dengan
   menghapus entri CSP-nya; sisakan HSTS/XFO dll).
4. `unsafe-eval`: hapus di prod setelah laporan dev-overlay nol.
   (Dev memakai NODE_ENV guard, sudah oke.)
5. Rerun smoke: nol CSP violation di console + tidak ada halaman
   yang break (semua rute 200, hydration selesai, tanpa error console).

## ROLLBACK

Fase 1: hapus header report-only di middleware — tidak ada efek
runtime. Fase 2: restore `script-src` lama di next.config.mjs
(satu baris).
