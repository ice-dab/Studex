"""BUG3 lanjutan: STT background job queue worker.

Pattern follows autopilot_worker: DB-backed queue + single-slot worker thread.
transcribe_audio() (media.py mlx->faster_whisper->openai-whisper chain) stays
the only swap point — this worker only orchestrates it.

Guarantees:
- POST /api/media/transcribe never blocks on transcription (returns 202).
- One job runs at a time (single worker slot, DB claim).
- status queued/processing/done/failed + progress + eta_seconds persisted.
- Service restart: 'processing' jobs with no live worker -> back to 'queued'
  (or 'failed' if the source file is gone).
- STT_MAX_SECONDS (default 600) audio-duration cap; ffmpeg-probed.
"""
from __future__ import annotations

import logging
import os
import resource
import shutil
import subprocess
import threading

from . import media as _media
from .db import SessionLocal, SttJob, Transcript, WorkspaceFile, _utcnow

log = logging.getLogger(__name__)

# DEFEK B: capture identitas fungsi asli SEKARANG (import modul), bukan di
# _run_one pertama — job pertama bisa jalan setelah test monkeypatch
# media.transcribe_audio, dan late-bind akan membekukan stub sebagai
# "original" sehingga _dispatch_transcribe selalu inline.
_ORIGINAL_TRANSCRIBE = _media.transcribe_audio

WORKER_POLL_INTERVAL = 0.001 if os.environ.get("STUDEX_TEST_WORKER_FAST") else 0.5

STT_MAX_SECONDS_DEFAULT = 600

# real-time factor estimate: whisper small int8 CPU ~0.3-0.5x on EC2 c6i.
# progress/ETA derive from elapsed / (duration * factor); benchmark pending.
_RTF = 0.5  # ponytail: placeholder estimate; nilai final menunggu benchmark

stop_event = threading.Event()
_thread: threading.Thread | None = None
_lock = threading.Lock()
_jobs: set[str] = set()  # job ids claimed by THIS process (in-memory only)
_progress_thread: threading.Thread | None = None


def _max_seconds_env() -> int:
    try:
        return int(os.environ.get("STT_MAX_SECONDS", STT_MAX_SECONDS_DEFAULT))
    except ValueError:
        return STT_MAX_SECONDS_DEFAULT


def _probe_duration(path: str) -> float | None:
    """ffprobe duration in seconds; None if unavailable."""
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None
    try:
        out = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", path],
            check=True, capture_output=True, text=True)
        return float(out.stdout.strip())
    except Exception:
        return None


def _update(job_id: str, **fields) -> None:
    db = SessionLocal()
    try:
        job = db.get(SttJob, job_id)
        if job is not None:
            for k, v in fields.items():
                setattr(job, k, v)
            db.commit()
    finally:
        db.close()


def _claim_next() -> None:
    if _jobs:  # single slot: one job at a time, in claim order
        return
    db = SessionLocal()
    try:
        rows = db.query(SttJob).filter(SttJob.status == "queued") \
            .order_by(SttJob.created_at).all()
        job = next((j for j in rows if j.id not in _jobs), None)
    finally:
        db.close()
    if job is None:
        return
    t = threading.Thread(target=_run_one_safe, args=(job.id,), daemon=True,
                         name="studex-stt-job")
    with _lock:
        _jobs.add(job.id)
        t.start()


def _run_one_safe(job_id: str) -> None:
    try:
        _run_one(job_id)
    except Exception:  # noqa: BLE001 — worker never dies
        log.exception("stt job %s crashed", job_id)
        _update(job_id, status="failed", error="failed",
                finished_at=_utcnow())
    finally:
        with _lock:
            _jobs.discard(job_id)


