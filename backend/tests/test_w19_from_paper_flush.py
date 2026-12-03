"""W19 BE butir 2 (C): ForeignKeyViolation projects.py:611 di Postgres.

Red-Green di SQLITE: bug asli (add parent + child dalam satu flush tanpa
relationship) tidak terlihat di SQLite karena SQLite tidak menegakkan FK
secara default; uji sqlite di sini hanya memastikan perilaku tetap benar.
Bukti RED di POSTGRES lokal (run terpisah, lihat backend-report.md):
  tanpa db.flush(): ForeignKeyViolation documents_file_id_fkey (22 tes gagal)
  dengan db.flush(): 288 passed.

Uji di sini (sqlite): from-paper tetap 201 + Document row ada (regresi fix
tidak merusak jalur sqlite), dan verifikasi bahwa URUTAN INSERT benar lewat
event listener: WorkspaceFile harus di-INSERT sebelum Document.
"""
from __future__ import annotations

import importlib
import time
from contextlib import ExitStack

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path, monkeypatch):
    stack = ExitStack()
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    import app.db as db_mod
    importlib.reload(db_mod)
    for m in ("deps", "workspace", "projects", "main"):
        importlib.reload(importlib.import_module(f"app.{m}"))
    import app.main as main_mod
    return stack.enter_context(TestClient(main_mod.app))


def test_from_paper_inserts_parent_before_child(client):
    """Regression W19-C: parent WorkspaceFile INSERT harus terjadi SEBELUM
    Document (urutan flush eksplisit) — invarian yang ditegakkan Postgres."""
    r = client.post("/api/auth/signup", json={"email": "a@w19c.com",
                                              "password": "password123"})
    assert r.status_code == 201, r.text
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    wid = client.post("/api/workspaces", json={"name": "W"}, headers=h).json()["id"]
    pid = client.post(f"/api/workspaces/{wid}/projects", json={"name": "P"},
                      headers=h).json()["id"]

    import app.db as db_mod

    order: list[str] = []

    from sqlalchemy import event

    def _before_cursor(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().upper().startswith("INSERT INTO WORKSPACE_FILES"):
            order.append("workspace_files")
        elif statement.lstrip().upper().startswith("INSERT INTO DOCUMENTS"):
            order.append("documents")

    event.listen(db_mod.engine, "before_cursor_execute", _before_cursor)
    try:
        r = client.post(f"/api/projects/{pid}/documents/from-paper",
                        json={"title": "T", "text": "abstract"}, headers=h)
        assert r.status_code == 201, r.text
    finally:
        event.remove(db_mod.engine, "before_cursor_execute", _before_cursor)

    assert "workspace_files" in order and "documents" in order
    assert order.index("workspace_files") < order.index("documents"), (
        "Document inserted before WorkspaceFile -> ForeignKeyViolation di "
        "Postgres (lihat .lead/w19/pg-report.md)")
    # Document row actually linked
    db = db_mod.SessionLocal()
    try:
        link = db.query(db_mod.Document).filter(
            db_mod.Document.project_id == pid).one()
        assert link.file_id == r.json()["file_id"]
    finally:
        db.close()
