#!/usr/bin/env bash
# Migrasi data Neon: SRC_URL -> dump file -> DST_URL, verifikasi baris, alembic stamp.
# URL HANYA dari env: NEON_SRC_URL, NEON_DST_URL. Tidak pernah dicetak/log.
# DRY_RUN=1 hanya cetak langkah (tetap tidak menyentuh DB).
# Alembic dijalankan dari backend/ dengan DATABASE_URL=DST (dialek psycopg3 dieja env.py).
# Override: DUMP_FILE, STUDEX_DIR, ALEMBIC_CMD.
set -euo pipefail

DIR="${STUDEX_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
DUMP_FILE="${DUMP_FILE:-$(mktemp -t neon-migrate.XXXXXX)}"
ALEMBIC_CMD="${ALEMBIC_CMD:-$DIR/venv/bin/alembic}"
DRY_RUN="${DRY_RUN:-0}"

log() { echo "[neon-migrate $(date +%H:%M:%S)] $*"; }

if [ "$DRY_RUN" = "1" ]; then
  log "DRY_RUN: langkah yang akan dijalankan:"
  cat <<EOF
1. pg_dump --format=custom --no-owner --no-acl "\$NEON_SRC_URL" > "$DUMP_FILE"
2. pg_restore --no-owner --no-acl --dbname "\$NEON_DST_URL" "$DUMP_FILE"
3. verifikasi: SELECT count(*) per tabel dari SRC vs DST (psql, tidak mencetak URL)
4. DATABASE_URL=\$NEON_DST_URL $ALEMBIC_CMD -c backend/alembic.ini stamp head
EOF
  log "DRY_RUN selesai — tidak ada koneksi DB dibuat."
  exit 0
fi

[ -n "${NEON_SRC_URL:-}" ] || { echo "NEON_SRC_URL env wajib" >&2; exit 1; }
[ -n "${NEON_DST_URL:-}" ] || { echo "NEON_DST_URL env wajib" >&2; exit 1; }

# URL tidak pernah dicetak: psql/pg_dump tidak di-verbose, log hanya nama langkah.
log "1/4 pg_dump (custom, --no-owner --no-acl)"
pg_dump --format=custom --no-owner --no-acl "$NEON_SRC_URL" > "$DUMP_FILE"

log "2/4 pg_restore ke DST"
pg_restore --no-owner --no-acl --dbname "$NEON_DST_URL" "$DUMP_FILE"

log "3/4 verifikasi jumlah baris per tabel"
tables=$(psql --no-psqlrc --tuples-only -A -c \
  "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename" \
  "$NEON_SRC_URL")
fail=0
for t in $tables; do
  src_n=$(psql --no-psqlrc --tuples-only -A -c "SELECT count(*) FROM \"$t\"" "$NEON_SRC_URL")
  dst_n=$(psql --no-psqlrc --tuples-only -A -c "SELECT count(*) FROM \"$t\"" "$NEON_DST_URL")
  if [ "$src_n" != "$dst_n" ]; then
    log "MISMATCH $t: src=$src_n dst=$dst_n"
    fail=1
  else
    log "OK $t: $src_n baris"
  fi
done
[ "$fail" = "0" ] || { log "verifikasi baris GAGAL"; exit 1; }

log "4/4 alembic stamp head pada DST"
( cd "$DIR/backend" && DATABASE_URL="$NEON_DST_URL" $ALEMBIC_CMD -c alembic.ini stamp head )

rm -f "$DUMP_FILE"
log "selesai: data terverifikasi, skema distamp head."
