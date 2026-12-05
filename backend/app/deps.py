"""Shared auth dependency for Wave 4 routers — same pattern as main.current_user."""
from __future__ import annotations

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session as OrmSession

from .auth import user_for_token
from .db import SessionLocal, User
from .neon_auth import NeonAuthError, resolve_token

_bearer = HTTPBearer(auto_error=False)


def current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> User:
    if creds is None or not creds.credentials:
        raise HTTPException(status_code=401, detail="Missing bearer token")
    db: OrmSession = SessionLocal()
    try:
        try:
            user = resolve_token(db, creds.credentials)
        except NeonAuthError as e:
            raise HTTPException(status_code=401, detail=str(e))
        if user is None:
            raise HTTPException(status_code=401, detail="Invalid or expired token")
        db.add(user)
        return user
    finally:
        db.close()
