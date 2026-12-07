"""W19: Autopilot run worker — async, no new dependencies.

Contract (.lead/w19/spec.md addendum): the create request never waits for the
result; all work happens in a background thread worker over a DB-backed queue.
The whole run history is an append-only run_events log; run.state (JSON in the
DB) is the worker's durable scratch so a restarted process resumes from the
last completed stage. No W19 state on the local filesystem.

Worker loop (run_worker): polls queued runs, runs stages, heartbeats, honors
pause/stop, recovers interrupted 'running' runs at startup.
"""
from __future__ import annotations

import asyncio
import copy
import logging
import os
import threading
import time
import uuid
from typing import Any

from .db import AutopilotRun, RunEvent, SessionLocal, _utcnow

log = logging.getLogger(__name__)

STAGES = ["plan", "search", "read", "outline", "draft", "verify", "revise", "export"]
STAGE_LABELS = {
    "plan": "Plan the chapter", "search": "Search sources", "read": "Read and extract",
    "outline": "Outline", "draft": "Write draft", "verify": "Verify citations and credibility",
    "revise": "Revise", "export": "Prepare export",
}
HEARTBEAT_SECONDS = 0.05 if os.environ.get("STUDEX_TEST_WORKER_FAST") else 5
HEARTBEAT_TIMEOUT = 90  # run without heartbeat for this long -> recoverable
STAGE_TIMEOUT = 300
# loop/heartbeat cadence (seconds). Tests set this to milliseconds via the
# same module constant (monkeypatch) or STUDEX_TEST_WORKER_FAST=1; production
# default unchanged.
WORKER_POLL_INTERVAL = 0.001 if os.environ.get("STUDEX_TEST_WORKER_FAST") else 0.5

_stop_event = threading.Event()
_thread: threading.Thread | None = None
_lock = threading.Lock()
_runs: set[str] = set()  # run ids claimed by THIS process (in-memory only)


def _emit(db, run: AutopilotRun, type: str, stage: str | None = None,
          activity_id: str | None = None, payload: dict | list | None = None) -> RunEvent:
    """Append one event; seq = max(seq)+1 per run. Transactional with the
    caller's commit. Immutable: never updated or deleted.

    QA-026 race: two writers (route vs worker) both SELECT max(seq)+1 then
    INSERT -> UNIQUE(run_id,seq). Retry a few times inside THIS transaction:
    after db.rollback() the flush'd (conflicting) event is gone, run needs
    refresh only if already-mutated; safe because callers re-emit from a
    clean state (stage_started path rolls back before retry)."""
    from sqlalchemy.exc import IntegrityError

    for _ in range(5):
        last = db.query(RunEvent.seq).filter(RunEvent.run_id == run.id) \
            .order_by(RunEvent.seq.desc()).first()
        ev = RunEvent(run_id=run.id, seq=(last[0] + 1) if last else 1,
                      type=type, stage=stage, activity_id=activity_id,
                      payload=payload or {})
        db.add(ev)
        try:
            db.flush()  # multiple _emit per transaction must see each other's seq
            return ev
        except IntegrityError:
            # another writer committed a higher seq between our SELECT and
            # INSERT — rollback our flush and retry with the fresh max(seq).
            db.rollback()
            db.refresh(run)
    raise RuntimeError("run_events seq race: retried too many times")


def _heartbeat(run_id: str) -> None:
    db = SessionLocal()
    try:
        run = db.get(AutopilotRun, run_id)
        if run is not None:
            run.heartbeat_at = _utcnow()
            db.commit()
    finally:
        db.close()


def _recover_interrupted() -> None:
    """Startup: runs stuck in 'running' without a live worker in THIS process
    go back to 'queued' (worker picks them up and resumes from run.state);
    runs claimed by this process are re-queued only if their thread died."""
    db = SessionLocal()
    try:
        rows = db.query(AutopilotRun).filter(AutopilotRun.status == "running").all()
        for run in rows:
            if run.id in _runs:
                continue  # this process owns it and a thread is (still) alive
            run.status = "queued"
            _emit(db, run, "notice", payload={
                "message": "run interrupted (process restart); resuming from persisted state"})
            db.commit()
    finally:
        db.close()


