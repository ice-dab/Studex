"""Resolve a JWT token to a User row. Dual-mode (W1 Neon Auth):

- Token berbentuk JWT (3 segmen dipisah '.') -> verifikasi Neon Auth (EdDSA/Ed25519,
  JWKS dari NEON_AUTH_JWKS_URL dengan cache TTL 5 menit, issuer = origin
  NEON_AUTH_BASE_URL, leeway 60s), lalu map ke users by email (buat bila belum ada,
  isi neon_user_id).
- Selain itu -> jalur legacy user_for_token (session hex; perilaku tidak berubah).
"""
from __future__ import annotations

import hashlib
import os
import threading
import time
from urllib.parse import urlsplit

import httpx
import jwt as pyjwt
from sqlalchemy import select
from sqlalchemy.orm import Session as OrmSession

from .auth import user_for_token
from .db import User

_JWKS_TTL_SECONDS = 300.0
_LEEWAY_SECONDS = 60.0
_lock = threading.Lock()
_jwks_cache: dict | None = None
_jwks_fetched_at: float = 0.0

# D1 (design-review 2026-12-05): revoke server-side untuk token JWT Neon.
# Logout POST /api/auth/logout memanggil revoke_neon_token; resolve_token
# menolak token yang ada di denylist. In-memory (tanpa ubah schema DB —
# batasan sengaja): cukup untuk proses single-instance; saat multi-instance
# atau persisten lintas restart, pindahkan ke tabel/Redis.
# ponytail: ceiling = shared revocation store.
_revoked_lock = threading.Lock()
_revoked: dict[str, float] = {}  # sha256(token) -> revoke-time (monotonic)


def _revocation_key(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def revoke_neon_token(token: str) -> None:
    """Catat token JWT Neon sebagai dicabut (dipanggil endpoint logout)."""
    with _revoked_lock:
        _revoked[_revocation_key(token)] = time.monotonic()


def _is_revoked(token: str) -> bool:
    with _revoked_lock:
        # prune entri lebih tua dari TTL JWT Neon (1 h) supaya map bounded.
        now = time.monotonic()
        for k in [k for k, t in _revoked.items() if now - t > 3600.0]:
            del _revoked[k]
        return _revocation_key(token) in _revoked


def _jwks_url() -> str:
    return (os.environ.get("NEON_AUTH_JWKS_URL") or "").strip()


def _issuer() -> str:
    base = (os.environ.get("NEON_AUTH_BASE_URL") or "").strip()
    if not base:
        return ""
    parts = urlsplit(base)
    return f"{parts.scheme}://{parts.netloc}"


class NeonAuthError(Exception):
    """Token JWT Neon Auth ditolak (map ke 401 oleh pemanggil)."""


def reset_jwks_cache() -> None:
    """For tests: drop the cached JWKS so the next call refetches."""
    global _jwks_cache, _jwks_fetched_at
    with _lock:
        _jwks_cache = None
        _jwks_fetched_at = 0.0


def _fetch_jwks() -> dict:
    global _jwks_cache, _jwks_fetched_at
    url = _jwks_url()
    if not url:
        raise NeonAuthError("NEON_AUTH_JWKS_URL not configured")
    with _lock:
        if _jwks_cache is not None and time.monotonic() - _jwks_fetched_at < _JWKS_TTL_SECONDS:
            return _jwks_cache
    try:
        resp = httpx.get(url, timeout=5.0)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        raise NeonAuthError(f"JWKS fetch failed: {e}") from e
    if not isinstance(data, dict) or not isinstance(data.get("keys"), list):
        raise NeonAuthError("Malformed JWKS response")
    with _lock:
        _jwks_cache = data
        _jwks_fetched_at = time.monotonic()
    return data


def _signing_key(token: str):
    """kid dari header token -> key JWKS; refetch bila kid tidak dikenal."""
    kid = pyjwt.get_unverified_header(token).get("kid")
    for k in _fetch_jwks().get("keys") or []:
        if kid is None or k.get("kid") == kid:
            return pyjwt.PyJWK.from_dict(k)
    # kid tidak ada di cache (atau token tanpa kid): paksa refetch sekali
    reset_jwks_cache()
    for k in _fetch_jwks().get("keys") or []:
        if kid is None or k.get("kid") == kid:
            return pyjwt.PyJWK.from_dict(k)
    raise NeonAuthError("Unknown kid: key not found in JWKS")


def verify_neon_token(token: str) -> dict:
    """Verifikasi + decode JWT Neon Auth. Raise NeonAuthError bila ditolak."""
    issuer = _issuer()
    if not issuer:
        raise NeonAuthError("NEON_AUTH_BASE_URL not configured")
    try:
        key = _signing_key(token)
        return pyjwt.decode(
            token,
            key.key,
            algorithms=["EdDSA"],
            # Neon Auth menaruh aud == iss (issuer origin); verifikasi keduanya.
            audience=issuer,
            issuer=issuer,
            leeway=_LEEWAY_SECONDS,
            options={"require": ["exp", "iss", "sub", "iat"]},
        )
    except NeonAuthError:
        raise
    except pyjwt.PyJWTError as e:
        raise NeonAuthError(f"JWT verification failed: {e}") from e


def _upsert_neon_user(db: OrmSession, claims: dict) -> User:
    """JWT valid -> users by email (buat bila belum ada, isi neon_user_id)."""
    email = (claims.get("email") or "").strip().lower()
    if not email or "@" not in email:
        raise NeonAuthError("Token carries no usable email claim")
    neon_user_id = claims.get("sub") or None
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email, name=email.split("@", 1)[0], password_hash="neon_auth")
        db.add(user)
    if neon_user_id and user.neon_user_id != neon_user_id:
        user.neon_user_id = neon_user_id
    db.commit()
    db.refresh(user)
    return user


def is_jwt_shape(token: str) -> bool:
    parts = token.split(".")
    return len(parts) == 3 and all(parts)


def resolve_token(db: OrmSession, token: str) -> User:
    """Dual-mode entry point. NeonAuthError -> 401 (biar pemanggil map)."""
    if is_jwt_shape(token):
        if _is_revoked(token):  # D1: token Neon yang sudah di-logout
            raise NeonAuthError("Token revoked")
        claims = verify_neon_token(token)  # raise NeonAuthError -> 401
        return _upsert_neon_user(db, claims)
    return user_for_token(db, token)  # legacy: None -> 401
