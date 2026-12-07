#!/bin/bash
# RUN_ID=s2ui-20261207-owl: rebuild .next-s2ui (fix QA ProjectSources) lalu restart server 3111.
cd /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex-prod
export NEXT_DIST_DIR=.next-s2ui
export NEON_AUTH_COOKIE_SECRET=local-dummy-secret-0123456789abcdef0123456789
export NEON_AUTH_BASE_URL=http://127.0.0.1:8610
export NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8610
./node_modules/.bin/next build 2>&1 | tail -20
