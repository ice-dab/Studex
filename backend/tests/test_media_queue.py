"""TASK-2026-12-03-BUGSITUDEX BUG 3 lanjutan: STT background job queue.

TDD RED-first. Monkeypatch transcribe_audio + worker internals; no model load.
"""
from __future__ import annotations

import importlib
import os
import time
import types
from contextlib import ExitStack

import pytest
from fastapi.testclient import TestClient

SEGS = [
    {"start": 0.0, "end": 1.0, "text": "hello", "speaker": "Interviewer"},
    {"start": 1.5, "end": 3.0, "text": "world", "speaker": "Respondent"},
]


_RELOAD_CHAIN = ("app.db", "app.deps", "app.workspace", "app.pdfstudio",
                 "app.media", "app.media_worker", "app.main")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """App on temp sqlite, STT worker in fast test mode.

    The reload chain mutates shared module namespaces in place (SessionLocal
    etc.), so teardown MUST re-run it against the real env — otherwise later
    alphabetically-ordered tests (test_smoke.py, module-level AUTH) hit a
    tmp sqlite they never signed up for and fail 401.
    """
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("STUDEX_TEST_WORKER_FAST", "1")
    # STT child stub (no model load): jobs tanpa monkeypatch transcribe_audio
    # dijalankan di subproses stub, bukan whisper asli (DEFEK B child path).
    import sys as _sys

    stub = os.path.join(os.path.dirname(__file__), "stt_child_stub.py")
    monkeypatch.setenv("STT_CHILD_CMD", f"{_sys.executable} {stub}")
    monkeypatch.setitem(_sys.modules, "mlx_whisper", None)  # paksa jalur child (macOS dev)

    for m in _RELOAD_CHAIN:
        importlib.reload(importlib.import_module(m))
    import app.main as main_mod

    with TestClient(main_mod.app) as tc:  # startup -> worker starts
        yield tc
    import app.media_worker as mw

    mw.stop_worker()
    # restore globals for whoever runs after us (stop worker threads FIRST:
    # a reload rebinds stop_event and would orphan a live loop forever)
    monkeypatch.undo()
    for m in _RELOAD_CHAIN:
        importlib.reload(importlib.import_module(m))


def _auth(client: TestClient) -> dict:
    r = client.post("/api/auth/signup", json={"email": "u1@t.co", "password": "pw12345678", "name": "U"})
    tok = r.json().get("token") or r.json().get("session", {}).get("token")
    return {"Authorization": f"Bearer {tok}"}


def _user_id(client: TestClient, h: dict) -> str:
    import app.db as db_mod

    db = db_mod.SessionLocal()
    try:
        return db.query(db_mod.User).filter_by(email="u1@t.co").one().id
    finally:
        db.close()


def _upload(client: TestClient, h: dict, content: bytes = b"RIFFfake", name: str = "a.wav") -> str:
    r = client.post("/api/files/upload", headers=h,
                    files={"file": (name, content, "audio/wav")})
    assert r.status_code in (200, 201), r.text
    return r.json()["file_id"]


def _wait_status(client: TestClient, h: dict, job_id: str, want: set, timeout: float = 15.0):
    """Poll job endpoint until status in `want` or timeout."""
    deadline = time.monotonic() + timeout
    last = None
    while time.monotonic() < deadline:
        last = client.get(f"/api/media/jobs/{job_id}", headers=h).json()
        if last.get("status") in want:
            return last
        time.sleep(0.05)
    return last


# ---- POST /api/media/transcribe returns 202 + job_id, non-blocking ----

def test_transcribe_returns_202_job_id(client, monkeypatch):
    import app.media as media_mod

    h = _auth(client)
    fid = _upload(client, h)

    started = time.monotonic()
    r = client.post("/api/media/transcribe", headers=h, params={"file_id": fid})
    assert r.status_code == 202, r.text
    body = r.json()
    assert "job_id" in body
    assert time.monotonic() - started < 5  # request must not block on transcription
    monkeypatch.setattr(media_mod, "transcribe_audio", lambda p: SEGS)
    final = _wait_status(client, h, body["job_id"], {"done", "failed"})
    assert final["status"] == "done", final
    assert final["segments"] == SEGS or final.get("transcript_id")


