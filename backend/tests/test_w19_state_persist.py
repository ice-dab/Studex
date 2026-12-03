"""W19 BE butir 0 (RED): state JSON run harus persisten untuk mutasi nested.

Membuktikan (a) completed_stages bertambah per tahap dan tersimpan (sesi DB
baru membaca ulang), (b) tahap tidak diulang, (c) retry_stage dan verify
menyimpan state. Tes gagal pada salinan dangkal (shallow copy) karena list
`completed_stages` lama dimutasi in-place: dict baru == dict lama untuk
SQLAlchemy -> UPDATE kolom state dilewati.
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

    def _make(autopilot: bool = True) -> TestClient:
        monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/s-{time.time_ns()}.db")
        monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
        monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
        monkeypatch.setenv("STUDX_AUTOPILOT_DISABLED", "" if autopilot else "1")
        monkeypatch.delenv("ILMU_API_KEY", raising=False)
        monkeypatch.setenv("STUDEX_TEST_WORKER_FAST", "1")  # interval ms, bukan 0.5s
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
        "name": "Thesis", "type": "research_paper", "description": "ml education",
        "level": "undergraduate", "field_of_study": "CS"},
        headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201, r.text
    wid = r.json()["id"]
    r = c.post(f"/api/workspaces/{wid}/projects", json={"name": "BAB 1"},
               headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _patch_network(monkeypatch):
    import app.models as models_mod
    import app.sources as sources_mod

    papers = [
        models_mod.Paper(id="p1", title="Real paper on ML", authors=["A. Author"],
                         year=2021, citation_count=100, doi="10.1000/real",
                         journal="Journal of Real", source="openalex"),
        models_mod.Paper(id="p2", title="Fake paper", authors=["B. Bad"],
                         year=2019, citation_count=50, doi="10.1000/fake",
                         journal="Journal of Fake", source="openalex"),
    ]

    async def fake_fetch(profile, limit=20):
        return {"query": "ml", "papers": papers, "sources_used": ["openalex"],
                "errors": [], "duplicates_removed": 0}

    monkeypatch.setattr(sources_mod, "guided_fetch", fake_fetch)

    import app.autopilot_stages as stages_mod

    async def fake_verify(doi: str):
        return ({"status": "verified", "title": "Real paper on ML"}
                if doi == "10.1000/real" else {"status": "missing", "title": None})

    monkeypatch.setattr(stages_mod, "_verify_doi", fake_verify)


def _start_run(c, token, pid, key="k1"):
    return c.post(f"/api/projects/{pid}/autopilot/runs", headers={
        "Authorization": f"Bearer {token}", "Idempotency-Key": key})


def _wait_completed(c, token, run_id, timeout=30):
    deadline = time.time() + timeout
    r = None
    while time.time() < deadline:
        r = c.get(f"/api/runs/{run_id}", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200, r.text
        if r.json()["status"] in ("completed", "failed", "stopped"):
            return r.json()
        time.sleep(0.05)
    raise AssertionError(f"run did not finish in {timeout}s: {r.json()}")


def _run_state(c, token, run_id) -> dict:
    """Read run.state via a FRESH DB session (detects non-persisted writes)."""
    import app.db as db_mod
    db = db_mod.SessionLocal()
    try:
        row = db.get(db_mod.AutopilotRun, run_id)
        return row.state or {}
    finally:
        db.close()


# ---- (a) completed_stages grows per stage and survives a new DB session ----


def test_completed_stages_persisted_per_stage(make_client, monkeypatch):
    """RED pada shallow copy: state.completed_stages setelah 2 tahap harus
    berisi 2 tahap saat dibaca ulang lewat sesi DB baru; salinan dangkal
    memutasi list lama -> SQLAlchemy tidak melihat perubahan -> nilai DB
    tetap ['plan'] selamanya (worker mengulang tahap)."""
    _patch_network(monkeypatch)
    c = make_client(autopilot=False)  # no worker; drive stages manually
    token = _signup(c, "s0@w19.com")
    pid = _make_ws_proj(c, token)
    run = _start_run(c, token, pid).json()
    run_id = run["runId"]

    import asyncio
    import app.db as db_mod
    import app.autopilot_stages as stages_mod
    import app.autopilot_worker as worker_mod

    # worker startup path: queued -> running
    db = db_mod.SessionLocal()
    try:
        row = db.get(db_mod.AutopilotRun, run_id)
        row.status = "running"
        row.started_at = db_mod._utcnow()
        db.commit()
    finally:
        db.close()

    # stage 1 (plan) — empty-state path, persists even without any copy
    asyncio.run(stages_mod.run_stage(run_id, "plan"))
    _commit_stage(worker_mod, db_mod, run_id, "plan", {})
    assert _run_state(c, token, run_id).get("completed_stages") == ["plan"]

    # stage 2 (search) — NON-empty state: this is where shallow copy breaks
    asyncio.run(stages_mod.run_stage(run_id, "search"))
    result2 = {"summary": "2 sources found, 2 selected"}
    _commit_stage(worker_mod, db_mod, run_id, "search", result2)

    state = _run_state(c, token, run_id)  # fresh session
    assert state.get("completed_stages") == ["plan", "search"], state
    assert state.get("stage_results", {}).get("search") == result2


def _commit_stage(worker_mod, db_mod, run_id, stage, result):
    """Same persistence code path the worker uses after a stage completes."""
    db = db_mod.SessionLocal()
    try:
        run = db.get(db_mod.AutopilotRun, run_id)
        state = _copy_like_worker(worker_mod, run.state)
        state.setdefault("completed_stages", []).append(stage)
        state["stage_results"] = dict(state.get("stage_results") or {})
        state["stage_results"][stage] = result or {}
        state["stage_completed_at"] = {**dict(state.get("stage_completed_at") or {}),
                                       stage: "2026-12-03T00:00:00+00:00"}
        run.state = state
        db.commit()
    finally:
        db.close()


def _copy_like_worker(worker_mod, state):
    # use the worker's real copy helper so the test exercises production code
    return worker_mod._copy_state(state)


# ---- (b) no stage re-run: stage_started appears once per stage ----


def test_stage_not_repeated(make_client, monkeypatch):
    c = make_client()
    _patch_network(monkeypatch)
    token = _signup(c, "s1@w19.com")
    pid = _make_ws_proj(c, token)
    run = _start_run(c, token, pid).json()
    final = _wait_completed(c, token, run["runId"])
    assert final["status"] == "completed", final
    assert final["stages_completed"] == 8, final
    # stage_started exactly once per stage (a looping worker emits repeats)
    out, cursor = [], 0
    while True:
        r = c.get(f"/api/runs/{run['runId']}/events?after={cursor}",
                  headers={"Authorization": f"Bearer {token}"}).json()
        out.extend(r["events"])
        cursor = r["nextCursor"]
        if r["done"] and not r["events"]:
            break
        if not r["events"]:
            time.sleep(0.05)
    starts = [e["stage"] for e in out if e["type"] == "stage_started"]
    assert sorted(starts) == sorted({*starts}), starts  # no repeats
    assert len(starts) == 8, starts


# ---- (c) retry_stage and verify persist state ----


def test_retry_stage_persists_state(make_client, monkeypatch):
    c = make_client()
    _patch_network(monkeypatch)
    token = _signup(c, "s2@w19.com")
    pid = _make_ws_proj(c, token)
    run = _start_run(c, token, pid).json()
    _wait_completed(c, token, run["runId"])

    import app.db as db_mod
    db = db_mod.SessionLocal()
    try:
        row = db.get(db_mod.AutopilotRun, run["runId"])
        row.status = "failed"
        row.state["completed_stages"] = [
            "plan", "search", "read", "outline", "draft", "verify", "revise"]
        row.state = dict(row.state)
        db.commit()
    finally:
        db.close()

    r = c.post(f"/api/runs/{run['runId']}/retry-stage", json={"stage": "export"},
               headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200, r.text

    state = _run_state(c, token, run["runId"])  # fresh session
    assert state.get("completed_stages") == [
        "plan", "search", "read", "outline", "draft", "verify", "revise"], state
    final = _wait_completed(c, token, run["runId"])
    assert final["status"] == "completed"
    state = _run_state(c, token, run["runId"])
    assert "export" in state.get("completed_stages", []), state


def test_verify_persists_state(make_client, monkeypatch):
    c = make_client()
    _patch_network(monkeypatch)
    token = _signup(c, "s3@w19.com")
    pid = _make_ws_proj(c, token)
    run = _start_run(c, token, pid).json()
    final = _wait_completed(c, token, run["runId"])
    assert final["status"] == "completed"

    state = _run_state(c, token, run["runId"])  # fresh session
    verify = state.get("verify") or {}
    assert verify, state  # stage 6 wrote verify state
    assert verify.get("verified", 0) >= 1, verify
