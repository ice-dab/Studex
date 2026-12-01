"""Auth: PBKDF2 (stdlib) + server-side session tokens.

Token = hex session id stored in DB. Bearer token -> user id.
"""
from __future__ import annotations

import hashlib
import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session as OrmSession

from .db import Session as SessionRow, User

_ITERATIONS = 240_000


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
    db.add(SessionRow(token=token, user_id=user_id))
    db.commit()
    return token


def user_for_token(db: OrmSession, token: str) -> User | None:
    if not token:
        return None
    row = db.get(SessionRow, token)
    if row is None:
        return None
    return db.get(User, row.user_id)
