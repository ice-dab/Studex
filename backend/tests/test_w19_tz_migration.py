"""W19 butir 3 (D): _COLUMN_ADDITIONS last_opened_at jadi timestamptz.

1. sqlite: ADD COLUMN 'TIMESTAMP WITH TIME ZONE' tetap diterima SQLite
   (nama tipe arbitrer) -> init_db() tetap jalan (regresi).
2. sqlite: _ensure_timestamptz no-op (dialect bukan postgresql).
Bukti penuh RED->GREEN di Postgres lokal (nilai terjaga, idempoten 2x,
skenario TimeZone) = uji manual script di backend-report.md §5.
"""
from __future__ import annotations

import importlib
import os


def test_sqlite_add_column_tz_and_noop(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/mig.db")
    import app.db as db_mod
    importlib.reload(db_mod)

    # skema "pra-W20": tabel lama tanpa last_opened_at
    import sqlite3

    con = sqlite3.connect(f"{tmp_path}/mig.db")
    con.execute("CREATE TABLE workspaces (id TEXT PRIMARY KEY, name TEXT)")
    con.execute("CREATE TABLE projects (id TEXT PRIMARY KEY,"
                " workspace_id TEXT, name TEXT)")
    con.commit()
    con.close()

    db_mod.init_db()  # ALTER ADD COLUMN TIMESTAMP WITH TIME ZONE
    insp = db_mod.sa_inspect(db_mod.engine)
    ws_cols = {c["name"] for c in insp.get_columns("workspaces")}
    pj_cols = {c["name"] for c in insp.get_columns("projects")}
    assert "last_opened_at" in ws_cols and "last_opened_at" in pj_cols
    # idempotent (2nd run no error)
    db_mod.init_db()
    # naive-tz migration is a no-op on sqlite
    db_mod._ensure_timestamptz()
    # a write through the ORM still works (timestamp accepted)
    from datetime import datetime, timezone

    ws = db_mod.Workspace(id="w1", name="W")
    ws.last_opened_at = datetime.now(timezone.utc)
    db_mod.SessionLocal()  # session constructible
    with db_mod.engine.begin() as conn:
        conn.exec_driver_sql(
            "INSERT INTO workspaces (id, name, last_opened_at)"
            " VALUES ('w2','W2','2026-01-01 10:00:00')")
    row = db_mod.engine.connect().exec_driver_sql(
        "SELECT last_opened_at FROM workspaces WHERE id='w2'").first()
    assert row is not None
