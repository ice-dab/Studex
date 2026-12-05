# RUN_ID=1aac0fa4-f1a5-4cab-8909-50347ae51aad
"""DEFEK B (TASK-2026-12-03-BUGSITUDEX fix2): faster_whisper 'small' dimuat
dalam proses uvicorn (cache global) -> RSS ~1.5 GB -> OOM-killer di EC2
t4g.small (1.8 GB, ~0.8 GB dipakai API).

TDD: tulis test dulu (RED), fix di media_worker.py:
- STT jalan di SUBPROSES terpisah (python -m app.stt_child) yang memuat
  model, tulis hasil (teks+segmen+bahasa) JSON ke stdout, lalu EXIT —
  proses API TIDAK PERNAH memuat model.
- Subproses: cpu_threads=2, RLIMIT_AS = STT_CHILD_MEM_MB (default 3500, virtual)
  bila Linux, timeout = STT_MAX_SECONDS*2.
- Child mati/OOM/timeout -> job failed ('server memory limit'/'timeout'),
  worker lanjut job berikut, API hidup.
- transcribe_audio() tetap swap point (dev macOS mlx inline bila ada).
Backend chain mlx -> faster_whisper -> openai-whisper tetap di child.

Test stub subproses (no model load): env STT_CHILD_CMD memilih program
stub pengganti `python -m app.stt_child`.
"""
from __future__ import annotations

import importlib
import json
import os
import sys
import time
import types
from contextlib import ExitStack

import pytest
from fastapi.testclient import TestClient

SEGS = [
    {"start": 0.0, "end": 1.0, "text": "hello"},
    {"start": 1.5, "end": 3.0, "text": "world"},
]

CHILD_JSON = json.dumps({"segments": SEGS, "language": "en", "text": "hello world"})

_RELOAD_CHAIN = ("app.db", "app.deps", "app.workspace", "app.pdfstudio",
                 "app.media", "app.media_worker", "app.main")

STUB_OK = (
    "import json,sys\n"
    f"print({CHILD_JSON!r})\n"
)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("STUDEX_TEST_WORKER_FAST", "1")
    # stub sukses default: child tanpa model whisper (no ffmpeg needed)
    stub = os.path.join(os.path.dirname(__file__), "stt_child_stub.py")
    monkeypatch.setenv("STT_CHILD_CMD", f"{sys.executable} {stub}")
    monkeypatch.setitem(sys.modules, "mlx_whisper", None)  # paksa jalur child (macOS dev)

    for m in _RELOAD_CHAIN:
        importlib.reload(importlib.import_module(m))
    import app.main as main_mod

    with TestClient(main_mod.app) as tc:
        yield tc
    import app.media_worker as mw

    mw.stop_worker()
    monkeypatch.undo()
    for m in _RELOAD_CHAIN:
        importlib.reload(importlib.import_module(m))


def _auth(client: TestClient) -> dict:
    r = client.post("/api/auth/signup",
                    json={"email": "u1@t.co", "password": "pw12345678", "name": "U"})
    tok = r.json().get("token") or r.json().get("session", {}).get("token")
    return {"Authorization": f"Bearer {tok}"}


def _upload(client: TestClient, h: dict, content: bytes = b"RIFFfake") -> str:
    r = client.post("/api/files/upload", headers=h,
                    files={"file": ("a.wav", content, "audio/wav")})
    assert r.status_code in (200, 201), r.text
    return r.json()["file_id"]


def _wait_status(client: TestClient, h: dict, job_id: str, want: set,
                 timeout: float = 15.0):
    deadline = time.monotonic() + timeout
    last = None
    while time.monotonic() < deadline:
        last = client.get(f"/api/media/jobs/{job_id}", headers=h).json()
        if last.get("status") in want:
            return last
        time.sleep(0.05)
    return last


def _queue(client, h, fid):
    return client.post("/api/media/transcribe", headers=h,
                       params={"file_id": fid}).json()["job_id"]


# ---- RED 1: subproses stub sukses -> job done, segmen utuh ----

def test_child_stub_success(client):
    h = _auth(client)
    fid = _upload(client, h)
    job_id = _queue(client, h, fid)
    final = _wait_status(client, h, job_id, {"done", "failed"})
    assert final["status"] == "done", final
    # diarize menambah label speaker; bandingkan tanpa label
    plain = [{"start": s["start"], "end": s["end"], "text": s["text"]}
             for s in final["segments"]]
    assert plain == SEGS


# ---- RED 2: child crash (exit!=0) -> failed, worker lanjut job berikut ----

