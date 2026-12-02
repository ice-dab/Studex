# GOAL — Harry (frontend) — fix git author email + env cleanup

Repo /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex, branch ui/frontend-polish.

1. Your 7 wave-2 commits (ffe769e..873c102) have WRONG author email: harry555gunwan@gmail.com (missing 'a'). Correct: harry555gunawan@gmail.com. Fix with:
   git rebase -i dfe24f9 --exec 'git commit --amend --no-edit -c user.name="Harry" -c user.email=harry555gunawan@gmail.com'
   or per-commit: git commit --amend --reset-author ... with correct identity for EACH of the 7 commits (interactive rebase with GIT_SEQUENCE_EDITOR to mark all as edit, then amend each).
   All 7 must end with author Harry <harry555gunawan@gmail.com>. Do NOT change commit messages. Do NOT push.

2. .env.local currently has NEXT_PUBLIC_API_BASE_URL=http://localhost:3200 (CORS relay hack). Fix: set NEXT_PUBLIC_API_BASE_URL=http://localhost:8000 and stop relying on the relay; port 3000 is occupied by an unrelated process so dev server stays on 3100. Add CORS note is NOT your job (lead will restart backend with CORS_ORIGINS=http://localhost:3100). Do NOT commit .env.local (gitignored).

3. Verify: npx tsc --noEmit exit 0. Do not touch backend/, do not touch other pages.

4. Evidence: append to /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/wave2-20261201/evidence-harry.md a section "## Post-fix" with git log (sha, author email) proving all 7 commits now harry555gunawan@gmail.com, and current .env.local content (values, not secrets — it has no secrets, just URLs).

Backup rule: before modifying existing files, back up to /tmp/harry-wave2.<epoch>.<filename>.orig.
