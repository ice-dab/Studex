# Runbook: migrasi DB + cutover (JANGAN jalankan tanpa OK eksplisit sir)

Semua dari EC2 via SSM (`aws ssm start-session --target <instance-id> --region ap-southeast-2`). PG client 18.7 sudah terpasang.
Secret: `NEON_SRC_URL` (Singapore) dan `NEON_DST_URL` (Sydney) hanya lewat env; jangan dicetak.

## D. Migrasi DB
1. Siapkan secret: sir isi `~/studex-secrets/backend.env` (DATABASE_URL=Sydney, OLD_DATABASE_URL=Singapore), lalu `INSTANCE_ID=<id> deploy/push-secrets.sh`.
2. Di EC2 (root): `set -a; . /etc/studex/backend.env; set +a; export NEON_SRC_URL=$OLD_DATABASE_URL NEON_DST_URL=$DATABASE_URL`
3. DRY_RUN: `DRY_RUN=1 PATH=/usr/lib/postgresql/18/bin:$PATH /opt/studex/deploy/neon-migrate.sh`
4. Bekukan tulis (stop Render/Vercel write atau jendela sepi), lalu nyata: `PATH=/usr/lib/postgresql/18/bin:$PATH DUMP_FILE=/root/n.dump /opt/studex/deploy/neon-migrate.sh`
   (cek baris src vs dst per tabel, lalu `alembic stamp head` pada Sydney otomatis; hapus `/root/n.dump` bila gagal di tengah)
5. `systemctl restart studex-backend; curl -fsS https://api.situdex.space/health`
6. Satu query nyata: `psql "$DATABASE_URL" -Atc "select count(*) from users"` (atau tabel utama), bandingkan dengan lama.
7. `cd /opt/studex/backend && ../venv/bin/alembic upgrade head` -> harus no-op.
Rollback: kembalikan DATABASE_URL ke Singapore lewat push-secrets, restart service.

## E. Cutover + decommission (checklist)
1. DB Neon Sydney terverifikasi (D selesai).
2. api.situdex.space memakai Neon Sydney (/health + query nyata).
3. Amplify build sukses + custom domain situdex.space/www (CNAME + validasi ACM via token CF; @ via CNAME flattening). MX/SPF jangan disentuh. Tambah domain *.amplifyapp.com dan situdex.space ke CORS_ORIGINS.
4. Uji login + alur utama di versi AWS.
5. `systemctl enable --now studex-update.timer` (OK sir).
6. [OK SIR] matikan auto-deploy Vercel + suspend Render, tunggu 24 jam.
7. [OK SIR] hapus Vercel + Render.
8. Rotasi token Cloudflare (token lama sempat tampil di chat).
9. [OK SIR] hapus project Neon Singapore setelah backup final.
