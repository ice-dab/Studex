"""W7-02 regression: TOCTOU race on attach must return 409, never 500.

The old check-then-insert could race under multi-worker Postgres/SQLite:
both requests pass the SELECT dup-check, both INSERT, the loser crashed
with IntegrityError -> 500. Fix: insert-first + IntegrityError -> 409.

Deterministic reproduction: the duplicate row is inserted via a separate
session before the request (and, for the forced-race variant, the request's
own commit is what hits uq_documents_file_project). Plus a real two-thread
parallel double-attach.
"""
from __future__ import annotations

import threading

import pytest
from fastapi.testclient import TestClient

MOCK_EMAIL = "w7race@example.com"
MOCK_PASSWORD = "password123"

ALPHA = "The telescope aperture is 3.5 meters wide.\n"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "extractive")
    import importlib

    import app.db as db_mod
    importlib.reload(db_mod)
    import app.deps as deps_mod
    importlib.reload(deps_mod)
    import app.workspace as ws_mod
    importlib.reload(ws_mod)
    import app.pdfstudio as pdf_mod
    importlib.reload(pdf_mod)
    import app.chatpdf as chat_mod
    importlib.reload(chat_mod)
    import app.media as media_mod
    importlib.reload(media_mod)
    import app.matrix as matrix_mod
    importlib.reload(matrix_mod)
    import app.research_assistant as ra_mod
    importlib.reload(ra_mod)
    import app.advisor as adv_mod
    importlib.reload(adv_mod)
    import app.projects as proj_mod
    importlib.reload(proj_mod)
    import app.main as main_mod
    importlib.reload(main_mod)
    with TestClient(main_mod.app) as c:
        yield c


def signup(client, email=MOCK_EMAIL) -> dict:
    r = client.post("/api/auth/signup", json={"email": email, "password": MOCK_PASSWORD, "name": "W7R"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def upload(client, h, data: bytes, name: str) -> str:
    r = client.post("/api/files/upload", files={"file": (name, data, "application/octet-stream")}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["file_id"]


def make_ws(client, h) -> str:
    # W20: auto-create dihapus — buat eksplisit.
    r = client.post("/api/workspaces", json={"name": "My Workspace"}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def make_proj(client, h, wid: str) -> str:
    r = client.post(f"/api/workspaces/{wid}/projects", json={"name": "Race"}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_attach_duplicate_row_returns_409_not_500(client):
    """Pre-existing duplicate row: INSERT must surface as 409, not 500."""
    h = signup(client)
    wid = make_ws(client, h)
    pid = make_proj(client, h, wid)
    fid = upload(client, h, ALPHA.encode(), "alpha.txt")

    from app.db import Document, SessionLocal

    race_db = SessionLocal()
    try:
        race_db.add(Document(file_id=fid, project_id=pid))
        race_db.commit()
    finally:
        race_db.close()

    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/documents",
                    json={"file_id": fid}, headers=h)
    assert r.status_code == 409, r.text
    assert r.json()["detail"] == "File already attached to this project"


def test_attach_forced_race_commit_path_409(client, monkeypatch):
    """Force the exact TOCTOU interleaving: request starts with NO duplicate
    visible, another worker commits the same link mid-request, then this
    request's commit hits uq_documents_file_project. Old code (pre-check
    SELECT) would pass the check and crash 500 here; fixed code catches the
    IntegrityError at commit -> 409."""
    h = signup(client)
    wid = make_ws(client, h)
    pid = make_proj(client, h, wid)
    fid = upload(client, h, ALPHA.encode(), "alpha.txt")

    import app.projects as p
    from app.db import Document

    from sqlalchemy import insert as sa_insert

    orig_add = p.Document

    class _SneakyCommit:
        """Wrap the route's session: on first commit of a Document insert,
        a concurrent worker inserts + commits the same link first."""

        def __init__(self, real):
            self._real = real
            self._armed = True

        def __getattr__(self, name):
            return getattr(self._real, name)

        def add(self, obj):
            if self._armed and isinstance(obj, orig_add):
                self._armed = False
                other = orig_sl()  # real session, not the monkeypatched one
                try:
                    other.execute(sa_insert(orig_add).values(
                        file_id=obj.file_id, project_id=obj.project_id))
                    other.commit()
                finally:
                    other.close()
            return self._real.add(obj)

    orig_sl = p.SessionLocal

    def _racing_local():
        return _SneakyCommit(orig_sl())

    monkeypatch.setattr(p, "SessionLocal", _racing_local)

    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/documents",
                    json={"file_id": fid}, headers=h)
    assert r.status_code == 409, r.text
    assert r.json()["detail"] == "File already attached to this project"
    # exactly one link row survives
    db = orig_sl()
    try:
        from sqlalchemy import select
        rows = db.scalars(select(Document).where(
            Document.file_id == fid, Document.project_id == pid)).all()
        assert len(rows) == 1
    finally:
        db.close()


def test_attach_two_threads_parallel_one_201_one_409(client):
    """True concurrent double-attach: exactly one 201, one 409, never 500."""
    h = signup(client, email="w7race2@example.com")
    wid = make_ws(client, h)
    pid = make_proj(client, h, wid)
    fid = upload(client, h, ALPHA.encode(), "alpha.txt")

    url = f"/api/workspaces/{wid}/projects/{pid}/documents"
    results = []
    lock = threading.Barrier(2)

    def hit():
        lock.wait()
        results.append(client.post(url, json={"file_id": fid}, headers=h).status_code)

    t1 = threading.Thread(target=hit)
    t2 = threading.Thread(target=hit)
    t1.start(); t2.start(); t1.join(); t2.join()
    assert sorted(results) == [201, 409], results
