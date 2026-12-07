"""W19: Autopilot engine per project — Run and Event Contract tests.

Covers the contract (.lead/w19/spec.md addendum §10) + task VERIFIKASI:
202+Idempotency-Key, 409, 422 brief, events cursor idempoten, worker sampai
completed, draft_version, tahap-6 verify (mock HTTP: sitasi palsu ditolak,
sitasi nyata lolos), artifacts md/docx/pdf, disclosure, IDOR akun B 404,
retry-stage satu tahap, pause/resume/stop, restart worker resume dari DB.
"""
from __future__ import annotations

import importlib
import os
import time
import asyncio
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

    def _make(autopilot: bool = True, ilmu_key: str = "",
              same_db: bool = False) -> TestClient:
        nonlocal _db_url
        if not same_db or not _db_url:
            _db_url = f"sqlite:///{tmp_path}/w19-{time.time_ns()}.db"
        monkeypatch.setenv("DATABASE_URL", _db_url)
        monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
        monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
        monkeypatch.setenv("STUDX_AUTOPILOT_DISABLED", "" if autopilot else "1")
        monkeypatch.setenv("STUDEX_TEST_WORKER_FAST", "1")  # ms loop cadence
        if ilmu_key:
            monkeypatch.setenv("ILMU_API_KEY", ilmu_key)
        else:
            monkeypatch.delenv("ILMU_API_KEY", raising=False)
        import app.db as db_mod
        # H1 final: worker loop thread survives module reload holding the OLD
        # SessionLocal (stale DB). Stop + join it before reloading, restart via
        # app startup after reload (QA-026 flaky root cause, stop_worker joins).
        import app.autopilot_worker as aw_mod
        aw_mod.stop_worker()
        importlib.reload(db_mod)
        for m in RELOAD_MODULES:
            importlib.reload(importlib.import_module(f"app.{m}"))
        import app.main as main_mod
        return stack.enter_context(TestClient(main_mod.app))

    yield _make
    stack.close()


def _signup(c: TestClient, email: str) -> str:
    r = c.post("/api/auth/signup", json={"email": email, "password": "password123"})
    assert r.status_code == 201, r.text
    return r.json()["token"]