def _run_one(job_id: str) -> None:
    from . import media  # swap point stays in media.py

    db = SessionLocal()
    try:
        job = db.get(SttJob, job_id)
        if job is None or job.status not in ("queued", "processing"):
            return
        file_row = db.get(WorkspaceFile, job.file_id) if job.file_id else None
        path = file_row.storage_path if file_row else None
        user_id = job.user_id
        file_id = job.file_id
    finally:
        db.close()

    if not path or not os.path.exists(path):
        _update(job_id, status="failed", error="not configured",
                finished_at=_utcnow())
        return

    duration = _probe_duration(path)
    max_seconds = _max_seconds_env()
    if duration is not None and duration > max_seconds:
        _update(job_id, status="failed", error="too long",
                finished_at=_utcnow())
        return

    started = _utcnow()
    _update(job_id, status="processing", progress=0, started_at=started,
            eta_seconds=int(duration * _RTF) if duration else None)

    # progress ticker: bounded by duration estimate; pure estimate otherwise
    ticker = threading.Thread(
        target=_tick_progress, args=(job_id, started, duration), daemon=True)
    ticker.start()
    try:
        raw = _dispatch_transcribe(path, media)
    except ImportError:
        _update(job_id, status="failed", error="not configured",
                finished_at=_utcnow())
        return
    except Exception as e:
        msg = str(e) or type(e).__name__
        low = msg.lower()
        if "timeout" in low:
            err = "timeout"
        elif "memory" in low:
            err = "server memory limit"
        else:
            err = "failed"
        _update(job_id, status="failed", error=err,
                finished_at=_utcnow())
        log.exception("stt job %s failed: %s", job_id, type(e).__name__)
        return
    finally:
        stop_ticker(ticker)

    # QA-047: media hening -> whisper tiny berhalusinasi teks ('You') dan
    # worker menyimpannya sebagai transcript 'done'. Gate: tidak ada
    # segmen terdeteksi -> job gagal jujur, bukan transcript sampah.
    if not raw:
        _update(job_id, status="failed", error="no speech detected",
                finished_at=_utcnow())
        return

    segments = media.diarize(raw)
    db = SessionLocal()
    try:
        t = Transcript(user_id=user_id, file_id=file_id, segments=segments)
        db.add(t)
        db.flush()  # t.id (uuid default) only exists after flush
        job = db.get(SttJob, job_id)
        job.transcript_id = t.id
        job.status = "done"
        job.progress = 100
        job.eta_seconds = 0
        job.finished_at = _utcnow()
        db.add(job)
        db.commit()
    finally:
        db.close()


# ponytail: satu ticker aktif cukup (single-slot worker); dict kalau jadi multi-slot.
_tick_stop = threading.Event()


# ---- DEFEK B: STT in child process (OOM fix, EC2 t4g.small 1.8 GB) ----

STT_CHILD_MEM_MB_DEFAULT = 3500  # RLIMIT_AS = virtual; RSS small int8 ~1.1GB (1300 gagal di EC2)


def _child_mem_mb() -> int:
    try:
        return int(os.environ.get("STT_CHILD_MEM_MB", STT_CHILD_MEM_MB_DEFAULT))
    except ValueError:
        return STT_CHILD_MEM_MB_DEFAULT


def _child_timeout_seconds() -> int:
    """STT_MAX_SECONDS*2; test override via STT_CHILD_TIMEOUT (detik)."""
    try:
        return int(os.environ.get("STT_CHILD_TIMEOUT", 0)) or _max_seconds_env() * 2
    except ValueError:
        return _max_seconds_env() * 2


def _child_cmd(path: str) -> list[str]:
    """Perintah subproses STT. Override env STT_CHILD_CMD (stub test/ops)."""
    override = os.environ.get("STT_CHILD_CMD")
    if override:
        # ponytail: shell-style split cukup untuk stub test; shlex kalau path
        # berisi spasi jadi masalah nyata di field.
        import shlex

        return shlex.split(override) + [path]
    import sys

    cmd = [os.environ.get("STT_PYTHON", sys.executable), "-m", "app.stt_child", path]
    # Prod: child di scope cgroup sendiri (MemoryMax/MemorySwapMax terpisah dari
    # API). Opt-in via env, mis. STT_SCOPE_PROPS="MemoryMax=1000M MemorySwapMax=512M".
    props = os.environ.get("STT_SCOPE_PROPS", "").split()
    if props:
        pre = ["systemd-run", "--scope", "--quiet", "--collect"]
        for p in props:
            pre += ["-p", p]
        cmd = pre + ["--"] + cmd
    return cmd


def _dispatch_transcribe(path: str, media) -> list[dict]:
    """Swap point tetap: dev macOS mlx inline bila tersedia (cepat, aman RAM
    dev machine); selain itu subproses child — proses API tidak pernah
    memuat model whisper (DEFEK B OOM t4g.small).

    Test/ops patch media.transcribe_audio (monkeypatch) -> inline dipakai;
    STT_CHILD_CMD memilih stub child tanpa model.
    """
    # monkeypatch detector: bila transcribe_audio diganti dari original,
    # hormati stub test (jangan spawn child).
    if media.transcribe_audio is not _ORIGINAL_TRANSCRIBE:
        return media.transcribe_audio(path)
    try:
        import mlx_whisper  # noqa: F401 — dev macOS inline fast path

        return media.transcribe_audio(path)
    except ImportError:
        return _run_child_transcribe(path)


