#!/usr/bin/env bash
# Uji update.sh terhadap bare repo lokal. Pakai: deploy/test-update.sh
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)/update.sh"
T="$(mktemp -d "${TMPDIR:-/tmp}/studex-uptest.XXXXXX")"
cd "$T"
git init -q --bare bare.git
git clone -q bare.git work 2>/dev/null
cd work
git config user.email t@t; git config user.name t
mkdir backend; echo "fastapi" > backend/requirements.txt; echo v1 > backend/v
git add .; git commit -qm v1; git branch -M production; git push -q origin production
cd ..
git clone -q -b production bare.git opt
mkdir -p venv/bin; printf '#!/bin/sh\nexit 0\n' > venv/bin/pip; chmod +x venv/bin/pip
printf '#!/bin/sh\necho "alembic $* (fake venv)"\nexit 0\n' > venv/bin/alembic; chmod +x venv/bin/alembic
mkdir -p www; echo ok > www/health
PORT=18765
export STUDEX_DIR="$T/opt" VENV="$T/venv" HEALTH_URL="http://127.0.0.1:$PORT/health" \
  RESTART_CMD="echo restart-called" ALEMBIC_CMD="$T/venv/bin/alembic" HEALTH_TIMEOUT=4 LOCK_FILE="$T/lock"
head_sha() { git -C "$T/opt" rev-parse --short HEAD; }

echo "== (a) SHA sama"; echo "HEAD=$(head_sha)"
set +e; bash "$SRC"; echo "exit=$?"; set -e

push_commit() { (cd "$T/work"; echo "$1" > backend/v; git commit -qam "$1"; git push -q origin production); }

echo "== (b) commit baru sehat"
push_commit v2
python3 -m http.server $PORT --bind 127.0.0.1 --directory www >/dev/null 2>&1 & echo $! > "$T/pid"
sleep 1
echo "HEAD sebelum=$(head_sha)"
set +e; bash "$SRC"; echo "exit=$?"; set -e
echo "HEAD sesudah=$(head_sha) isi=$(cat "$T/opt/backend/v")"
kill "$(cat "$T/pid")"; sleep 1

echo "== (c) commit baru, health mati"
push_commit v3
echo "HEAD sebelum=$(head_sha)"
set +e; bash "$SRC"; echo "exit=$?"; set -e
echo "HEAD sesudah=$(head_sha) isi=$(cat "$T/opt/backend/v") (harus v2)"
rm -rf "$T"
