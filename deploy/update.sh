#!/usr/bin/env bash
# Update backend dari origin/production + migrasi Alembic (gagal -> rollback).
# Override untuk uji: STUDEX_DIR, HEALTH_URL, GIT_BRANCH, VENV, RESTART_CMD, HEALTH_TIMEOUT, LOCK_FILE, ALEMBIC_CMD.
set -euo pipefail

DIR="${STUDEX_DIR:-/opt/studex}"
BRANCH="${GIT_BRANCH:-production}"
HEALTH_URL="${HEALTH_URL:-http://127.0.0.1:8000/health}"
PUBLIC_HEALTH_URL="${PUBLIC_HEALTH_URL:-https://api.situdex.space/health}"
VENV="${VENV:-$DIR/venv}"
RESTART_CMD="${RESTART_CMD:-systemctl restart studex-backend}"
ALEMBIC_CMD="${ALEMBIC_CMD:-}"  # kosong -> $VENV/bin/alembic bila ada, else `alembic`
HEALTH_TIMEOUT="${HEALTH_TIMEOUT:-30}"
LOCK="${LOCK_FILE:-/tmp/studex-update.lock}"

if [ -z "$ALEMBIC_CMD" ]; then
  if [ -x "$VENV/bin/alembic" ]; then ALEMBIC_CMD="$VENV/bin/alembic"; else ALEMBIC_CMD="alembic"; fi
fi

log() { echo "[update $(date +%H:%M:%S)] $*"; }

# lock: flock bila ada (Linux), fallback mkdir (macOS, uji)
if command -v flock >/dev/null 2>&1; then
  exec 9>"$LOCK"
  flock -n 9 || { log "update lain berjalan, keluar"; exit 0; }
else
  mkdir "$LOCK.d" 2>/dev/null || { log "update lain berjalan, keluar"; exit 0; }
  trap 'rmdir "$LOCK.d"' EXIT
fi

cd "$DIR"
OLD=$(git rev-parse HEAD)
git fetch --quiet origin "$BRANCH"
NEW=$(git rev-parse "origin/$BRANCH")
if [ "$OLD" = "$NEW" ]; then
  log "SHA sama ($OLD), tidak ada perubahan"
  exit 0
fi

log "update $OLD -> $NEW"
git reset --hard "origin/$BRANCH"

wait_health() {
  for _ in $(seq 1 "$HEALTH_TIMEOUT"); do
    curl -fsS -o /dev/null --max-time 2 "$HEALTH_URL" 2>/dev/null && return 0
    sleep 1
  done
  return 1
}

rollback() {
  log "GAGAL: $1. rollback ke $OLD"
  git reset --hard "$OLD"
  "$VENV/bin/pip" install -q -r backend/requirements.txt || log "pip rollback gagal"
  $RESTART_CMD || log "restart rollback gagal"
  exit 1
}

"$VENV/bin/pip" install -q -r backend/requirements.txt || rollback "pip install"
# migrasi DB sebelum restart; alembic stamp/upgrade aman untuk DB yang sudah ada skema
cd backend && $ALEMBIC_CMD -c alembic.ini upgrade head || { cd ..; rollback "alembic upgrade"; }
cd ..
$RESTART_CMD || rollback "restart"
wait_health || rollback "health $HEALTH_URL tidak OK dalam ${HEALTH_TIMEOUT}s"
# health publik (via Caddy/domain) setelah lokal OK; kosongkan PUBLIC_HEALTH_URL untuk skip
if [ -n "$PUBLIC_HEALTH_URL" ]; then
  PH_TIMEOUT=$((HEALTH_TIMEOUT * 2))
  for _ in $(seq 1 "$PH_TIMEOUT"); do
    if curl -fsS -o /dev/null --max-time 5 "$PUBLIC_HEALTH_URL" 2>/dev/null; then
      log "OK $NEW sehat (lokal + publik $PUBLIC_HEALTH_URL)"
      exit 0
    fi
    sleep 1
  done
  rollback "health publik $PUBLIC_HEALTH_URL tidak OK dalam ${PH_TIMEOUT}s"
fi
log "OK $NEW sehat"
