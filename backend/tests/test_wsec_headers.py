"""API8: header keamanan di semua respons backend (200, 401, 404)."""
from __future__ import annotations

EXPECTED = {
    "strict-transport-security": "max-age=63072000; includeSubDomains",
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "referrer-policy": "no-referrer",
}


def test_security_headers_present(make_client):
    c = make_client()
    for path in ("/api/health", "/api/files", "/no-such-path"):
        r = c.get(path)
        for k, v in EXPECTED.items():
            assert r.headers.get(k) == v, (path, k, r.headers.get(k))


def test_security_headers_on_cors_reject(make_client):
    c = make_client()
    r = c.options("/api/auth/login", headers={
        "Origin": "https://evil.example", "Access-Control-Request-Method": "POST"})
    assert r.status_code == 400
    for k, v in EXPECTED.items():
        assert r.headers.get(k) == v, k
