"""TDD W1 Neon Auth: dual-mode JWT (EdDSA) verification.

Positif: JWT Ed25519 valid + JWKS mock -> user dibuat/ditemukan, request 200.
Negatif: alg none/HS256, issuer salah, exp lewat, kid tidak dikenal, signature salah.
Legacy: token hex non-JWT tetap lewat user_for_token.
Tidak memanggil URL Neon sungguhan — JWKS via httpx MockTransport.
"""
from __future__ import annotations

import base64
import importlib
import time
from contextlib import ExitStack

import httpx
import jwt as pyjwt
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient

KID = "test-key-1"
ISSUER = "https://auth.example.test"

_priv = Ed25519PrivateKey.generate()
_pub = _priv.public_key()
_raw_pub = _pub.public_bytes_raw()


def _b64url(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _jwks() -> dict:
    return {"keys": [{
        "kty": "OKP", "crv": "Ed25519", "use": "sig", "kid": KID,
        "alg": "EdDSA", "x": _b64url(_raw_pub),
    }]}


def _claims(email: str = "neon.user@example.test") -> dict:
    now = int(time.time())
    return {
        "iss": ISSUER, "sub": "neon-sub-1", "iat": now, "exp": now + 900,
        "email": email,
    }


def _make_jwt(claims: dict | None = None, key=_priv, kid: str | None = KID,
              alg: str = "EdDSA", headers: dict | None = None) -> str:
    hdr = {"alg": alg, "typ": "JWT"}
    if kid is not None:
        hdr["kid"] = kid
    if headers:
        hdr.update(headers)
    return pyjwt.encode(claims if claims is not None else _claims(), key,
                        algorithm=alg, headers=hdr)


def _signed_token_broken_sig() -> str:
    """Token valid yang signature-nya di-flip satu byte."""
    tok = _make_jwt()
    h, p, s = tok.split(".")
    flip = "A" if s[0] != "A" else "B"
    return f"{h}.{p}.{flip}{s[1:]}"


@pytest.fixture()
def make_client(tmp_path, monkeypatch):
    stack = ExitStack()
    monkeypatch.setenv("NEON_AUTH_BASE_URL", f"{ISSUER}/somepath")
    monkeypatch.setenv("NEON_AUTH_JWKS_URL", "https://jwks.example.test/keys")

    def _make(jwks_transport: httpx.MockTransport | None = None) -> TestClient:
        import app.db as db_mod
        import app.neon_auth as neon_mod

        monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
        monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
        monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
        importlib.reload(db_mod)
        neon_mod = importlib.reload(neon_mod)
        if jwks_transport is not None:
            real_get = neon_mod.httpx.get
            def _get(url, **kw):
                return jwks_transport.handle_request(
                    httpx.Request("GET", url))
            monkeypatch.setattr(neon_mod.httpx, "get", _get)
        else:
            monkeypatch.setattr(neon_mod.httpx, "get", real_get)
        for m in ("deps", "workspace", "pdfstudio", "main"):
            importlib.reload(importlib.import_module(f"app.{m}"))
        import app.main as main_mod
        return stack.enter_context(TestClient(main_mod.app))

    yield _make
    stack.close()


def _mock_jwks(keys: list | None = None, status: int = 200):
    body = {"keys": keys if keys is not None else _jwks()["keys"]}

    def handler(request: httpx.Request) -> httpx.Response:
        resp = httpx.Response(status, json=body)
        resp.request = request  # MockTransport tidak set ini otomatis
        return resp

    return httpx.MockTransport(handler)


def _ok(c: TestClient, token: str) -> bool:
    """Authed request succeeded (200) or auth passed but Profile missing (404)."""
    r = c.get("/api/profile", headers={"Authorization": f"Bearer {token}"})
    return r.status_code in (200, 404)


# ---------- positif ----------

def test_neon_jwt_valid_creates_user_and_200(make_client):
    c = make_client(_mock_jwks())
    tok = _make_jwt()
    assert _ok(c, tok)
    from app.db import SessionLocal, User
    db = SessionLocal()
    try:
        u = db.query(User).filter(User.email == "neon.user@example.test").one()
        assert u.neon_user_id == "neon-sub-1"
    finally:
        db.close()


def test_neon_jwt_valid_existing_user_found(make_client):
    c = make_client(_mock_jwks())
    # buat user dulu via signup (jalur legacy)
    r = c.post("/api/auth/signup", json={
        "email": "Neon.User@example.test", "password": "longenough1",
        "name": "Existing"})
    assert r.status_code == 201, r.text
    tok = _make_jwt()  # email sama (lowercase match)
    assert _ok(c, tok)
    from app.db import SessionLocal, User
    db = SessionLocal()
    try:
        users = db.query(User).filter(User.email == "neon.user@example.test").all()
        assert len(users) == 1  # tidak duplikat, ditemukan
        assert users[0].neon_user_id == "neon-sub-1"  # di-link
    finally:
        db.close()


def test_legacy_hex_token_still_works(make_client):
    c = make_client(_mock_jwks())
    r = c.post("/api/auth/signup", json={
        "email": "legacy@example.test", "password": "longenough1", "name": "L"})
    assert r.status_code == 201, r.text
    legacy_token = r.json()["token"]
    assert legacy_token.count(".") == 0  # hex, bukan JWT
    assert _ok(c, legacy_token)


def test_neon_jwt_expired_within_leeway_ok(make_client):
    c = make_client(_mock_jwks())
    claims = _claims()
    claims["exp"] = int(time.time()) - 30  # dalam leeway 60s
    assert _ok(c, _make_jwt(claims=claims))


def _auth(c: TestClient, token: str) -> int:
    """Status kode dari authed route (401 = token ditolak)."""
    return c.get("/api/profile", headers={"Authorization": f"Bearer {token}"}).status_code


# ---------- negatif (5 minimal) ----------

def test_neon_jwt_alg_none_rejected(make_client):
    c = make_client(_mock_jwks())
    claims = {k: v for k, v in _claims().items() if k != "exp"}
    tok = _make_jwt(claims, key="", alg="none")
    assert _auth(c, tok) == 401


def test_neon_jwt_wrong_issuer_rejected(make_client):
    c = make_client(_mock_jwks())
    claims = _claims()
    claims["iss"] = "https://evil.example.test"
    assert _auth(c, _make_jwt(claims=claims)) == 401


def test_neon_jwt_expired_beyond_leeway_rejected(make_client):
    c = make_client(_mock_jwks())
    claims = _claims()
    claims["exp"] = int(time.time()) - 600  # jauh di luar leeway
    assert _auth(c, _make_jwt(claims=claims)) == 401


def test_neon_jwt_unknown_kid_rejected(make_client):
    c = make_client(_mock_jwks())
    tok = _make_jwt(kid="missing-kid")
    assert _auth(c, tok) == 401


def test_neon_jwt_bad_signature_rejected(make_client):
    c = make_client(_mock_jwks())
    assert _auth(c, _signed_token_broken_sig()) == 401


def test_neon_jwt_hs256_cross_alg_rejected(make_client):
    c = make_client(_mock_jwks())
    # cross-alg: sign HS256 with public key bytes as secret
    tok = _make_jwt(alg="HS256", key=_b64url(_raw_pub).encode())
    assert _auth(c, tok) == 401


def test_jwks_unreachable_is_401_not_500(make_client):
    # JWKS fetch gagal -> NeonAuthError -> 401, bukan crash
    def handler(request: httpx.Request) -> httpx.Response:
        resp = httpx.Response(503, json={})
        resp.request = request
        return resp
    c = make_client(httpx.MockTransport(handler))
    assert _auth(c, _make_jwt()) == 401


# ---------- JWKS cache & kid refetch ----------

def test_jwks_cached_then_refetch_on_new_kid(make_client):
    fetches = {"n": 0}
    key2 = Ed25519PrivateKey.generate()
    def jwks_for(kid: str, pub_bytes: bytes) -> dict:
        return {"keys": [{
            "kty": "OKP", "crv": "Ed25519", "use": "sig", "kid": kid,
            "alg": "EdDSA", "x": _b64url(pub_bytes)}]}
    def handler(request: httpx.Request) -> httpx.Response:
        fetches["n"] += 1
        if fetches["n"] == 1:
            resp = httpx.Response(200, json=jwks_for(KID, _raw_pub))
        else:
            resp = httpx.Response(200, json=jwks_for("key-2", key2.public_key().public_bytes_raw()))
        resp.request = request
        return resp
    c = make_client(httpx.MockTransport(handler))
    assert _auth(c, _make_jwt()) in (200, 404)
    assert fetches["n"] == 1
    # request kedua pakai cache (tanpa fetch baru)
    assert _auth(c, _make_jwt()) in (200, 404)
    assert fetches["n"] == 1
    # kid baru -> refetch (kid tidak dikenal) -> valid
    tok2 = _make_jwt(key=key2, kid="key-2")
    assert _auth(c, tok2) in (200, 404)
    assert fetches["n"] == 2
