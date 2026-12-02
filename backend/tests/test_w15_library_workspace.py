"""W15: Library per-workspace (workspace_papers link) + regression of user-level library."""
from __future__ import annotations

import importlib

import pytest
from fastapi.testclient import TestClient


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
    for m in ("deps", "workspace", "research_assistant", "advisor", "projects",
              "paper_ai", "synthesis", "pdfstudio", "library", "main"):
        importlib.reload(importlib.import_module(f"app.{m}"))
    import app.main as main_mod
    with TestClient(main_mod.app) as c:
        yield c


def _user(client, email):
    r = client.post("/api/auth/signup", json={"email": email, "password": "password123"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _ws(client, h, name="WS"):
    return client.post("/api/workspaces", json={"name": name}, headers=h).json()["id"]


def _paper(client, h, title="P1"):
    wid = _ws(client, h, "tmp")
    pid = client.post(f"/api/workspaces/{wid}/projects", json={"name": "c"}, headers=h).json()["id"]
    r = client.post(f"/api/projects/{pid}/documents/from-paper",
                    json={"title": title, "text": "abstract text"}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["file_id"]


def test_attach_list_delete(client):
    h = _user(client, "a@x.com")
    wid, fid = _ws(client, h), _paper(client, h)
    r = client.post(f"/api/workspaces/{wid}/papers", json={"file_id": fid}, headers=h)
    assert r.status_code == 201 and r.json()["already_attached"] is False
    r = client.get(f"/api/workspaces/{wid}/papers", headers=h)
    assert [f["id"] for f in r.json()["files"]] == [fid]
    r = client.delete(f"/api/workspaces/{wid}/papers/{fid}", headers=h)
    assert r.status_code == 200
    assert client.get(f"/api/workspaces/{wid}/papers", headers=h).json()["files"] == []
    assert client.delete(f"/api/workspaces/{wid}/papers/{fid}", headers=h).status_code == 404
    # file itself survives in user-level library
    assert fid in [f["id"] for f in client.get("/api/files", headers=h).json()["files"]]


def test_attach_idempotent(client):
    h = _user(client, "a@x.com")
    wid, fid = _ws(client, h), _paper(client, h)
    client.post(f"/api/workspaces/{wid}/papers", json={"file_id": fid}, headers=h)
    r = client.post(f"/api/workspaces/{wid}/papers", json={"file_id": fid}, headers=h)
    assert r.status_code == 200 and r.json()["already_attached"] is True
    assert len(client.get(f"/api/workspaces/{wid}/papers", headers=h).json()["files"]) == 1


def test_attach_validation_and_unknown(client):
    h = _user(client, "a@x.com")
    wid = _ws(client, h)
    assert client.post(f"/api/workspaces/{wid}/papers", json={"file_id": ""}, headers=h).status_code == 422
    assert client.post(f"/api/workspaces/{wid}/papers", json={}, headers=h).status_code == 422
    assert client.post(f"/api/workspaces/{wid}/papers", json={"file_id": "nope"}, headers=h).status_code == 404
    assert client.get("/api/files?workspace_id=", headers=h).status_code == 422


def test_unauthenticated(client):
    assert client.get("/api/workspaces/x/papers").status_code == 401
    assert client.get("/api/library").status_code == 401


def test_cross_user_isolation(client):
    a, b = _user(client, "a@x.com"), _user(client, "b@x.com")
    wa, fa = _ws(client, a), _paper(client, a)
    wb, fb = _ws(client, b), _paper(client, b, "B")
    client.post(f"/api/workspaces/{wa}/papers", json={"file_id": fa}, headers=a)
    # B -> A's workspace
    assert client.get(f"/api/workspaces/{wa}/papers", headers=b).status_code == 404
    assert client.post(f"/api/workspaces/{wa}/papers", json={"file_id": fb}, headers=b).status_code == 404
    assert client.delete(f"/api/workspaces/{wa}/papers/{fa}", headers=b).status_code == 404
    assert client.get(f"/api/files?workspace_id={wa}", headers=b).status_code == 404
    # B attaching A's file to B's own workspace
    assert client.post(f"/api/workspaces/{wb}/papers", json={"file_id": fa}, headers=b).status_code == 404
    assert client.get(f"/api/workspaces/{wb}/papers", headers=b).json()["files"] == []
    # A's link untouched
    assert len(client.get(f"/api/workspaces/{wa}/papers", headers=a).json()["files"]) == 1


def test_library_filter_and_regression(client):
    h = _user(client, "a@x.com")
    w1, w2 = _ws(client, h, "one"), _ws(client, h, "two")
    f1, f2 = _paper(client, h, "P1"), _paper(client, h, "P2")
    client.post(f"/api/workspaces/{w1}/papers", json={"file_id": f1}, headers=h)
    client.post(f"/api/workspaces/{w2}/papers", json={"file_id": f2}, headers=h)
    allf = {f["id"] for f in client.get("/api/files", headers=h).json()["files"]}
    assert {f1, f2} <= allf  # no filter = old user-level behaviour
    assert {f["id"] for f in client.get("/api/library", headers=h).json()["files"]} == allf
    assert [f["id"] for f in client.get(f"/api/files?workspace_id={w1}", headers=h).json()["files"]] == [f1]
    assert [f["id"] for f in client.get(f"/api/library?workspace_id={w2}", headers=h).json()["files"]] == [f2]
    assert client.get("/api/files?workspace_id=doesnotexist", headers=h).status_code == 404