def test_job_completes_with_segments_and_transcript(client, monkeypatch):
    import app.media as media_mod

    monkeypatch.setattr(media_mod, "transcribe_audio", lambda p: SEGS)
    h = _auth(client)
    fid = _upload(client, h)

    r = client.post("/api/media/transcribe", headers=h, params={"file_id": fid})
    job_id = r.json()["job_id"]
    final = _wait_status(client, h, job_id, {"done", "failed"})
    assert final["status"] == "done", final
    assert final["segments"] == SEGS
    assert final["transcript_id"]

    # transcript persisted: summarize endpoint accepts it
    r2 = client.post(f"/api/media/{final['transcript_id']}/summarize",
                     headers=h, json={"actions": ["executive_summary"]})
    assert r2.status_code in (200, 503)  # ILMU may be unavailable in test


def test_upload_multipart_file_queued(client, monkeypatch):
    import app.media as media_mod

    monkeypatch.setattr(media_mod, "transcribe_audio", lambda p: SEGS)
    h = _auth(client)
    r = client.post("/api/media/transcribe", headers=h,
                    files={"file": ("b.wav", b"RIFFxx", "audio/wav")})
    assert r.status_code == 202, r.text
    final = _wait_status(client, h, r.json()["job_id"], {"done", "failed"})
    assert final["status"] == "done", final


# ---- GET /api/media/jobs/{id}: status contract + ownership ----

def test_job_status_fields(client, monkeypatch):
    import app.media as media_mod

    monkeypatch.setattr(media_mod, "transcribe_audio", lambda p: SEGS)
    h = _auth(client)
    fid = _upload(client, h)
    _r = client.post("/api/media/transcribe", headers=h, params={"file_id": fid})
    job_id = _r.json()["job_id"]

    r = client.get(f"/api/media/jobs/{job_id}", headers=h)
    assert r.status_code == 200
    body = r.json()
    for key in ("job_id", "status", "progress"):
        assert key in body
    assert body["status"] in {"queued", "processing", "done", "failed"}

    final = _wait_status(client, h, job_id, {"done", "failed"})
    assert final["status"] == "done"
    assert final["progress"] == 100


def test_job_status_requires_auth(client):
    r = client.get("/api/media/jobs/whatever")
    assert r.status_code in (401, 403)


def test_job_status_other_user_404(client):
    h1 = _auth(client)
    r = client.post("/api/auth/signup", json={"email": "u2@t.co", "password": "pw12345678", "name": "V"})
    tok2 = r.json().get("token") or r.json().get("session", {}).get("token")
    h2 = {"Authorization": f"Bearer {tok2}"}

    fid = _upload(client, h1)
    job_id = client.post("/api/media/transcribe", headers=h1, params={"file_id": fid}).json()["job_id"]
    assert client.get(f"/api/media/jobs/{job_id}", headers=h2).status_code == 404


# ---- worker: one job at a time, progress, eta ----

def test_worker_processes_one_at_a_time(client, monkeypatch):
    import app.media as media_mod

    release = __import__("threading").Event()
    running = []

    def slow(path):
        running.append(path)
        release.wait(10)
        return SEGS

    monkeypatch.setattr(media_mod, "transcribe_audio", slow)
    h = _auth(client)
    fid = _upload(client, h)
    j1 = client.post("/api/media/transcribe", headers=h, params={"file_id": fid}).json()["job_id"]
    j2 = client.post("/api/media/transcribe", headers=h, params={"file_id": fid}).json()["job_id"]

    _wait_status(client, h, j1, {"processing"})
    time.sleep(0.3)
    # j2 still queued while j1 holds the single slot
    s2 = client.get(f"/api/media/jobs/{j2}", headers=h).json()
    assert s2["status"] == "queued"
    assert len(running) == 1
    release.set()
    f1 = _wait_status(client, h, j1, {"done", "failed"}, timeout=15)
    assert f1["status"] == "done", f1
    f2 = _wait_status(client, h, j2, {"done", "failed"}, timeout=15)
    assert f2["status"] == "done", f2


def test_failed_job_has_error(client, monkeypatch):
    import app.media as media_mod

    def boom(path):
        raise RuntimeError("nope")

    monkeypatch.setattr(media_mod, "transcribe_audio", boom)
    h = _auth(client)
    fid = _upload(client, h)
    job_id = client.post("/api/media/transcribe", headers=h, params={"file_id": fid}).json()["job_id"]
    final = _wait_status(client, h, job_id, {"done", "failed"})
    assert final["status"] == "failed"
    assert final.get("error")


