"""SA-03: login/signup rate limit (10 req/menit per IP) -> 429 + Retry-After."""
from __future__ import annotations


def test_login_429_after_threshold(make_client):
    c = make_client()
    body = {"email": "nobody@example.com", "password": "wrong-pass"}
    codes = [c.post("/api/auth/login", json=body).status_code for _ in range(10)]
    assert codes == [401] * 10
    r = c.post("/api/auth/login", json=body)
    assert r.status_code == 429, r.text
    assert int(r.headers["Retry-After"]) >= 1


def test_signup_429_after_threshold(make_client):
    c = make_client()
    for i in range(10):
        r = c.post("/api/auth/signup", json={"email": f"u{i}@example.com", "password": "password123"})
        assert r.status_code == 201, r.text
    r = c.post("/api/auth/signup", json={"email": "u99@example.com", "password": "password123"})
    assert r.status_code == 429, r.text
    assert "Retry-After" in r.headers


def test_spoofed_xff_does_not_bypass(make_client):
    c = make_client()
    body = {"email": "nobody@example.com", "password": "wrong-pass"}
    for i in range(10):
        c.post("/api/auth/login", json=body, headers={"X-Forwarded-For": f"9.9.9.{i}, 1.2.3.4"})
    r = c.post("/api/auth/login", json=body, headers={"X-Forwarded-For": "8.8.8.8, 1.2.3.4"})
    assert r.status_code == 429, r.text


def test_window_expires(make_client, monkeypatch):
    c = make_client()
    import app.main as main_mod

    t = [1000.0]
    monkeypatch.setattr(main_mod.time, "monotonic", lambda: t[0])
    body = {"email": "nobody@example.com", "password": "wrong-pass"}
    for _ in range(10):
        c.post("/api/auth/login", json=body)
    assert c.post("/api/auth/login", json=body).status_code == 429
    t[0] += 61
    assert c.post("/api/auth/login", json=body).status_code == 401
