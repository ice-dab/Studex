#!/bin/bash
cd /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex-prod
export NEXT_DIST_DIR=.next-s2ui
export NEON_AUTH_COOKIE_SECRET=local-dummy-secret-0123456789abcdef0123456789
export NEON_AUTH_BASE_URL=http://127.0.0.1:8610
export NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8610
exec ./node_modules/.bin/next start -p 3111
