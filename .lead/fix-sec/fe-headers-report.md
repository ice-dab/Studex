RUN_ID=770021fc-df5f-41e1-af43-91660f27f994

# FE fix SA-01 — security headers

File diubah: next.config.mjs (async headers(), source "/:path*"). Tanpa dependensi baru.

Origin backend (grep src/): hanya NEXT_PUBLIC_API_BASE_URL (fallback http://localhost:8000); .env.local = http://127.0.0.1:8210. Tidak ada URL https lain selain tautan doi.org (navigasi, bukan fetch). Fonts via next/font/google (self-hosted saat build).
connect-src: 'self' + origin dari env NEXT_PUBLIC_API_BASE_URL (dinamis) + onrender prod + localhost:8210 + localhost:8000 + 127.0.0.1:8210.

Verifikasi (salinan rsync $TMPDIR/sx2, bukan repo utama):
- tsc --noEmit: exit 0
- next build: exit 0
- next start -p 3119, curl -sI http://localhost:3119/ :
  X-Frame-Options: DENY
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=()
  Content-Security-Policy: default-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'; img-src 'self' data: blob: https:; connect-src 'self' http://127.0.0.1:8210 https://studex-backend-ke9e.onrender.com http://localhost:8210 http://localhost:8000; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com data:
- Playwright (/usr/local/bin/python3) /login dan /: console kosong, 0 CSP violation, 0 pageerror.

Risiko tercatat: script-src 'unsafe-inline' + 'unsafe-eval' (butuh Next 14) melemahkan proteksi XSS. Upgrade: CSP nonce via middleware, buang unsafe-eval di prod.
Catatan: bila prod pakai API origin lain, set NEXT_PUBLIC_API_BASE_URL saat build; CSP ikut otomatis. Tidak diuji: alur login terautentikasi/upload (butuh backend); 
