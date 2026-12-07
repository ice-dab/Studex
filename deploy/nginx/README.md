# deploy/nginx — QA-003(b) (RUN_ID=bae02edc-32e2-4698-b282-76fd3014ee2d)

Status: **FIXED-UNVERIFIED, PENDING-DEPLOY**. Konfigurasi disimpan di repo saja.
Edge live api.situdex.space = **Caddy** (deploy/caddy/Caddyfile), bukan nginx.
HSTS live di-set oleh FastAPI (backend/app/main.py, commit 1e21159: max-age=31536000
tanpa includeSubDomains) dan baru aktif setelah `systemctl restart studex-backend`
— itu wewenang OWL/sir, bukan agent.

File: `api.situdex.conf` — diff config nginx setara Caddyfile + HSTS kontrak.

## Instruksi deploy (HANYA dengan izin sir; prod read-only untuk agent)

Bila sir memilih mengaktifkan nginx (menggantikan Caddy) di EC2:

1. `sudo apt-get install -y nginx`
2. `sudo cp /opt/studex/deploy/nginx/api.situdex.conf /etc/nginx/sites-available/studex-api.conf`
3. `sudo ln -s /etc/nginx/sites-available/studex-api.conf /etc/nginx/sites-enabled/`
4. `sudo rm /etc/nginx/sites-enabled/default` (bila ada, konflik port 80)
5. Siapkan sertifikat TLS ke `/etc/nginx/ssl/` (path di conf), atau ganti ke
   sertifikat Caddy yang sudah ada (`systemctl stop caddy` dulu bila berpindah port).
6. `sudo nginx -t`
7. `sudo systemctl reload nginx` (atau `restart` bila baru instal)
8. Port 8000 tetap tertutup dari luar (security group 80/443 saja).

Alternatif tanpa pindah edge (lebih kecil risikonya): cukup restart
`studex-backend` setelah fast-forward production — HSTS dari FastAPI.

## Verifikasi pasca-deploy

```
curl -sI https://api.situdex.space/health | grep -i strict-transport-security
# HARUS: strict-transport-security: max-age=31536000
# TIDAK BOLEH ada includeSubDomains
curl -fsS https://api.situdex.space/health   # {"status":"ok"}
curl -sI http://api.situdex.space/health | head -1   # 301 ke https
# FE (Amplify, deploy oleh OWL):
curl -sI https://situdex.space | grep -i strict-transport-security
# HARUS: max-age=31536000
```

Kondisi "sebelum" (curl read-only 2026-12-05, bukti tersimpan):
- https://situdex.space: TIDAK ada header HSTS.
- https://api.situdex.space/health: `strict-transport-security: max-age=63072000; includeSubDomains`.

Rollback: `sudo systemctl stop nginx; sudo systemctl start caddy`
(kembalikan Caddyfile bila ditimpa), atau `git reset` ke SHA sebelum
fast-forward lalu restart `studex-backend` (deploy/update.sh handle otomatis).
