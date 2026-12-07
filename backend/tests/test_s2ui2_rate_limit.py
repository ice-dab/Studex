# RUN_ID=s2ui2-20261207-owl
# RUN_ID=70771b12-a7b5-4420-b8ce-16bc059df1ee
"""s2ui2 TICKET-HIGH: ask_project_only kini rate-checked.

/api/projects/{pid}/ask (autopilot_sources.ask_project_only) membuka egress
baru di jalur project-kosong (_route_intent_llm, literature_search limit=25,
ask_general) tanpa ask_rate_check — sedangkan rute sejenis di projects.py
sudah semua rate-checked. Fix: ask_rate_check(user.id) sebelum
_do_ask_project (pola projects.py:1461).

Test: project kosong + 20x ask -> panggilan ke-21 harus 429 + Retry-After.
Pola monkeypatch window mengikuti test_m8b3_appsec_fix.py::test_f4_
workspace_ask_rate_limited (perbesar window, bukan freeze clock).
"""
from __future__ import annotations

import importlib

import pytest
from fastapi.testclient import TestClient

MOCK_PASSWORD = "password123"
RELOAD_MODULES = ("deps", "workspace", "research", "research_assistant",
                  "advisor", "projects", "paper_ai", "synthesis", "pdfstudio",
                  "library", "me", "chatpdf", "media", "matrix",
                  "autopilot_sources", "main")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("STUDX_AUTOPILOT_DISABLED", "1")
    monkeypatch.setenv("STUDX_STT_DISABLED", "1")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "extractive")
    monkeypatch.delenv("ILMU_API_KEY", raising=False)
    import app.db as db_mod
    importlib.reload(db_mod)
    db_mod.init_db()
    for m in RELOAD_MODULES:
        importlib.reload(importlib.import_module(f"app.{m}"))
    import app.main as main_mod
    with TestClient(main_mod.app) as c:
        yield c


def signup(client, email: str) -> dict:
    r = client.post("/api/auth/signup", json={"email": email, "password": MOCK_PASSWORD})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _mk_project(client, h) -> tuple[str, str]:
    r = client.post("/api/workspaces", headers=h, json={"name": "W"})
    assert r.status_code in (200, 201), r.text
    wid = r.json()["id"]
    r = client.post(f"/api/workspaces/{wid}/projects", headers=h, json={"name": "P"})
    assert r.status_code in (200, 201), r.text
    return wid, r.json()["id"]


def test_empty_project_ask_rate_limited(client, monkeypatch):
    """20 ask di project kosong OK, ke-21 -> 429 + Retry-After >= 1."""
    # perbesar window (pola test_m8b3 f4d): window nyata 60s bisa kedaluwarsa
    # saat 20 request TestClient lambat; bukan freeze clock (worker lain pakai
    # time.monotonic, freeze = hang).
    import app.rate_limit as rl
    monkeypatch.setattr(rl, "ASK_RATE_WINDOW", 600.0)

    h = signup(client, "s2ui2-rl@example.com")
    wid, pid = _mk_project(client, h)
    codes = [client.post(f"/api/projects/{pid}/ask", headers=h,
                         json={"question": f"halo {i}"}).status_code
             for i in range(20)]
    assert all(c == 200 for c in codes), codes
    r = client.post(f"/api/projects/{pid}/ask", headers=h,
                    json={"question": "over"})
    assert r.status_code == 429, r.text
    assert int(r.headers["Retry-After"]) >= 1


def test_empty_project_ask_rate_limit_per_user(client, monkeypatch):
    """User lain tidak terkena limit user pertama (isolasi per user.id)."""
    import app.rate_limit as rl
    monkeypatch.setattr(rl, "ASK_RATE_WINDOW", 600.0)

    h1 = signup(client, "s2ui2-rl-a@example.com")
    h2 = signup(client, "s2ui2-rl-b@example.com")
    wid1, pid1 = _mk_project(client, h1)
    wid2, pid2 = _mk_project(client, h2)
    for _ in range(20):
        assert client.post(f"/api/projects/{pid1}/ask", headers=h1,
                           json={"question": "halo"}).status_code == 200
    assert client.post(f"/api/projects/{pid1}/ask", headers=h1,
                       json={"question": "over"}).status_code == 429
    # user 2 masih bebas
    r = client.post(f"/api/projects/{pid2}/ask", headers=h2,
                    json={"question": "halo"})
    assert r.status_code == 200, r.text
