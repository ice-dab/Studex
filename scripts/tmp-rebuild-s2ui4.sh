#!/bin/bash
# RUN_ID=s2ui4-fe: build .next-s2ui4 (distDir via next.config.mjs, temp) lalu serve :3111.
cd /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex-prod
export NEON_AUTH_COOKIE_SECRET=local-qa-s2ui4-secret-0123456789abcdef
export NEON_AUTH_BASE_URL=http://127.0.0.1:8610
export NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8610
./node_modules/.bin/next build 2>&1 | tail -25