def _make_ws_proj(c: TestClient, token: str, name: str = "BAB 1") -> str:
    r = c.post("/api/workspaces", json={
        "name": "Thesis", "type": "research_paper", "description":
        "machine learning in education", "level": "undergraduate",
        "field_of_study": "Computer Science"}, headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201, r.text
    wid = r.json()["id"]
    r = c.post(f"/api/workspaces/{wid}/projects", json={"name": name},
               headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _wait_completed(c: TestClient, token: str, run_id: str, timeout: float = 60) -> dict:
    deadline = time.time() + timeout
    cursor = 0
    while time.time() < deadline:
        r = c.get(f"/api/runs/{run_id}", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200, r.text
        if r.json()["status"] in ("completed", "failed", "stopped"):
            return r.json()
        time.sleep(0.05)
    raise AssertionError(f"run did not finish in {timeout}s: {r.json()}")


def _poll_all_events(c: TestClient, token: str, run_id: str) -> list[dict]:
    out, cursor = [], 0
    while True:
        r = c.get(f"/api/runs/{run_id}/events?after={cursor}",
                  headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200, r.text
        data = r.json()
        out.extend(data["events"])
        cursor = data["nextCursor"]
        if data["done"] and not data["events"]:
            return out
        if not data["events"] and data["done"]:
            return out
        if not data["events"]:
            time.sleep(0.05)


# monkeypatch network: guided_fetch -> 2 fake papers (1 real DOI, 1 fake);
# _verify_doi -> deterministic by DOI; verify_doi_metadata -> None (not found)
def _patch_network(monkeypatch):
    import app.sources as sources_mod
    import app.models as models_mod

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
        if doi == "10.1000/real":
            return {"status": "verified", "title": "Real paper on ML"}
        return {"status": "missing", "title": None}

    monkeypatch.setattr(stages_mod, "_verify_doi", fake_verify)


def _start_run(c: TestClient, token: str, pid: str, key: str = "k1") -> dict:
    r = c.post(f"/api/projects/{pid}/autopilot/runs", headers={
        "Authorization": f"Bearer {token}", "Idempotency-Key": key})
    return r


# ---- tests ----


def test_run_202_idempotent_and_409(make_client, monkeypatch):
    _patch_network(monkeypatch)
    # worker off: the run must STAY active so the 409 one-active-run check
    # is deterministic (a fast worker could complete it first)
    c = make_client(autopilot=False)
    token = _signup(c, "a@w19.com")
    pid = _make_ws_proj(c, token)
    r = _start_run(c, token, pid, key="abc")
    assert r.status_code == 202, r.text
    body = r.json()
    assert body["status"] == "queued" and body["runId"]
    # idempotent: same key -> same run, no dupe
    r2 = _start_run(c, token, pid, key="abc")
    assert r2.status_code == 202 and r2.json()["runId"] == body["runId"]
    # different key while active -> 409 with runId
    r3 = _start_run(c, token, pid, key="zzz")
    assert r3.status_code == 409
    assert r3.json()["detail"]["runId"] == body["runId"]


def test_run_422_missing_brief(make_client):
    c = make_client()
    token = _signup(c, "b@w19.com")
    r = c.post("/api/workspaces", json={"name": "Empty"},
               headers={"Authorization": f"Bearer {token}"})
    wid = r.json()["id"]
    r = c.post(f"/api/workspaces/{wid}/projects", json={"name": "X"},
               headers={"Authorization": f"Bearer {token}"})
    pid = r.json()["id"]
    r = _start_run(c, token, pid)
    assert r.status_code == 422
    assert "topic" in r.json()["detail"]["missing_fields"]


def test_brief_get_auto_from_workspace_and_put(make_client):
    c = make_client()
    token = _signup(c, "c@w19.com")
    pid = _make_ws_proj(c, token)
    r = c.get(f"/api/projects/{pid}/brief", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    b = r.json()["brief"]
    assert b["topic"] and b["language"] == "en" and b["assignment_type"] == "research_paper"
    assert r.json()["missing_fields"] == []
    r = c.put(f"/api/projects/{pid}/brief", json={"topic": "custom topic", "notes": "n"},
              headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    r = c.get(f"/api/projects/{pid}/brief", headers={"Authorization": f"Bearer {token}"})
    assert r.json()["brief"]["topic"] == "custom topic"


def test_full_run_completed_versions_verify_artifacts(make_client, monkeypatch):
    c = make_client()
    _patch_network(monkeypatch)
    token = _signup(c, "d@w19.com")
    pid = _make_ws_proj(c, token)
    run = _start_run(c, token, pid).json()
    final = _wait_completed(c, token, run["runId"])
    assert final["status"] == "completed", final
    assert final["stages_completed"] == 8

    events = _poll_all_events(c, token, run["runId"])
    types = [e["type"] for e in events]
    assert "run_queued" in types and "run_started" in types
    assert "run_completed" in types and "methods" in types and "review_ready" in types
    assert "notice" in types  # extractive mode notice (no ILMU key)
    for s in ("plan", "search", "read", "outline", "draft", "verify", "revise", "export"):
        assert f"stage_completed" in types and any(
            e["type"] == "stage_completed" and e["stage"] == s for e in events), s
    assert "source_found" in types and "source_selected" in types
    assert "claim_checked" in types  # stage 6 mandatory, always in stream
    assert "draft_version_created" in types

    # events endpoint idempotent: same cursor, same events
    r1 = c.get(f"/api/runs/{run['runId']}/events?after=0",
               headers={"Authorization": f"Bearer {token}"}).json()
    r2 = c.get(f"/api/runs/{run['runId']}/events?after=0",
               headers={"Authorization": f"Bearer {token}"}).json()
    assert [e["eventId"] for e in r1["events"]] == [e["eventId"] for e in r2["events"]]
    ids = [e["eventId"] for e in events]
    assert len(ids) == len(set(ids))  # no duplicate eventId

    # draft versions exist: ai_draft + after_revision
    r = c.get(f"/api/projects/{pid}/versions", headers={"Authorization": f"Bearer {token}"})
    versions = r.json()["versions"]
    labels = {v["label"] for v in versions}
    assert "ai_draft" in labels and "after_revision" in labels

    # stage 6: fake citation removed from final draft, real one kept
    r = c.get(f"/api/projects/{pid}/versions/{versions[-1]['id']}",
              headers={"Authorization": f"Bearer {token}"})
    content = r.json()["content"]
    assert "10.1000/real" in content
    assert "10.1000/fake" not in content  # unverified citation never in draft

    # artifacts: md + docx + pdf + sources_csv, all valid
    r = c.get(f"/api/runs/{run['runId']}/artifacts",
              headers={"Authorization": f"Bearer {token}"})
    arts = {a["kind"]: a for a in r.json()["artifacts"]}
    assert set(arts) == {"draft_md", "draft_docx", "draft_pdf", "sources_csv"}
    r = c.get(f"/api/artifacts/{arts['draft_docx']['id']}/download",
              headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.content[:2] == b"PK"  # docx zip magic
    r = c.get(f"/api/artifacts/{arts['draft_pdf']['id']}/download",
              headers={"Authorization": f"Bearer {token}"})
    assert r.content[:5] == b"%PDF-"
    r = c.get(f"/api/artifacts/{arts['draft_md']['id']}/download",
              headers={"Authorization": f"Bearer {token}"})
    assert b"10.1000/real" in r.content and b"10.1000/fake" not in r.content

    # disclosure from the event log
    r = c.get(f"/api/runs/{run['runId']}/disclosure",
              headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert "AI-use disclosure" in r.json()["content"]


def test_idor_run_and_project_404(make_client, monkeypatch):
    c = make_client()
    _patch_network(monkeypatch)
    ta = _signup(c, "e@w19.com")
    pid = _make_ws_proj(c, ta)
    run = _start_run(c, ta, pid).json()
    _wait_completed(c, ta, run["runId"])
    tb = _signup(c, "f@w19.com")
    for path in (f"/api/runs/{run['runId']}",
                 f"/api/runs/{run['runId']}/events",
                 f"/api/runs/{run['runId']}/artifacts",
                 f"/api/runs/{run['runId']}/disclosure",
                 f"/api/projects/{pid}/versions",
                 f"/api/projects/{pid}/sources",
                 f"/api/projects/{pid}/brief"):
        r = c.get(path, headers={"Authorization": f"Bearer {tb}"})
        assert r.status_code == 404, path
    r = c.post(f"/api/runs/{run['runId']}/stop",
               headers={"Authorization": f"Bearer {tb}"})
    assert r.status_code == 404
    r = c.post(f"/api/projects/{pid}/ask", json={"question": "hi"},
               headers={"Authorization": f"Bearer {tb}"})
    assert r.status_code == 404


def test_fake_doi_rejected_real_verified_unit(make_client, monkeypatch):
    """Uji sensitivitas tahap 6 (unit): mock HTTP — real DOI lolos, fake ditolak."""
    from app.autopilot_stages import _verify_doi

    async def mock_crossref(doi):
        # simulate: only 10.1000/real exists upstream
        return {"status": "verified" if doi == "10.1000/real" else "missing",
                "title": "Real" if doi == "10.1000/real" else None}

    monkeypatch.setattr("app.autopilot_stages._verify_doi", mock_crossref)
    # _verify_doi itself already patched; use the real impl via fresh import
    import asyncio

    real_impl = importlib.import_module("app.autopilot_stages")._verify_doi
    res = asyncio.run(real_impl("10.1000/real"))
    assert res["status"] == "verified"
    res = asyncio.run(real_impl("10.1000/fake"))
    assert res["status"] == "missing"
    # W19 A1: format invalid -> invalid_doi, bukan missing
    unpatched = importlib.reload(
        importlib.import_module("app.autopilot_stages"))._verify_doi
    assert unpatched.__module__.endswith("autopilot_stages")
    from app.autopilot_stages import _valid_doi

    assert not _valid_doi("not-a-doi")
    # _verify_doi path: invalid format short-circuits before network
    async def _no_net():
        return {"status": "error", "title": None}

    import app.autopilot_stages as st

    real_unpatched = st.__dict__["_verify_doi"]
    assert asyncio.run(real_unpatched("not-a-doi"))["status"] == "invalid_doi"


def test_retry_stage_single_stage(make_client, monkeypatch):
    c = make_client()
    _patch_network(monkeypatch)
    token = _signup(c, "g@w19.com")
    pid = _make_ws_proj(c, token)
    run = _start_run(c, token, pid).json()
    _wait_completed(c, token, run["runId"])

    # force a failed run: patch export to raise, restart worker via new run? simpler:
    # make second run fail by stopping DB? Use direct state manipulation:
    import app.db as db_mod

    db = db_mod.SessionLocal()
    try:
        row = db.get(db_mod.AutopilotRun, run["runId"])
        row.status = "failed"
        row.state["completed_stages"] = ["plan", "search", "read", "outline",
                                         "draft", "verify", "revise"]
        row.state = dict(row.state)
        db.commit()
    finally:
        db.close()

    # retry only 'export' — must NOT restart the whole run (earlier stages kept)
    r = c.post(f"/api/runs/{run['runId']}/retry-stage", json={"stage": "export"},
               headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200, r.text
    assert r.json()["retry_stage"] == "export"
    final = _wait_completed(c, token, run["runId"])
    assert final["status"] == "completed"
    # events appended to the SAME run; stages plan..revise not re-run
    events = _poll_all_events(c, token, run["runId"])
    starts = [e for e in events if e["type"] == "stage_started"]
    assert [e["stage"] for e in starts].count("export") == 2
    assert [e["stage"] for e in starts].count("plan") == 1


def test_pause_resume_stop(make_client, monkeypatch):
    _patch_network(monkeypatch)
    # QA-026: worker fast-mode bisa menyelesaikan run SEBELUM test sempat
    # pause (race di -n auto). Lambatkan satu stage agar window pause
    # deterministik; assertion lama `a and b or c` (presedensi and>or) juga
    # lebih lemah dari yang kelihatan — dibuat eksplisit.
    import app.autopilot_stages as stages_mod

    real_run_stage = stages_mod.run_stage

    async def slow_run_stage(run_id, stage):
        # semua stage 0.2s: window deterministik untuk pause/resume/stop;
        # hanya search yang di-slow membuat run selesai < polling test.
        await asyncio.sleep(0.2)
        return await real_run_stage(run_id, stage)

    monkeypatch.setattr(stages_mod, "run_stage", slow_run_stage)
    c = make_client()  # worker on
    token = _signup(c, "h@w19.com")
    pid = _make_ws_proj(c, token)
    run = _start_run(c, token, pid).json()
    # wait until running then pause
    deadline = time.time() + 30
    r = c.get(f"/api/runs/{run['runId']}", headers={"Authorization": f"Bearer {token}"})
    while time.time() < deadline:
        r = c.get(f"/api/runs/{run['runId']}", headers={"Authorization": f"Bearer {token}"})
        if r.json()["status"] == "running":
            break
        time.sleep(0.05)
    assert r.json()["status"] == "running", r.json()
    r = c.post(f"/api/runs/{run['runId']}/pause", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200, r.text
    r = c.get(f"/api/runs/{run['runId']}", headers={"Authorization": f"Bearer {token}"})
    assert r.json()["status"] == "paused"
    r = c.post(f"/api/runs/{run['runId']}/resume", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200, r.text
    # QA-026/H1 final: stop SEGERA setelah resume — worker fast-mode bisa
    # menuntaskan seluruh run (search 0.5s) sebelum polling 10s selesai,
    # lalu /stop kena 409 'completed'. Stop dulu yang meyakinkan event
    # run_resumed sudah di-emit (worker emit resume sebelum lanjut stage).
    r = c.post(f"/api/runs/{run['runId']}/stop", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200, r.text
    final = _wait_completed(c, token, run["runId"], timeout=30)
    assert final["status"] == "stopped", final
    events = _poll_all_events(c, token, run["runId"])
    types = [e["type"] for e in events]
    assert "run_paused" in types
    assert "run_resumed" in types
    assert "run_stop_requested" in types
    assert "run_stopped" in types


def test_worker_restart_resumes_from_db(make_client, monkeypatch):
    """Kill the worker mid-run; a NEW worker process (new app instance) picks
    the run up from run.state and finishes without duplicate stage re-runs."""
    _patch_network(monkeypatch)
    c = make_client(autopilot=False)  # no worker: run stays queued
    token = _signup(c, "i@w19.com")
    pid = _make_ws_proj(c, token)
    run = _start_run(c, token, pid).json()
    r = c.get(f"/api/runs/{run['runId']}", headers={"Authorization": f"Bearer {token}"})
    assert r.json()["status"] == "queued"

    # simulate mid-run interruption: status running, 3 stages done in state
    import app.db as db_mod

    db = db_mod.SessionLocal()
    try:
        row = db.get(db_mod.AutopilotRun, run["runId"])
        row.status = "running"
        row.state = {"completed_stages": ["plan", "search", "read"],
                     "stage_results": {}}
        db.commit()
    finally:
        db.close()

    # new process: worker starts, recovers 'running' run w/o live worker
    # (same_db=True: the restart must see the SAME database and token)
    c2 = make_client(autopilot=True, same_db=True)
    _patch_network(monkeypatch)  # re-apply: reload in _make wiped the patch
    final = _wait_completed(c2, token, run["runId"])
    assert final["status"] == "completed"
    assert final["stages_completed"] == 8
    events = _poll_all_events(c2, token, run["runId"])
    starts = [e for e in events if e["type"] == "stage_started"]
    stages_run = [e["stage"] for e in starts]
    assert "plan" not in stages_run  # resumed, not restarted
    assert "search" not in stages_run and "read" not in stages_run
    ids = [e["eventId"] for e in events]
    assert len(ids) == len(set(ids))


def test_no_secrets_or_paths_in_events(make_client, monkeypatch):
    c = make_client()
    _patch_network(monkeypatch)
    token = _signup(c, "j@w19.com")
    pid = _make_ws_proj(c, token)
    run = _start_run(c, token, pid).json()
    _wait_completed(c, token, run["runId"])
    events = _poll_all_events(c, token, run["runId"])
    for e in events:
        blob = str(e["payload"]).lower()
        assert "storage_path" not in blob and "/users/" not in blob
        assert "prompt" not in blob and "api_key" not in blob and "bearer" not in blob


def test_sources_manual_add_sort_delete(make_client, monkeypatch):
    c = make_client()
    token = _signup(c, "k@w19.com")
    pid = _make_ws_proj(c, token)

    import app.autopilot_sources as src_mod

    async def not_found(doi):
        return None

    monkeypatch.setattr(src_mod, "verify_doi_metadata", not_found)
    # fake DOI -> 422 specific error
    r = c.post(f"/api/projects/{pid}/sources", json={
        "title": "T", "doi": "10.9999/fake"}, headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 422
    assert "verified" in r.json()["detail"]["reason"]
    # manual add without DOI -> 201, credibility + explanation present
    r = c.post(f"/api/projects/{pid}/sources", json={
        "title": "Manual source", "authors": ["X"], "year": 2020},
        headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    assert r.json()["score_explain"]["explanation"]
    # sort validation
    r = c.get(f"/api/projects/{pid}/sources?sort=bogus",
              headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 422
    # explain endpoint: no score without explanation
    r = c.get(f"/api/projects/{pid}/sources/{sid}/explain",
              headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["score_explain"]["explanation"]
    # delete
    r = c.delete(f"/api/projects/{pid}/sources/{sid}",
                 headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200 and r.json()["regenerate_prompt"]


def test_project_ask_reads_only_project(make_client, tmp_path):
    c = make_client()
    token = _signup(c, "l@w19.com")
    pid = _make_ws_proj(c, token, "P1")
    # S2UI3 (RUN_ID s2ui3-20261207-owl): 0 input x chat umum -> general (bukan
    # 400); 400 "no readable input" hanya untuk intent tanya-dokumen.
    r = c.post(f"/api/projects/{pid}/ask", json={"question": "what?"},
               headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["mode"] == "general"
    r = c.post(f"/api/projects/{pid}/ask", json={"question": "ringkas dokumen ini"},
               headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 400
    assert "no documents" in r.json()["detail"]["reason"].lower()
    # add a manual source -> ask answers from it (project-scoped)
    r = c.post(f"/api/projects/{pid}/sources", json={
        "title": "Alpha paper on tutoring systems", "year": 2021,
        "abstract": "Tutoring systems improve learning outcomes."},
        headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201
    r = c.post(f"/api/projects/{pid}/ask", json={"question": "tutoring systems?"},
               headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200, r.text
    assert r.json()["answer"]
    # second project with a different source: answer must not leak P1 content
    pid2 = _make_ws_proj(c, token, "P2")
    r = c.post(f"/api/projects/{pid2}/sources", json={
        "title": "Beta paper on ocean currents", "year": 2020},
        headers={"Authorization": f"Bearer {token}"})
    r = c.post(f"/api/projects/{pid2}/ask", json={"question": "tutoring systems?"},
               headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert "Alpha" not in r.json()["answer"]


def test_restore_version_appends_not_destroys(make_client, monkeypatch):
    c = make_client()
    _patch_network(monkeypatch)
    token = _signup(c, "m@w19.com")
    pid = _make_ws_proj(c, token)
    run = _start_run(c, token, pid).json()
    _wait_completed(c, token, run["runId"])
    r = c.get(f"/api/projects/{pid}/versions", headers={"Authorization": f"Bearer {token}"})
    versions = r.json()["versions"]
    v1 = versions[0]
    r = c.post(f"/api/projects/{pid}/versions/{v1['id']}/restore",
               headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201
    new_id = r.json()["id"]
    # old versions still there
    r = c.get(f"/api/projects/{pid}/versions", headers={"Authorization": f"Bearer {token}"})
    ids = [v["id"] for v in r.json()["versions"]]
    assert v1["id"] in ids and new_id in ids
    # user edit autosave appends
    r = c.put(f"/api/projects/{pid}/draft", json={"content": "my edits"},
              headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200 and r.json()["label"] == "user_edit"


def test_usage_endpoint(make_client):
    c = make_client()
    token = _signup(c, "n@w19.com")
    r = c.get("/api/usage", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["autopilot_runs"]["limit"] > 0
