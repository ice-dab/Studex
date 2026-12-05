# Neon Auth Migration - Legacy FastAPI Users

Status: DOCUMENT ONLY. Nothing here has been executed. Branch feat/neon-auth.

## 1. Facts (from backend/app/db.py, auth.py, main.py)

- Table `users` (model `User` in backend/app/db.py): id (str32 PK), email (unique, stored lowercase), name, password_hash, created_at, plus profile columns (display_name, birth_date, education_level, field_of_study, avatar_path, avatar_mime, onboarding_done, personalize_ai).
- Hash format: `pbkdf2_sha256$240000$<salt>$<digest>` (stdlib PBKDF2, not bcrypt/argon2).
- Login: POST /api/auth/login -> `authenticate` -> `create_session` -> random hex token (64 chars, not JWT). DB stores sha256(token) in table `sessions`; TTL 7 days.
- Signup: POST /api/auth/signup (409 on duplicate email). Email always `strip().lower()`.
- Backend team W1 (not yet run): dual-mode `current_user` (Neon JWT EdDSA + legacy token), column `users.neon_user_id` (alembic migration, not applied).
- Frontend W1: flag `NEXT_PUBLIC_AUTH_PROVIDER` ('neon' vs legacy default).

## 2. Migration plan: 23 users (incl. test accounts)

Key: email (lowercased, trimmed). Legacy `users.id` stays the app primary key; all topics/profile FK remain untouched.

1. Export list: `SELECT id, email, name FROM users` (23 rows). Mark test accounts; decide to drop or keep.
2. Check duplicates after lowercase/trim (expected 0; legacy already lowercases).
3. Create Neon Auth users by email (Neon Auth admin/API, or let each user sign up/reset). Do NOT copy `password_hash`.
4. On first Neon login, backend maps JWT email -> `users` row and fills `users.neon_user_id` (mapping built by backend team). No new row if email matches.
5. Verify: count of users with neon_user_id set grows; 0 orphan rows; no duplicate users.

## 3. Limitation: password hashes cannot transfer

Neon Auth = managed Better Auth. Its password hash format differs from `pbkdf2_sha256$...`; legacy hashes cannot be imported and cannot be verified by Neon. Users must set a new password.

### Option A - Mass password reset
Send a reset email to all 23 users before/at cutover.
- Pro: simple, no custom code, every user verified by email.
- Con: users must act before they can log in; emails can land in spam; needs production SMTP first (shared dev SMTP is not for prod).

### Option B - First-login "set password"
User tries login on Neon, fails (no credential) -> UI offers "Set your password" -> email link verifies identity -> user sets new password.
- Pro: friendlier, user acts only when returning.
- Con: needs extra UI/endpoint; Neon user must exist first (step 2.3); more code to test.

### Recommendation
Option A for 23 users. Small number, zero custom code, lowest risk. Add a "Forgot password" link on the login page as the permanent fallback. Choose B only if user count grows past a few hundred.

## 4. Cutover sequence

1. Preflight
   - Prod checklist: https://neon.com/docs/auth/production-checklist.md
   - Production actions in section 6 done (domains, OAuth, SMTP).
   - Backup DB (users, sessions, all user-owned tables). Verify restore.
   - Apply alembic migration for `users.neon_user_id` on staging first; backend dual-mode deployed with legacy still default.
   - Test mass-reset email deliverability to 2 internal addresses.
2. Freeze
   - Announce window. Disable signup (legacy) and stop schema changes. Keep backend read/write for existing tokens.
3. Migrate non-auth data
   - Run alembic upgrade on prod (adds neon_user_id, nullable). Confirm row counts of users/topics/profile unchanged.
   - Create/verify Neon users for 23 emails.
4. Switch auth
   - Deploy frontend with `NEXT_PUBLIC_AUTH_PROVIDER=neon`; backend keeps accepting legacy tokens.
   - Send password reset emails (Option A).
5. Smoke test
   - Login with email+password after reset; Google; GitHub.
   - GET /api/... with Neon JWT returns same user (same users.id, profile intact).
   - Logout, expired JWT refresh, login.situdex.space /login, cookie domain .situdex.space.
   - Check neon_user_id filled, no duplicate users.
6. Open
   - Lift freeze, enable signup via Neon. Monitor 401 rate and email bounces 48 h.
   - After stable period, remove legacy path (separate task).

## 5. Rollback

Trigger: smoke test fails, 401 spike, or email delivery failure.
1. Set `NEXT_PUBLIC_AUTH_PROVIDER` to anything other than 'neon' (or unset) and redeploy frontend -> legacy login via POST /api/auth/login.
2. Backend stays dual-mode: legacy tokens still accepted; do not remove the code. `users.password_hash` untouched, so legacy passwords still work (never deleted during migration).
3. Users who set new Neon-only passwords: legacy password is still the old one; tell them if needed.
4. Keep `neon_user_id` column (nullable, harmless). Do not drop neon_auth schema.
5. Re-enable legacy signup if disabled in freeze.
Rollback constraint: sessions issued by Neon are not valid on legacy flow; users log in again.

## 6. Production actions that REQUIRE sir (do not execute)

- `neon neon-auth domain add https://situdex.space` and `https://login.situdex.space`
- GitHub OAuth app: callback = `NEON_AUTH_BASE_URL` + `/callback/github`
- Google OAuth app (production): callback = `NEON_AUTH_BASE_URL` + `/callback/google`
- Custom SMTP for production (shared SMTP is dev only; needed for verification and reset emails)
- Prod DB: apply alembic migration; prod deploy; send mass email (user-facing).

## 7. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Duplicate user if email casing differs (Neon keeps case, legacy lowercases) | Second users row / lost data | Backend mapping must lowercase+trim before lookup; pre-check Neon emails; test with mixed-case email |
| Legacy sessions invalid after cutover (frontend sends no legacy token) | Everyone logged out | Announce; dual-mode backend keeps old tokens valid until 7-day TTL for rollback |
| Neon JWT lives 15 min | Expired token mid-request | Frontend refreshes via Neon session; backend returns 401 clean; backend maps user by email (done by backend team) |
| Reset emails not delivered | Users locked out | Production SMTP before cutover; test deliverability; fallback manual reset |
| Test accounts mixed with real | Noise | Decide drop/keep in step 2.1 |
| Cookie domain / subdomain misconfig | Login loops | Smoke test on login.situdex.space; domain add (section 6) first |
