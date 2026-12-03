#!/bin/bash
# start backend 8299 + next 3119 (foreground holds; run with background)
SRC=/Users/khalisalfaruq/Documents/project_tunedintech.com/Studex
D=$TMPDIR/w17fe-qa; rm -rf $D; mkdir -p $D
cd $SRC/backend
DATABASE_URL="sqlite:///$D/qa.db" STUDX_WORKSPACE_DIR="$D/ws" STUDX_CLEANUP_DISABLED=1 CORS_ORIGINS="http://localhost:3119,http://127.0.0.1:3119" \
  .venv/bin/python -m uvicorn app.main:app --port 8299 --log-level warning > $D/server.log 2>&1 &
BP=$!
cd $TMPDIR/w17fe-build
npx next start -p 3119 > $D/next.log 2>&1 &
NP=$!
trap 'kill $BP $NP 2>/dev/null' EXIT
wait