def start_worker() -> None:
    global _thread
    with _lock:
        if _thread is not None and _thread.is_alive():
            return
        _stop_event.clear()
        _recover_interrupted()
        _thread = threading.Thread(target=_worker_loop, daemon=True, name="studex-autopilot")
        _thread.start()


def stop_worker() -> None:
    # H1 final: fixture reload swaps SessionLocal to a new DB; the old loop
    # thread keeps running against the stale engine. Join it and clear _thread
    # so the next start_worker() binds the reloaded DB (QA-026 flaky root cause).
    global _thread
    _stop_event.set()
    if _thread is not None:
        _thread.join(timeout=5)
        _thread = None


def _worker_loop() -> None:
    while not _stop_event.wait(WORKER_POLL_INTERVAL):
        try:
            _claim_next()
        except Exception:  # noqa: BLE001 — worker never dies
            log.exception("autopilot worker iteration failed")


def _claim_next() -> None:
    db = SessionLocal()
    try:
        # candidates only; skip runs already claimed by a live thread in THIS
        # process (status is set to 'running' slightly after the thread starts,
        # and a fast poll could double-claim -> duplicate run_events seq).
        rows = db.query(AutopilotRun).filter(AutopilotRun.status == "queued") \
            .order_by(AutopilotRun.created_at).all()
        run = next((r for r in rows if r.id not in _runs), None)
    finally:
        db.close()
    if run is None:
        return
    t = threading.Thread(target=_run_one_safe, args=(run.id,), daemon=True)
    with _lock:
        _runs.add(run.id)
        t.start()


def _run_one_safe(run_id: str) -> None:
    try:
        _run_one(run_id)
    except Exception as e:  # noqa: BLE001 — any worker crash = failed run, no stacktrace to client
        log.exception("autopilot run crashed: %s", run_id)
        db = SessionLocal()
        try:
            run = db.get(AutopilotRun, run_id)
            if run is not None and run.status in ("running", "paused"):
                run.status = "failed"
                run.failure_reason = "internal error while processing the run"
                run.finished_at = _utcnow()
                _emit(db, run, "run_failed", payload={
                    "reason": "internal error while processing the run",
                    "errorType": type(e).__name__})
                db.commit()
        finally:
            db.close()
    finally:
        with _lock:
            _runs.discard(run_id)


def _stage_canceled(run: AutopilotRun) -> bool:
    return run.status in ("paused", "stopped")


