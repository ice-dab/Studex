#!/bin/bash
# RUN_ID=s2ui7-20261207-owl: serve .next-s2ui7 di :3112 utk QA visual.
cd /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex-prod
export NEXT_DIST_DIR=.next-s2ui7
export PORT=3112
export NEON_AUTH_COOKIE_SECRET=local-qa-s2ui7-secret-0123456789abcdef
export NEON_AUTH_BASE_URL=http://127.0.0.1:8610
export NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8610
exec ./node_modules/.bin/next start