def test_recovery_processing_back_to_queued(client, monkeypatch):
    """Restart: job stuck 'processing' with no live worker -> requeued/failed."""
    import app.db as db_mod
    import app.media as media_mod
    import app.media_worker as mw

    # keep the real backend from running while we fake the interrupted state
    monkeypatch.setattr(media_mod, "transcribe_audio", lambda p: SEGS)

    h = _auth(client)
    fid = _upload(client, h)
    # create the job row directly as a crashed process would have left it:
    # status 'processing', claimed by NO live thread (simulated restart).
    mw.stop_worker()  # claim loop halted; nobody will pick it up
    db = db_mod.SessionLocal()
    job = db_mod.SttJob(user_id=_user_id(client, h), file_id=fid, status="processing")
    db.add(job)
    db.commit()
    job_id = job.id
    db.close()

    mw._recover_interrupted()
    db = db_mod.SessionLocal()
    job = db.get(db_mod.SttJob, job_id)
    assert job.status in ("queued", "failed")
    db.close()

    # and it completes after recovery when transcription works
    mw.stop_event.clear()  # simulated service restart: worker loop runs again
    import threading as _th

    t = _th.Thread(target=mw._worker_loop, daemon=True)
    t.start()
    final = _wait_status(client, h, job_id, {"done", "failed"})
    assert final["status"] == "done", final


# ---- limits: 25MB handled by upload path (existing); STT_MAX_SECONDS ----

def test_stt_max_seconds_default_600():
    import os

    import app.media_worker as mw

    assert mw._max_seconds_env() == 600


def test_stt_max_seconds_env_override(monkeypatch):
    monkeypatch.setenv("STT_MAX_SECONDS", "60")
    import app.media_worker as mw

    assert mw._max_seconds_env() == 60


def test_job_too_long_fails_specific_error(client, monkeypatch):
    """Audio duration > STT_MAX_SECONDS -> failed with specific error."""
    import app.media_worker as mw

    monkeypatch.setattr(mw, "STT_MAX_SECONDS_DEFAULT", 2)
    h = _auth(client)
    fid = _upload(client, h, name="long.wav")
    # simulate long audio via duration probe stub
    monkeypatch.setattr(mw, "_probe_duration", lambda path: 9999.0)
    job_id = client.post("/api/media/transcribe", headers=h, params={"file_id": fid}).json()["job_id"]
    final = _wait_status(client, h, job_id, {"done", "failed"})
    assert final["status"] == "failed"
    assert final.get("error") == "too long"


def test_not_configured_error_when_chain_missing(client, monkeypatch):
    """No STT backend importable -> failed with 'not configured'.

    DEFEK B: backend chain kini di child process — blocking import di parent
    saja tidak cukup; child HARUS diblok juga (stub absent), else stub child
    (STT_CHILD_CMD fixture) transcribe sukses dan job 'done'.
    """
    import builtins

    import app.media as media_mod

    real_import = builtins.__import__

    def blocked(nm, *a, **kw):
        if nm in ("mlx_whisper", "faster_whisper", "whisper") or nm.startswith("faster_whisper."):
            raise ImportError(f"blocked {nm}")
        return real_import(nm, *a, **kw)

    monkeypatch.setattr(builtins, "__import__", blocked)
    monkeypatch.setattr(media_mod, "_FFMPEG", None)
    # child stub disabled + interpreter tanpa whisper (venv test ini) ->
    # child chain mlx->faster->whisper semua ImportError -> 'not configured'
    import sys

    # child simulasi 'tanpa backend whisper': import gagal di PROSES CHILD
    # (builtins patch di parent tidak menjangkau subproses; mlx/whisper
    # terpasang di Mac dev sehingga child asli akan sukses/gagal beda).
    monkeypatch.setenv(
        "STT_CHILD_CMD",
        f"{sys.executable} -c \"import sys; sys.stderr.write('ModuleNotFoundError: no whisper'); sys.exit(1)\"")
    h = _auth(client)
    fid = _upload(client, h)
    job_id = client.post("/api/media/transcribe", headers=h, params={"file_id": fid}).json()["job_id"]
    final = _wait_status(client, h, job_id, {"done", "failed"})
    assert final["status"] == "failed"
    assert final.get("error") == "not configured"
