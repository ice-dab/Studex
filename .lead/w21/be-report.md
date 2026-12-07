# Backend Report — Studex Neon Auth W1: dual-mode JWT (TDD)

RUN_ID=neonauth-w1-211443

Status: SELESAI. LOKAL SAJA — tidak push, tidak deploy, tidak mutasi
Neon/AWS/CF, `alembic upgrade` TIDAK dijalankan (migration file saja).

## 1. Hasil pytest (rerun kedua kali, backend/.venv)

Run 1:
350 passed, 1 skipped, 1163 warnings in 120.33s (0:02:00)

Run 2:
350 passed, 1 skipped, 1163 warnings in 117.37s (0:01:57)

Run 3 (setelah sensitivity test dipulihkan, final):
350 passed, 1 skipped, 1163 warnings in 119.21s (0:01:59)

File tes baru: backend/tests/test_w1_neon_auth.py — 12 tes, dua run stabil:
Run 1: 12 passed, 59 warnings in 1.48s
Run 2: 12 passed, 59 warnings in 1.54s

Skipped (1) adalah tes lama yang sudah skip sebelum perubahan ini (bukan
terdampak W1).

## 2. Uji sensitivity (regresi -> GAGAL -> pulihkan -> HIJAU)

Regresi yang disuntikkan ke backend/app/neon_auth.py (melemahkan verifikasi):

    --- a/backend/app/neon_auth.py
    +++ b/backend/app/neon_auth.py
    @@ -98,8 +98,8 @@ def verify_neon_token(token: str) -> dict:
             return pyjwt.decode(
                 token,
                 key.key,
    -            algorithms=["EdDSA"],
    -            issuer=issuer,
    +            algorithms=["EdDSA", "HS256", "none"],  # REGRESI: alg longgar
    +            issuer=None,  # REGRESI: issuer tidak dicek
                 leeway=_LEEWAY_SECONDS,
                 options={"require": ["exp", "iss", "sub", "iat"]},

Hasil pytest saat regresi aktif (2 tes GAGAL):

    FAILED tests/test_w1_neon_auth.py::test_neon_jwt_wrong_issuer_rejected
    E       AssertionError: assert 404 == 401
    E       +  where 404 = _auth(<TestClient>, 'eyJhbG...')  # token issuer
    E         https://evil.example.test DITERIMA, user dibuat (404 profile) — seharusnya 401
    FAILED tests/test_w1_neon_auth.py::test_neon_jwt_hs256_cross_alg_rejected
    E       TypeError: Expected a string or bytes value  # HS256 diproses dengan
    E         kunci Ed25519 publik — seharusnya ditolak di depan (401)
    2 failed, 10 passed, 59 warnings in 3.01s

Artinya: tes benar-benar menjaga issuer check dan pembatasan alg.
Setelah dipulihkan (diff kebalikan di atas):

    12 passed, 59 warnings in 2.55s
    350 passed, 1 skipped (full suite)

## 3. git log dan file yang berubah

git log --oneline (setelah commit W1):

    2b3581d feat(auth): W1 dual-mode JWT Neon Auth (EdDSA/Ed25519, JWKS cache, neon_user_id)
    898ce33 docs: Neon Auth user migration plan
    de0a5c7 chore: Next 16 tsconfig/next-env; chmod +x deploy/update.sh

Commit lokal di branch feat/neon-auth (2b3581d), add per file (bukan -A),
tidak push. File yang berubah/dibuat (7):

- backend/app/neon_auth.py (BARANG BARU) — verifikasi JWT Neon Auth: EdDSA,
  JWKS fetch dari NEON_AUTH_JWKS_URL (cache TTL 300s, refetch bila kid tidak
  dikenal), issuer = origin NEON_AUTH_BASE_URL, leeway 60s; mapping email ->
  users (buat bila belum ada, isi neon_user_id); NeonAuthError -> 401.
- backend/app/deps.py — current_user dual-mode: JWT shape (3 segmen dipisah
  titik) -> resolve_token (Neon); selain itu -> user_for_token lama.
- backend/app/main.py — current_user duplikat (baris ~201): dual-mode sama.
- backend/app/db.py — User.neon_user_id (ORM, nullable String(64));
  _COLUMN_ADDITIONS + partial unique index uq_users_neon_user_id
  (WHERE neon_user_id IS NOT NULL — NULL tetap boleh berulang untuk user
  legacy) di init_db.
- backend/requirements.txt — + PyJWT[crypto]>=2.8.
- backend/alembic/versions/0002_neonauth_w1_users_neon_user_id.py (BARANG BARU).
- backend/tests/test_w1_neon_auth.py (BARANG BARU).

File autopilot_* dan test_w19* TIDAK disentuh.

## 4. Path migration alembic (TIDAK dijalankan)

backend/alembic/versions/0002_neonauth_w1_users_neon_user_id.py
(revision: neonauth_w1_users, down_revision: baseline). Isi: ADD COLUMN
users.neon_user_id VARCHAR(64) nullable (expand) + CREATE UNIQUE INDEX
partial uq_users_neon_user_id; downgrade: drop index + drop column.
`alembic upgrade` TIDAK dijalankan ke database mana pun.

## 5. Status lib

PyJWT[crypto] / cryptography TIDAK terpasang di venv backend sebelumnya
(verifikasi via find_spec di venv: jwt False, cryptography False; pip list
tidak memuatnya; mode -c terblokir single-query sehingga cek lewat skrip
file sementara, lalu skrip dihapus). Ditambahkan:
- venv: PyJWT 2.15.1 + cryptography 51.0.0 (pip install "PyJWT[crypto]")
- requirements.txt: + PyJWT[crypto]>=2.8 (satu-satunya dependensi baru)
EdDSA tersedia di PyJWT default algorithms (d diverifikasi "EdDSA OK: True").

## Catatan desain singkat

- Token tanpa kid: fallback refetch sekali lalu cocokkan key pertama yang
  cocok kty/crv — kid tetap jalur utama.
- JWKS unreachable/5xx -> NeonAuthError -> 401 (bukan 500); ada tes khusus.
- User baru Neon: password_hash sentinel "neon_auth" (kolom non-null);
  login password legacy tidak akan cocok (PBKDF2 format check gagal) — aman.
- Mapping by email: user signup legacy dengan email sama di-link
  neon_user_id (tes ada; tepat 1 baris, tidak duplikat).
- Leeway 60s; exp di dalam leeway diterima, 600s lewat ditolak (keduanya
  dites).