def _run_child_transcribe(path: str) -> list[dict]:
    """Jalankan STT di subproses; proses API tidak pernah memuat model.

    Model faster_whisper 'small' dimuat child -> RSS ~1.5 GB -> OOM-killer
    membunuh uvicorn di t4g.small (bug DEFEK B). Child exit setelah satu
    job sehingga memori kembali ke OS. Child mati/OOM/timeout -> exception
    -> job 'failed' (pesan 'server memory limit'/'timeout'), API tetap hidup.
    """
    cmd = _child_cmd(path)
    env = dict(os.environ)
    try:
        # RLIMIT_AS hanya Linux; macOS/CI tidak didukung (child tetap jalan).
        if hasattr(resource, "RLIMIT_AS") and os.uname().sysname == "Linux":
            # dipasang via preexec_fn di bawah (per-proses, bukan global)
            pass
    except Exception:
        pass

    def _limit():
        try:  # OOM-killer pilih child dulu, bukan API
            with open("/proc/self/oom_score_adj", "w") as f:
                f.write("1000")
        except OSError:
            pass
        if hasattr(resource, "RLIMIT_AS") and os.uname().sysname == "Linux":
            mem = _child_mem_mb() * 1024 * 1024
            try:
                resource.setrlimit(resource.RLIMIT_AS, (mem, mem))
            except (ValueError, OSError):
                pass

    timeout = _child_timeout_seconds()
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout,
            preexec_fn=_limit if os.uname().sysname == "Linux" else None,
            cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            env=env)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"stt child timeout after {timeout}s")
    except FileNotFoundError:
        # binary/interpreter child hilang: 'not configured', bukan crash data
        raise ImportError("stt child executable not found")
    if proc.returncode != 0:
        err = (proc.stderr or "").strip().splitlines()
        tail = err[-1][:200] if err else "no stderr"
        # MemoryError/RLIMIT_AS -> pesan jelas utk user
        if "MemoryError" in (proc.stderr or "") or proc.returncode == -9:
            raise RuntimeError("server memory limit")
        # backend chain kosong di child (semua ImportError) -> not configured
        if "ImportError" in (proc.stderr or "") or "ModuleNotFoundError" in (proc.stderr or ""):
            raise ImportError(f"stt child backend missing: {tail}")
        raise RuntimeError(f"stt child failed rc={proc.returncode}: {tail}")
    import json

    try:
        out = json.loads(proc.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise RuntimeError("stt child returned invalid JSON")
    segs = out.get("segments", [])
    # bentuk lama (list of segs) tetap didukung
    if isinstance(out, list):
        segs = out
    return [{"start": float(s.get("start", 0.0)), "end": float(s.get("end", 0.0)),
             "text": str(s.get("text", "")).strip()}
            for s in segs if str(s.get("text", "")).strip()]


def stop_ticker(t: threading.Thread) -> None:
    _tick_stop.set()
    t.join(timeout=2)


def _tick_progress(job_id: str, started, duration: float | None) -> None:
    while not _tick_stop.wait(1.0):
        elapsed = (_utcnow() - started).total_seconds()
        if duration and duration > 0:
            frac = min(elapsed / max(duration * _RTF, 1.0), 0.99)
            eta = max(int(duration * _RTF - elapsed), 0)
        else:
            # no duration known: creep towards 90% asymptotically
            frac = min(elapsed / (elapsed + 30.0), 0.9)
            eta = max(int(30.0 * (1.0 - frac)), 0)
        _update(job_id, progress=int(frac * 100), eta_seconds=eta)


def _recover_interrupted() -> None:
    """Startup: 'processing' jobs without a live worker in THIS process.

    File still on disk -> back to 'queued'; file gone -> 'failed' (safe:
    transcription of a missing file can never succeed)."""
    db = SessionLocal()
    try:
        rows = db.query(SttJob).filter(SttJob.status == "processing").all()
        for job in rows:
            if job.id in _jobs:
                continue  # this process owns it, thread still alive
            file_row = db.get(WorkspaceFile, job.file_id) if job.file_id else None
            path = file_row.storage_path if file_row else None
            if path and os.path.exists(path):
                job.status = "queued"
                job.error = None
            else:
                job.status = "failed"
                job.error = "not configured"
            job.progress = 0
        db.commit()
    finally:
        db.close()


def start_worker() -> None:
    global _thread
    with _lock:
        if _thread is not None and _thread.is_alive():
            return
        stop_event.clear()
        _tick_stop.clear()
        _recover_interrupted()
        _thread = threading.Thread(target=_worker_loop, daemon=True, name="studex-stt")
        _thread.start()


def stop_worker() -> None:
    stop_event.set()
    _tick_stop.set()
    global _thread
    with _lock:
        t = _thread
    if t is not None and t.is_alive():
        t.join(timeout=10)  # tests reload modules; a stale loop corrupts mappers


def _worker_loop() -> None:
    while not stop_event.wait(WORKER_POLL_INTERVAL):
        try:
            _claim_next()
        except Exception:  # noqa: BLE001 — worker never dies
            log.exception("stt worker iteration failed")
