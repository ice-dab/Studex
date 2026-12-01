"""Auth: PBKDF2 (stdlib) + server-side session tokens.

Client keeps the raw hex token; DB stores only sha256(token) (M-1).
Sessions expire after 7 days (M-4).
"""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session as OrmSession

from .db import Session as SessionRow, User

_ITERATIONS = 240_000
SESSION_TTL_DAYS = 7


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(dt: datetime) -> datetime:
    """SQLite DateTime round-trips naive; reattach UTC if tzinfo was lost."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), _ITERATIONS)
    return f"pbkdf2_sha256${_ITERATIONS}${salt}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, iters, salt, digest = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iters))
        return secrets.compare_digest(dk.hex(), digest)
    except (ValueError, TypeError):
        return False


def create_user(db: OrmSession, email: str, password: str, name: str = "") -> User:
    user = User(email=email.strip().lower(), name=name.strip(), password_hash=hash_password(password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: OrmSession, email: str, password: str) -> User | None:
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None or not verify_password(password, user.password_hash):
        return None
    return user


def create_session(db: OrmSession, user_id: str) -> str:
    token = secrets.token_hex(32)
    db.add(SessionRow(
        token=_hash_token(token),  # M-1: store digest, never the raw token
        user_id=user_id,
        expires_at=_utcnow() + timedelta(days=SESSION_TTL_DAYS),
    ))
    db.commit()
    return token


def user_for_token(db: OrmSession, token: str) -> User | None:
    if not token:
        return None
    row = db.get(SessionRow, _hash_token(token))
    if row is None:
        return None
    if row.expires_at is not None and _utcnow() >= _as_utc(row.expires_at):
        db.delete(row)  # M-4: lazy-expire dead sessions
        db.commit()
        return None
    return db.get(User, row.user_id)


def delete_session(db: OrmSession, token: str) -> bool:
    """M-4: server-side logout. Returns True if a live row was deleted."""
    row = db.get(SessionRow, _hash_token(token))
    if row is None:
        return False
    db.delete(row)
    db.commit()
    return True
