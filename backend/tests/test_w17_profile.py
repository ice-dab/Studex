"""W17: profil pengguna, avatar, onboarding, build_personal_context."""
from __future__ import annotations

import importlib
from datetime import date

import pytest
from fastapi.testclient import TestClient

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
WEBP = b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 64


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("WORKSPACE_DELEG_LOG_DIR", str(tmp_path / "log"))
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "extractive")
    monkeypatch.delenv("ILMU_API_KEY", raising=False)
    import app.db as db_mod
    importlib.reload(db_mod)
    for m in ("deps", "workspace", "me", "research_assistant", "advisor", "projects",
              "paper_ai", "synthesis", "pdfstudio", "library", "main"):
        importlib.reload(importlib.import_module(f"app.{m}"))
    import app.main as main_mod
    with TestClient(main_mod.app) as c:
        c.avatar_dir = tmp_path / "workspace" / "_avatars"
        yield c


def _user(client, email):
    r = client.post("/api/auth/signup", json={"email": email, "password": "password123"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _up(client, h, data, ctype="image/png", name="a.png"):
    return client.post("/api/me/avatar", files={"file": (name, data, ctype)}, headers=h)


def test_auth_required(client):
    for m, p in (("get", "/api/me/profile"), ("patch", "/api/me/profile"),
                 ("post", "/api/me/avatar"), ("get", "/api/me/avatar"),
                 ("delete", "/api/me/avatar"), ("get", "/api/me/onboarding"),
                 ("post", "/api/me/onboarding")):
        assert getattr(client, m)(p).status_code == 401, (m, p)


def test_profile_defaults_and_no_avatar_404(client):
    h = _user(client, "a@x.com")
    p = client.get("/api/me/profile", headers=h).json()
    assert p["display_name"] is None and p["age"] is None and p["has_avatar"] is False
    assert p["onboarding_done"] is False
    assert client.get("/api/me/avatar", headers=h).status_code == 404


def test_patch_partial_and_validation(client):
    h = _user(client, "a@x.com")
    r = client.patch("/api/me/profile", json={"display_name": "  Ani ", "field_of_study": "IT"}, headers=h)
    assert r.status_code == 200 and r.json()["display_name"] == "Ani"
    r = client.patch("/api/me/profile", json={"education_level": "S1"}, headers=h).json()
    assert r["display_name"] == "Ani" and r["field_of_study"] == "IT" and r["education_level"] == "S1"
    r = client.patch("/api/me/profile", json={"birth_date": "2000-01-01"}, headers=h).json()
    assert r["age"] == date.today().year - 2000 - ((date.today().month, date.today().day) < (1, 1))
    assert "birth" not in str(r).replace("birth_date", "")  # tidak ada kolom umur tersimpan lain
    assert client.patch("/api/me/profile", json={"display_name": "x" * 61}, headers=h).status_code == 422
    assert client.patch("/api/me/profile", json={"field_of_study": "x" * 81}, headers=h).status_code == 422
    assert client.patch("/api/me/profile", json={"birth_date": "2999-01-01"}, headers=h).status_code == 422
    assert client.patch("/api/me/profile", json={"email": "z@z.com"}, headers=h).status_code == 422
    r = client.patch("/api/me/profile", json={"display_name": None}, headers=h).json()
    assert r["display_name"] is None and r["field_of_study"] == "IT"


def test_avatar_upload_replace_delete(client):
    h = _user(client, "a@x.com")
    r = _up(client, h, PNG)
    assert r.status_code == 200 and r.json()["has_avatar"] is True
    files = list(client.avatar_dir.iterdir())
    assert len(files) == 1 and files[0].suffix == ".png" and files[0].stem != "a"
    g = client.get("/api/me/avatar", headers=h)
    assert g.status_code == 200 and g.headers["content-type"] == "image/png" and g.content == PNG
    # ganti -> file lama dihapus
    assert _up(client, h, JPG, "image/jpeg", "b.jpg").status_code == 200
    files = list(client.avatar_dir.iterdir())
    assert len(files) == 1 and files[0].suffix == ".jpg"
    assert _up(client, h, WEBP, "image/webp", "c.webp").status_code == 200
    assert client.delete("/api/me/avatar", headers=h).json()["has_avatar"] is False
    assert list(client.avatar_dir.iterdir()) == []
    assert client.get("/api/me/avatar", headers=h).status_code == 404
    assert client.delete("/api/me/avatar", headers=h).status_code == 200  # idempoten


def test_avatar_reject_oversize(client):
    h = _user(client, "a@x.com")
    r = _up(client, h, PNG + b"\x00" * (2 * 1024 * 1024))
    assert r.status_code == 413
    assert not client.avatar_dir.exists() or list(client.avatar_dir.iterdir()) == []
    assert client.get("/api/me/profile", headers=h).json()["has_avatar"] is False


def test_avatar_reject_fake_mime_and_types(client):
    h = _user(client, "a@x.com")
    # MIME png tapi isi HTML / SVG / GIF / teks
    assert _up(client, h, b"<html><script>alert(1)</script></html>").status_code == 415
    assert _up(client, h, b"<svg xmlns='http://www.w3.org/2000/svg'/>").status_code == 415
    assert _up(client, h, b"<svg/>", "image/svg+xml", "a.svg").status_code == 415
    assert _up(client, h, b"GIF89a" + b"\x00" * 20, "image/gif", "a.gif").status_code == 415
    # isi jpeg, header klaim png -> tolak (mismatch)
    assert _up(client, h, JPG, "image/png").status_code == 415
    # ekstensi .png tapi isi bukan gambar
    assert _up(client, h, b"hello world, not an image", "image/png", "x.png").status_code == 415
    assert client.get("/api/me/profile", headers=h).json()["has_avatar"] is False


def test_isolation_between_users(client):
    ha, hb = _user(client, "a@x.com"), _user(client, "b@x.com")
    _up(client, ha, PNG)
    client.patch("/api/me/profile", json={"display_name": "Alice"}, headers=ha)
    # B tidak melihat milik A
    assert client.get("/api/me/avatar", headers=hb).status_code == 404
    assert client.get("/api/me/profile", headers=hb).json()["display_name"] is None
    # B hapus avatar -> avatar A utuh
    client.delete("/api/me/avatar", headers=hb)
    assert client.get("/api/me/avatar", headers=ha).status_code == 200
    # tidak ada parameter id yang dipercaya
    assert client.get("/api/me/profile?user_id=x", headers=hb).json()["display_name"] is None
    assert client.patch("/api/me/profile", json={"id": "x"}, headers=hb).status_code == 422


def test_onboarding_skip_never_blocks(client):
    h = _user(client, "a@x.com")
    o = client.get("/api/me/onboarding", headers=h).json()
    assert o["done"] is False and o["blocking"] is False
    assert [q["key"] for q in o["questions"]] == [
        "display_name", "avatar", "birth_date", "education_level", "field_of_study"]
    assert all(q["optional"] for q in o["questions"])
    # dashboard tetap bisa diakses sebelum onboarding
    assert client.get("/api/history", headers=h).status_code == 200
    r = client.post("/api/me/onboarding", json={"skipped": [
        "display_name", "avatar", "birth_date", "education_level", "field_of_study"]}, headers=h)
    assert r.status_code == 200 and r.json()["onboarding_done"] is True
    assert client.get("/api/me/onboarding", headers=h).json()["done"] is True
    assert client.get("/api/me/profile", headers=h).json()["display_name"] is None
    assert client.get("/api/history", headers=h).status_code == 200


def test_onboarding_answers_and_errors(client):
    h = _user(client, "a@x.com")
    r = client.post("/api/me/onboarding", json={
        "skipped": ["avatar"],
        "answers": {"display_name": "Budi", "education_level": "SMA", "personalize_ai": True}}, headers=h)
    assert r.status_code == 200
    p = r.json()
    assert p["display_name"] == "Budi" and p["education_level"] == "SMA" and p["personalize_ai"] is True
    assert client.post("/api/me/onboarding", json={"answers": {"password": "x"}}, headers=h).status_code == 422
    assert client.post("/api/me/onboarding", json={"skipped": ["nope"]}, headers=h).status_code == 422
    assert client.post("/api/me/onboarding", json={"answers": {"display_name": "x" * 99}}, headers=h).status_code == 422


def test_build_personal_context(client):
    from app.me import age_of, build_personal_context
    from app.db import User
    u = User(email="e", password_hash="x")
    assert build_personal_context(u) == ""  # tanpa data
    u.display_name, u.field_of_study = "Ani", "Biologi"
    assert build_personal_context(u) == ""  # tanpa opt-in
    u.personalize_ai = True
    u.birth_date = date(2000, 6, 15)
    ctx = build_personal_context(u)
    assert "Ani" in ctx and "Biologi" in ctx and "age:" in ctx
    assert "2000" not in ctx and "06-15" not in ctx  # tanggal lahir mentah tidak bocor
    assert age_of(date(2000, 6, 15), date(2026, 6, 14)) == 25
    assert age_of(date(2000, 6, 15), date(2026, 6, 15)) == 26
    u2 = User(email="e2", password_hash="x", personalize_ai=True)
    assert build_personal_context(u2) == ""  # opt-in tapi kosong


def test_migration_adds_columns_to_old_users_table(tmp_path, monkeypatch):
    import sqlite3
    path = tmp_path / "old.db"
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE users (id VARCHAR(32) PRIMARY KEY, email VARCHAR(255), name VARCHAR(255),"
              " password_hash VARCHAR(512), created_at TIMESTAMP)")
    c.execute("INSERT INTO users VALUES ('u1','a@x.com','n','h','2026-01-01')")
    c.commit(); c.close()
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    import app.db as db_mod
    importlib.reload(db_mod)
    db_mod.init_db(); db_mod.init_db()  # idempoten
    s = db_mod.SessionLocal()
    u = s.get(db_mod.User, "u1")
    assert u.email == "a@x.com" and u.display_name is None and u.onboarding_done is None
    s.close()