def _run_one(run_id: str) -> None:
    db = SessionLocal()
    try:
        run = db.get(AutopilotRun, run_id)
        if run is None:
            return
        if run.status == "queued":
            run.status = "running"
            run.started_at = run.started_at or _utcnow()
            mode = "ai" if os.environ.get("ILMU_API_KEY") else "extractive"
            run.mode = mode
            if mode == "extractive":
                _emit(db, run, "notice", payload={
                    "message": "extractive mode: no AI key configured"})
            _emit(db, run, "run_started", payload={"mode": mode})
            db.commit()

        while True:
            db.refresh(run)
            if run.status == "paused":
                # K1/W19 event-gap: run_paused/run_resumed di-emit oleh ROUTE
                # pause/resume saat transisi terjadi. Pause yang land di tengah
                # satu stage (worker fast-mode) tidak pernah terlihat di loop
                # boundary ini — worker emit di sini = event hilang dari stream.
                _wait_while_paused(run_id)
                continue
            if run.status == "stopped":
                _emit(db, run, "run_stopped", payload={"actor": "user"})
                run.finished_at = _utcnow()
                db.commit()
                return
            if run.status != "running":
                return  # completed / failed elsewhere

            state = run.state or {}
            completed = state.get("completed_stages", [])
            pending = [s for s in STAGES if s not in completed]
            if not pending:
                if not _finalize_completed(db, run):
                    db.rollback()
                    return
                db.commit()
                return
            stage = pending[0]
            run.current_stage = stage
            _emit(db, run, "stage_started", stage=stage,
                  activity_id=_new_activity(state), payload={"name": STAGE_LABELS[stage]})
            db.commit()
            _heartbeat(run_id)

            try:
                result = asyncio.run(_call_stage(run.id, stage))
            except _StageTimeout:
                db.rollback()
                db.refresh(run)
                run.status = "failed"
                run.failure_reason = f"stage {stage} timed out"
                run.finished_at = _utcnow()
                _emit(db, run, "stage_failed", stage=stage, payload={
                    "reason": f"Stage {STAGE_LABELS[stage]} timed out and was stopped."})
                _emit(db, run, "run_failed", payload={
                    "reason": f"Stage {STAGE_LABELS[stage]} timed out."})
                db.commit()
                return
            except Exception as e:  # noqa: BLE001 — stage failure: run fails, retry-stage can re-run
                db.rollback()
                db.refresh(run)
                run.status = "failed"
                run.failure_reason = f"stage {stage} failed"
                run.finished_at = _utcnow()
                _emit(db, run, "stage_failed", stage=stage, payload={
                    "reason": f"Stage {STAGE_LABELS[stage]} failed: {str(e)[:200]}"})
                _emit(db, run, "run_failed", payload={
                    "reason": f"Stage {STAGE_LABELS[stage]} failed."})
                db.commit()
                return

            db.refresh(run)
            if run.status in ("paused", "stopped"):
                continue  # control event landed mid-stage; loop handles it
            # W19 fix: run.state is a JSON column WITHOUT Mutable tracking —
            # copy first, else in-place .append() is invisible to SQLAlchemy
            # (UPDATE skips the column, completed_stages never persisted, the
            # worker re-runs the same stage forever). See .lead/w19/backend-report.md.
            state = _copy_state(run.state)
            state.setdefault("completed_stages", []).append(stage)
            state["stage_results"] = dict(state.get("stage_results") or {})
            state["stage_results"][stage] = result or {}
            state["stage_completed_at"] = {**_copy_state(
                state.get("stage_completed_at")), stage: _utcnow().isoformat()}
            run.state = state
            _emit(db, run, "stage_completed", stage=stage, payload=result or {})
            db.commit()
            _heartbeat(run_id)
    finally:
        db.close()


class _StageTimeout(Exception):
    pass


async def _call_stage(run_id: str, stage: str) -> dict[str, Any]:
    from .autopilot_stages import run_stage

    task = asyncio.ensure_future(run_stage(run_id, stage))
    start = time.monotonic()
    while True:
        await asyncio.sleep(HEARTBEAT_SECONDS)
        if task.done():
            return task.result()
        if time.monotonic() - start > STAGE_TIMEOUT:
            task.cancel()
            raise _StageTimeout()
        _heartbeat(run_id)


def _copy_state(state: dict | None) -> dict:
    """Deep copy so assigning back to run.state is a real change for
    SQLAlchemy (JSON columns are not mutation-tracked here). Shallow is NOT
    enough: dict(run.state) shares nested lists (completed_stages,
    stage_results, ...) with the committed value, so in-place .append()
    leaves the old value intact and SQLAlchemy skips the UPDATE — the worker
    then re-runs the same stage forever. Proven by tests/test_w19_state_persist.py."""
    return copy.deepcopy(state or {})


def _new_activity(state: dict) -> str:
    n = state.get("activity_counter", 0) + 1
    state["activity_counter"] = n
    return uuid.uuid4().hex


def _wait_while_paused(run_id: str) -> None:
    while not _stop_event.wait(WORKER_POLL_INTERVAL):
        db = SessionLocal()
        try:
            run = db.get(AutopilotRun, run_id)
            if run is None or run.status != "paused":
                return
        finally:
            db.close()


def _finalize_completed(db, run: AutopilotRun) -> bool:
    # K1 last-write-wins race: route /stop bisa COMMIT 'stopped' di antara
    # pembacaan run (stale 'running') dan finalize ini. Refresh dulu; bila
    # status sudah bukan 'running', finalize batal (tidak menimpa stopped).
    db.refresh(run)
    if run.status != "running":
        return False
    state = run.state or {}
    ver = state.get("stage_results", {})
    _emit(db, run, "run_completed", payload={
        "summary": "Draft ready. Review sources and export.",
        "stages_completed": len(STAGES)})
    run.status = "completed"
    run.finished_at = _utcnow()
    return True
