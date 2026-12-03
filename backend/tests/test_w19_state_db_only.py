"""W19 butir B: semua state run/run_event/draft_version/artifact di DB,
tanpa disk lokal (selain DB itu sendiri); restart-recovery diuji.

- test_no_local_state_files: setelah run completed, direktori workspace
  TIDAK berisi file state run (hanya file upload user bila ada); semua
  run/run_event/draft_version/artifact = baris DB.
- test_running_without_worker_interrupted_on_startup: run 'running'
  tanpa worker -> worker baru saat startup menandai interrupted
  (notice 'run interrupted') lalu resume dan selesai.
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
    _db_url = ""

    def _make(autopilot: bool = True, same_db: bool = False) -> TestClient:
        nonlocal _db_url
        if not same_db or not _db_url:
            _db_url = f"sqlite:///{tmp_path}/b-{time.time_ns()}.db"
        monkeypatch.setenv("DATABASE_URL", _db_url)
        monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
        monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
        monkeypatch.setenv("STUDX_AUTOPILOT_DISABLED", "" if autopilot else "1")
        monkeypatch.setenv("STUDEX_TEST_WORKER_FAST", "1")
        monkeypatch.delenv("ILMU_API_KEY", raising=False)
        import app.db as db_mod
        importlib.reload(db_mod)
        for m in RELOAD_MODULES:
            importlib.reload(importlib.import_module(f"app.{m}"))
        import app.main as main_mod
        return stack.enter_context(TestClient(main_mod.app))

    yield _make
    stack.close()


def _signup(c, email):
    r = c.post("/api/auth/signup", json={"email": email,
                                         "password": "password123"})
    assert r.status_code == 201, r.text
    return r.json()["token"]


def _ws_proj(c, token):
    r = c.post("/api/workspaces", json={
        "name": "T", "type": "research_paper", "description": "ml",
        "level": "undergraduate", "field_of_study": "CS"},
        headers={"Authorization": f"Bearer {token}"})
    wid = r.json()["id"]
    r = c.post(f"/api/workspaces/{wid}/projects", json={"name": "B"},
               headers={"Authorization": f"Bearer {token}"})
    return r.json()["id"]


def _patch_network(monkeypatch):
    import app.autopilot_stages as stages_mod
    import app.models as models_mod
    import app.sources as sources_mod

    papers = [models_mod.Paper(id="p1", title="Real", authors=["A"],
                               year=2021, citation_count=1,
                               doi="10.1000/real", journal="J",
                               source="openalex")]

    async def fake_fetch(profile, limit=20):
        return {"query": "ml", "papers": papers,
                "sources_used": ["openalex"], "errors": [],
                "duplicates_removed": 0}

    monkeypatch.setattr(sources_mod, "guided_fetch", fake_fetch)

    async def fake_verify(doi: str):
        return ({"status": "verified", "title": "Real"}
                if doi == "10.1000/real" else {"status": "missing",
                                               "title": None})

    monkeypatch.setattr(stages_mod, "_verify_doi", fake_verify)


def _start(c, token, pid):
    r = c.post(f"/api/projects/{pid}/autopilot/runs", headers={
        "Authorization": f"Bearer {token}", "Idempotency-Key": "bk"})
    assert r.status_code == 202, r.text
    return r.json()["runId"]


def _wait(c, token, run_id, timeout=30):
    deadline = time.time() + timeout
    r = None
    while time.time() < deadline:
        r = c.get(f"/api/runs/{run_id}",
                  headers={"Authorization": f"Bearer {token}"})
        if r.json()["status"] in ("completed", "failed", "stopped"):
            return r.json()
        time.sleep(0.05)
    raise AssertionError(f"run not finished: {r.json()}")


def test_no_local_state_files(tmp_path, make_client, monkeypatch):
    """Semua state run di DB; TIDAK ada file state run di disk lokal."""
    _patch_network(monkeypatch)
    c = make_client()
    token = _signup(c, "b1@w19.com")
    pid = _ws_proj(c, token)
    run_id = _start(c, token, pid)
    final = _wait(c, token, run_id)
    assert final["status"] == "completed"

    import app.db as db_mod

    db = db_mod.SessionLocal()
    try:
        run = db.get(db_mod.AutopilotRun, run_id)
        assert run is not None and run.state  # state JSON kolom DB
        n_events = db.query(db_mod.RunEvent).filter(
            db_mod.RunEvent.run_id == run_id).count()
        n_versions = db.query(db_mod.DraftVersion).filter(
            db_mod.DraftVersion.project_id == pid).count()
        n_artifacts = db.query(db_mod.Artifact).filter(
            db_mod.Artifact.run_id == run_id).count()
        assert n_events >= 8 and n_versions >= 2 and n_artifacts >= 4
    finally:
        db.close()

    # workspace dir: TIDAK ada file state run (run/events/artifacts semuanya
    # di DB — LargeBinary Artifact.content, bukan file)
    import os

    ws_dir = tmp_path / "workspace"
    found = []
    for root, _dirs, files in os.walk(ws_dir):
        for f in files:
            found.append(os.path.join(root, f))
    for f in found:
        low = f.lower()
        assert "run" not in low and "event" not in low, f
        assert "artifact" not in low and "draft" not in low, f


def test_running_without_worker_interrupted_on_startup(
        tmp_path, make_client, monkeypatch):
    """Run 'running' tanpa worker (proses mati) -> startup worker baru
    menandai interrupted (notice) dan resume dari state DB sampai selesai."""
    _patch_network(monkeypatch)
    c = make_client(autopilot=False)  # tanpa worker: run tetap queued
    token = _signup(c, "b2@w19.com")
    pid = _ws_proj(c, token)
    run_id = _start(c, token, pid)

    # simulasi: proses lama mati saat run berjalan (status running,
    # 3 tahap selesai di state DB)
    import app.db as db_mod

    db = db_mod.SessionLocal()
    try:
        row = db.get(db_mod.AutopilotRun, run_id)
        row.status = "running"
        row.state = {"completed_stages": ["plan", "search", "read"],
                     "stage_results": {}, "stage_completed_at": {}}
        db.commit()
    finally:
        db.close()

    # proses baru: startup worker mengubah run 'running' tanpa pemilik ->
    # re-queue + notice interrupted, lalu resume
    c2 = make_client(autopilot=True, same_db=True)
    _patch_network(monkeypatch)  # re-apply (reload menghapus patch)
    final = _wait(c2, token, run_id)
    assert final["status"] == "completed"
    assert final["stages_completed"] == 8

    out, cursor = [], 0
    while True:
        r = c2.get(f"/api/runs/{run_id}/events?after={cursor}",
                   headers={"Authorization": f"Bearer {token}"}).json()
        out.extend(r["events"])
        cursor = r["nextCursor"]
        if r["done"]:
            break
    notices = [e["payload"].get("message", "") for e in out
               if e["type"] == "notice"]
    assert any("interrupted" in m for m in notices)
    starts = [e["stage"] for e in out if e["type"] == "stage_started"]
    assert "plan" not in starts and "search" not in starts  # resume, bukan restart
