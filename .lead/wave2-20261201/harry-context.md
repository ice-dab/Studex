Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex — checkout branch ui/frontend-polish (current). Your commits go here. Untracked files .lead/, docs/PRD-v2.md, next-env.d.ts, tsconfig.tsbuildinfo, backend/studex_backend.egg-info: do NOT commit them (except .lead/ evidence files you create — leave them untracked, lead handles).

Backend (Khalis, sibling worktree /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex-backend, branch feat/core-backend) is BUILT and the lead has a server RUNNING at http://localhost:8000. Authoritative API contract: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/wave2-20261201/api-contract.json — read it first, code against it exactly. Spec: docs/PRD-v2.md (untracked but readable). Wave-1 frontend already has: landing/login/signup/dashboard pages, i18n EN/BM (src/i18n/index.tsx), CredibilityBadge, src/lib/api.ts, src/services/*, Header component. Reuse and extend — do not fork styles.

Existing i18n pattern: check src/i18n/index.tsx and copy the same structure for new strings.

Known Next.js pitfall (project rule): `next build` without NEXT_DIST_DIR clashes with a running `next dev` (.next ownership) -> GET / returns 500. If both needed: NEXT_DIST_DIR=.next-harry and gitignore it. If port 3000 busy, use another port (e.g. 3100) — but note the backend CORS default is http://localhost:3000; if you use another port for screenshots, tell lead in evidence (backend can be restarted with CORS_ORIGINS by lead).

Auth flow: POST /api/auth/signup {email,password,name?} -> {token,user_id}; store token client-side (localStorage ok for hackathon), attach Authorization: Bearer to all API calls. 401 -> route to login.

git identity for your commits: name "Harry", email harry555gunawan@gmail.com. Only for your commits, never global config.

Design skills available to you (mandatory to consult per org rules): web-design-standard, web-ui-standard, impeccable, design-taste-frontend, ui-design-system — load before styling.

Report per tunedintech-core: HASIL / BUKTI / GAGAL / RISIKO / BUTUH KEPUTUSAN.