def test_child_crash_fails_job_worker_continues(client, tmp_path, monkeypatch):
    stub = tmp_path / "stt_crash.py"
    stub.write_text("import sys; sys.stderr.write('child boom'); sys.exit(3)\n")
    import app.media_worker as mw
    monkeypatch.setattr(mw, "_child_cmd",
                        lambda path: [sys.executable, str(stub), path])

    h = _auth(client)
    fid = _upload(client, h)
    j1 = _queue(client, h, fid)
    f1 = _wait_status(client, h, j1, {"done", "failed"})
    assert f1["status"] == "failed", f1
    assert "child" in (f1.get("error") or "").lower() or f1.get("error")

    # worker lanjut: ganti stub jalan sukses, job kedua done
    stub_ok = tmp_path / "stt_ok2.py"
    stub_ok.write_text(STUB_OK)
    monkeypatch.setattr(mw, "_child_cmd",
                        lambda path: [sys.executable, str(stub_ok), path])
    j2 = _queue(client, h, fid)
    f2 = _wait_status(client, h, j2, {"done", "failed"})
    assert f2["status"] == "done", f2


# ---- RED 3: timeout -> failed dengan pesan timeout ----

def test_child_timeout_fails(client, tmp_path, monkeypatch):
    stub = tmp_path / "stt_sleep.py"
    stub.write_text("import time; time.sleep(30)\n")
    import app.media_worker as mw
    monkeypatch.setattr(mw, "_child_cmd",
                        lambda path: [sys.executable, str(stub), path])
    monkeypatch.setenv("STT_CHILD_TIMEOUT", "1")

    h = _auth(client)
    fid = _upload(client, h)
    job_id = _queue(client, h, fid)
    final = _wait_status(client, h, job_id, {"done", "failed"}, timeout=20)
    assert final["status"] == "failed", final
    assert "timeout" in (final.get("error") or "").lower()


# ---- RED 4: faster_whisper TIDAK ter-import di proses utama ----

def test_faster_whisper_not_imported_in_main_process(client):
    import app.media_worker as mw
    h = _auth(client)
    fid = _upload(client, h)
    job_id = _queue(client, h, fid)
    final = _wait_status(client, h, job_id, {"done", "failed"})
    assert final["status"] == "done", final
    sys.modules.pop("faster_whisper", None)
    sys.modules.pop("app.stt_child", None)
    # jalankan satu job lagi lewat path child dan cek modul utama
    j2 = _queue(client, h, fid)
    _wait_status(client, h, j2, {"done", "failed"})
    assert "faster_whisper" not in sys.modules, "model backend ter-import di proses API"


# ---- unit: _child_cmd default membentuk perintah subproses ----

def test_child_cmd_default(monkeypatch):
    import app.media_worker as mw
    monkeypatch.delenv("STT_CHILD_CMD", raising=False)
    cmd = mw._child_cmd("/tmp/a.wav")
    assert any("stt_child" in tok for tok in cmd)
    assert "/tmp/a.wav" in cmd


def test_child_cmd_default_uses_current_interpreter(monkeypatch):
    # prod: child harus pakai venv yang menjalankan API, bukan python3 sistem
    import sys
    from app import media_worker as w
    monkeypatch.delenv("STT_CHILD_CMD", raising=False)
    monkeypatch.delenv("STT_PYTHON", raising=False)
    assert w._child_cmd("/x.wav")[0] == sys.executable


def test_child_mem_default_covers_virtual_address_space(monkeypatch):
    # EC2: RLIMIT_AS 1300MB -> aligned_alloc fail; 3500 OK (RSS asli ~1.1GB)
    from app import media_worker as w
    monkeypatch.delenv("STT_CHILD_MEM_MB", raising=False)
    assert w._child_mem_mb() >= 3000


def test_segs_keeps_text_from_objects_and_dicts():
    # faster-whisper memberi objek (bukan dict); bug prod: text jadi '' -> transkrip kosong
    from types import SimpleNamespace as N
    from app.stt_child import _segs
    out = _segs([N(start=0.0, end=2.0, text=" Selamat pagi."), {"start": 2, "end": 3, "text": "Halo"}, N(start=3, end=4, text="  ")])
    assert [x["text"] for x in out] == ["Selamat pagi.", "Halo"]
    assert out[0]["end"] == 2.0


def test_child_cmd_scope_opt_in(monkeypatch):
    import app.media_worker as mw
    monkeypatch.delenv("STT_CHILD_CMD", raising=False)
    monkeypatch.delenv("STT_SCOPE_PROPS", raising=False)
    assert mw._child_cmd("/x.wav")[0] != "systemd-run"
    monkeypatch.setenv("STT_SCOPE_PROPS", "MemoryMax=1000M MemorySwapMax=512M")
    cmd = mw._child_cmd("/x.wav")
    assert cmd[:3] == ["systemd-run", "--scope", "--quiet"]
    assert cmd[-3:-1] == ["-m", "app.stt_child"] and cmd[-1] == "/x.wav"
    assert "MemoryMax=1000M" in cmd and "MemorySwapMax=512M" in cmd
