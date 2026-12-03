# Deploy-prep lokal (Langkah 6): STATUS PARSIAL, DIBLOKIR DISK PENUH

## File dibuat/diubah
- backend/Dockerfile (python:3.12-slim, user uid 10001, uvicorn :8000)
- Dockerfile (node:22-alpine 3 stage, ARG NEXT_PUBLIC_API_BASE_URL, standalone, :3000, user node)
- docker-compose.yml (backend, frontend, caddy; frontend bind 127.0.0.1:3100 via FRONTEND_BIND, hapus di EC2; caddy 80/443)
- Caddyfile ({$SITE_DOMAIN}; /api/* -> backend:8000, sisanya frontend:3000)
- .env.example (diperluas; hanya var yang dibaca kode; UPSTASH_* lama dihapus karena tidak dibaca kode backend/src, hanya ada di .env.local)
- .dockerignore, backend/.dockerignore
- next.config.mjs: tambah output:"standalone"; HAPUS origin https://studex-backend-ke9e.onrender.com dari CSP connect-src (diganti origin dari NEXT_PUBLIC_API_BASE_URL). localhost:8210/8000 & 127.0.0.1:8210 dibiarkan.
- CORS backend: grep onrender/vercel di backend/app = kosong; default hanya localhost; dari env CORS_ORIGINS. Tidak ada perubahan. vercel.json tidak disentuh.
- Tidak disentuh: autopilot_*, tests/test_w19*, backend/app/projects.py (diubah agen lain).

## Bukti
- Docker 27.3.1 aarch64.
- `docker buildx build --platform linux/arm64 --load backend` -> OK, 2m03s, image studex-backend:local 523MB (docker images). Warning useradd uid>SYS_UID_MAX: tidak berbahaya.
- Frontend build: npm ci OK (54.8s), lalu daemon Docker crash ("EOF") saat COPY node_modules. Docker tidak mau hidup lagi.
- Penyebab terdeteksi: disk host penuh. `df`: /System/Volumes/Data 100%, free 453Mi; ~/Library/Containers/com.docker.docker = 27G. `open -a Docker` + tunggu 2 menit: daemon tidak kembali.
- Saya TIDAK menghapus image/volume/data milik sir untuk bebaskan ruang (destruktif, di luar scope).

## Belum diuji
- Build frontend (standalone output belum terbukti jalan; `next build` dengan output standalone belum dijalankan)
- docker compose config, stack up, /api/health 200, frontend 3100 200, Caddy proxy /api/ (curl)
- caddy validate; Caddy TLS publik; Neon; AWS/EC2 t4g nyata; ukuran image frontend; compose down + hapus volume (tidak ada stack jalan, tidak ada volume dibuat)
- Catatan: endpoint health = /api/health (bukan /health). Backend sqlite perlu DATABASE_URL=sqlite:////data/studex.db di .env.

## Langkah lanjut (butuh sir)
1. Bebaskan >=15GB disk (mis. `docker system prune`/image lama: camofox 2.5GB, anythingllm 3.4GB, dll; keputusan sir).
2. Restart Docker Desktop, lalu saya jalankan sisa uji.

RUN_ID=69593cbe-b408-4012-88b1-3decfdd26c73
