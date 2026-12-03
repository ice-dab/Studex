# Deploy backend ke EC2 (tanpa Docker)

Backend FastAPI di satu EC2 arm64 (Ubuntu/Debian). Frontend di Amplify (bukan di sini).
Server menarik branch `production` (di-fast-forward manual oleh sir), bukan `main`.

## 1. Paket dan user
```
sudo apt-get update && sudo apt-get install -y git python3-venv python3-pip curl caddy
sudo useradd --system --home /opt/studex --shell /usr/sbin/nologin studex
```

## 2. Clone + venv
```
sudo mkdir -p /opt/studex && sudo chown studex:studex /opt/studex
sudo -u studex git clone --branch production https://github.com/ice-dab/Studex.git /opt/studex
sudo -u studex python3 -m venv /opt/studex/venv
sudo -u studex /opt/studex/venv/bin/pip install -r /opt/studex/backend/requirements.txt
```
Repo privat: siapkan deploy key read-only untuk user `studex`.
`update.sh` jalan sebagai root (unit studex-update.service) dan melakukan `git reset --hard`; setelah itu
jalankan `chown -R studex:studex /opt/studex` bila perlu, atau ubah `User=` unit ke `studex` dan beri sudo
terbatas untuk `systemctl restart studex-backend`.
Tambahkan `git config --global --add safe.directory /opt/studex` untuk root.

## 3. Env file (0600)
```
sudo install -d -m 0750 -o root -g studex /etc/studex
sudo install -m 0600 -o studex -g studex /dev/null /etc/studex/backend.env
sudo -e /etc/studex/backend.env   # isi nilai sendiri, jangan commit
```
Variabel (dibaca `backend/app/*`; format `NAMA=nilai`, tanpa `export`):

Wajib untuk produksi:
- DATABASE_URL (Neon pooled string; kosong = sqlite file, jangan untuk prod)
- CORS_ORIGINS (koma-pisah, origin Amplify; default hanya localhost)
- TRUSTED_PROXY_HOPS (Caddy di depan = 1)
- ILMU_API_KEY, ILMU_BASE_URL, ILMU_MODEL

Opsional:
- SEMANTIC_SCHOLAR_API_KEY, OPENALEX_API_KEY, OPENALEX_EMAIL, CORE_API_KEY, UNPAYWALL_EMAIL
- RESEARCH_LLM_PROVIDER, ENABLE_API_DOCS (1 = aktifkan /docs)
- STUDX_WORKSPACE_DIR, STUDX_FILE_TTL_HOURS, STUDX_AUTOPILOT_DISABLED, STUDX_CLEANUP_DISABLED

Catatan: `STUDX_WORKSPACE_DIR` harus dapat ditulis user `studex`.

## 4. Unit systemd
```
sudo cp /opt/studex/deploy/systemd/studex-backend.service /etc/systemd/system/
sudo cp /opt/studex/deploy/studex-update.service /opt/studex/deploy/studex-update.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now studex-backend
curl -fsS http://127.0.0.1:8000/health      # {"status":"ok"}
```
Timer TIDAK di-enable otomatis. Aktifkan hanya setelah sir OK:
`sudo systemctl enable --now studex-update.timer`

## 5. Caddy (hanya TLS)
```
sudo cp /opt/studex/deploy/caddy/Caddyfile /etc/caddy/Caddyfile
sudo systemctl edit caddy     # tambah: [Service]\nEnvironment=API_DOMAIN=<api.domain>
sudo systemctl restart caddy
```
DNS A record `API_DOMAIN` ke EC2; security group buka 80/443 saja (8000 tertutup).

## 6. Update dan rollback
`deploy/update.sh`: flock, fetch origin/production, reset --hard, pip install, restart, cek `/health` 30 dtk.
Gagal: reset ke SHA lama, restart, exit 1. SHA sama: exit 0 tanpa restart.
Override uji: STUDEX_DIR, HEALTH_URL, GIT_BRANCH, VENV, RESTART_CMD, HEALTH_TIMEOUT, LOCK_FILE.

Migrasi DB: TIDAK otomatis. App memakai `create_all` + ALTER ringan saat startup (backend/app/db.py),
tanpa Alembic. Perubahan skema = gerbang sir sebelum fast-forward `production`.

Memajukan production (oleh sir): `git push origin main:production` (hanya fast-forward).
