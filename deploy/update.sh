#!/usr/bin/env bash
# Update backend dari origin/production. Tanpa migrasi DB otomatis.
# Override untuk uji: STUDEX_DIR, HEALTH_URL, GIT_BRANCH, VENV, RESTART_CMD, HEALTH_TIMEOUT, LOCK_FILE.
set -euo pipefail

DIR="${STUDEX_DIR:-/opt/studex}"
BRANCH="${GIT_BRANCH:-production}"
HEALTH_URL="${HEALTH_URL:-http://127.0.0.1:8000/health}"
VENV="${VENV:-$DIR/venv}"
RESTART_CMD="${RESTART_CMD:-systemctl restart studex-backend}"
HEALTH_TIMEOUT="${HEALTH_TIMEOUT:-30}"
LOCK="${LOCK_FILE:-/tmp/studex-update.lock}"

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
# ponytail: migrasi DB tidak dijalankan; app memakai create_all saat startup (db.py).
$RESTART_CMD || rollback "restart"
wait_health || rollback "health $HEALTH_URL tidak OK dalam ${HEALTH_TIMEOUT}s"
log "OK $NEW sehat"
