"""W19 BE butir 1: ProjectSource tidak duplikat saat tahap search diulang.

Kunci stabil = DOI (paper_id tidak ada di model ProjectSource; DOI adalah
identitas sumber lintas-run). Unique index parsial (project_id, doi) WHERE
doi IS NOT NULL + cek-sebelum-insert di _stage_search; migrasi aditif
idempoten untuk DB lama (dedupe baris lama: simpan tertua, lalu index).
"""
from __future__ import annotations

import importlib
import time
from contextlib import ExitStack

import pytest
from fastapi.testclient import TestClient

RELOAD_MODULES = ("deps", "workspace", "pdfstudio", "projects",
                  "research", "autopilot_worker", "autopilot_stages",
                  "autopilot_routes", "autopilot_sources", "main")


@pytest.fixture()
def make_client(tmp_path, monkeypatch):
    stack = ExitStack()

    def _make(autopilot: bool = False) -> TestClient:
        monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/d-{time.time_ns()}.db")
        monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
        monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
        monkeypatch.setenv("STUDX_AUTOPILOT_DISABLED", "" if autopilot else "1")
        monkeypatch.delenv("ILMU_API_KEY", raising=False)
        monkeypatch.setenv("STUDEX_TEST_WORKER_FAST", "1")
        import app.db as db_mod
        importlib.reload(db_mod)
        for m in RELOAD_MODULES:
            importlib.reload(importlib.import_module(f"app.{m}"))
        import app.main as main_mod
        return stack.enter_context(TestClient(main_mod.app))

    yield _make
    stack.close()


def _signup(c, email):
    r = c.post("/api/auth/signup", json={"email": email, "password": "password123"})
    assert r.status_code == 201, r.text
    return r.json()["token"]


def _make_ws_proj(c, token):
    r = c.post("/api/workspaces", json={
        "name": "Thesis", "description": "ml education", "level": "undergraduate",
        "field_of_study": "CS"}, headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201, r.text
    wid = r.json()["id"]
    r = c.post(f"/api/workspaces/{wid}/projects", json={"name": "BAB 1"},
               headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _patch_network(monkeypatch):
    import app.models as models_mod

    papers = [
        models_mod.Paper(id="p1", title="Real paper on ML", authors=["A. Author"],
                         year=2021, citation_count=100, doi="10.1000/real",
                         journal="Journal of Real", source="openalex"),
        models_mod.Paper(id="p2", title="No-doi paper", authors=["C. Author"],
                         year=2020, citation_count=10, doi=None,
                         journal="Journal of X", source="openalex"),
    ]

    async def fake_fetch(profile, limit=20):
        return {"query": "ml", "papers": papers, "sources_used": ["openalex"],
                "errors": [], "duplicates_removed": 0}

    import app.sources as sources_mod
    monkeypatch.setattr(sources_mod, "guided_fetch", fake_fetch)


def _make_run(db_mod, pid: str) -> str:
    db = db_mod.SessionLocal()
    try:
        db_mod.init_db()
        run = db_mod.AutopilotRun(project_id=pid, workspace_id="ws", user_id="u",
                                  status="queued",
                                  brief_snapshot={"topic": "t", "level": "x",
                                                  "language": "en"})
        db.add(run)
        db.commit()
        return run.id
    finally:
        db.close()


def _count_sources(db_mod, pid: str) -> int:
    db = db_mod.SessionLocal()
    try:
        return db.query(db_mod.ProjectSource).filter(
            db_mod.ProjectSource.project_id == pid).count()
    finally:
        db.close()


def test_search_rerun_no_duplicate_rows(make_client, monkeypatch):
    """Re-run tahap search 3x: jumlah ProjectSource tetap 2 (bukan 6)."""
    import asyncio
    import app.db as db_mod
    import app.autopilot_stages as stages_mod

    c = make_client()
    _patch_network(monkeypatch)
    token = _signup(c, "d1@w19.com")
    pid = _make_ws_proj(c, token)

    db = db_mod.SessionLocal()
    try:
        ws = db.query(db_mod.Workspace).first()
        run = db_mod.AutopilotRun(
            project_id=pid, workspace_id=ws.id, user_id=ws.user_id,
            status="running", brief_snapshot={"topic": "t", "level": "x",
                                              "language": "en"})
        db.add(run)
        db.commit()
        run_id = run.id
    finally:
        db.close()

    for _ in range(3):
        res = asyncio.run(stages_mod._stage_search(run_id))
        assert res["selected"] == 2, res

    assert _count_sources(db_mod, pid) == 2, "search re-run must not add rows"


def test_search_rerun_across_runs_same_project(make_client, monkeypatch):
    """Dua run berbeda pada project yang sama tidak menduplikat sumber."""
    import asyncio
    import app.db as db_mod
    import app.autopilot_stages as stages_mod

    c = make_client()
    _patch_network(monkeypatch)
    token = _signup(c, "d2@w19.com")
    pid = _make_ws_proj(c, token)

    db = db_mod.SessionLocal()
    try:
        ws = db.query(db_mod.Workspace).first()
        for _ in range(2):
            run = db_mod.AutopilotRun(
                project_id=pid, workspace_id=ws.id, user_id=ws.user_id,
                status="running", brief_snapshot={"topic": "t", "level": "x",
                                                  "language": "en"})
            db.add(run)
            db.commit()
            asyncio.run(stages_mod._stage_search(run.id))
    finally:
        db.close()

    assert _count_sources(db_mod, pid) == 2


def test_migration_dedupes_old_rows_and_is_idempotent(make_client):
    """DB lama dengan duplikat: init_db mendedupe (simpan baris tertua),
    membuat unique index, dan idempoten saat dijalankan 2x."""
    import app.db as db_mod

    c = make_client()
    token = _signup(c, "d3@w19.com")
    pid = _make_ws_proj(c, token)

    db = db_mod.SessionLocal()
    try:
        # simulate pre-W19 duplicates: drop the guard index, insert dup rows
        with db_mod.engine.begin() as conn:
            conn.exec_driver_sql("DROP INDEX IF EXISTS uq_project_sources_project_doi")
        import datetime as dt

        old = dt.datetime(2020, 1, 1, tzinfo=dt.timezone.utc)
        db.add(db_mod.ProjectSource(project_id=pid, run_id=None, origin="openalex",
                                    title="Real paper on ML", doi="10.1000/real",
                                    credibility=80, created_at=old))
        db.add(db_mod.ProjectSource(project_id=pid, run_id=None, origin="openalex",
                                    title="Real paper on ML", doi="10.1000/real",
                                    credibility=80))
        db.commit()
    finally:
        db.close()

    db_mod.init_db()  # dedupe + recreate index
    db_mod.init_db()  # idempotent second run

    db = db_mod.SessionLocal()
    try:
        n = db.query(db_mod.ProjectSource).filter(
            db_mod.ProjectSource.project_id == pid).count()
        assert n == 1, n
        kept = db.query(db_mod.ProjectSource).filter(
            db_mod.ProjectSource.project_id == pid).one()
        assert kept.created_at.year == 2020  # oldest row kept
        # inserting a dup now violates the unique index
        from sqlalchemy.exc import IntegrityError

        db.add(db_mod.ProjectSource(project_id=pid, origin="openalex",
                                    title="dup", doi="10.1000/real", credibility=1))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
    finally:
        db.close()
