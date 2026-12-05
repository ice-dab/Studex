"""TASK-2026-12-03-BUGSITUDEX BUG 3: STT backend chain mlx->faster-whisper->openai-whisper.

Monkeypatch-based unit tests: no real model load, no network.
"""
from __future__ import annotations

import builtins
import importlib
import shutil
import subprocess
import sys
import types

import pytest

import app.media as media_mod

SEGS = [
    {"start": 0.0, "end": 1.0, "text": "hello"},
    {"start": 1.5, "end": 3.0, "text": "world"},
]


@pytest.fixture()
def fresh_media(monkeypatch):
    """Reload app.media so module-level import state is clean per test.

    Teardown restores the ORIGINAL module object as the `media` attribute of
    the `app` package (monkeypatch restores the sys.modules entry itself);
    otherwise a stale attribute breaks later `importlib.reload(app.media)`.
    """
    original = importlib.import_module("app.media")
    monkeypatch.delitem(sys.modules, "app.media", raising=False)
    mod = importlib.import_module("app.media")
    yield mod
    import app as _app_pkg

    _app_pkg.media = original


def _block(name: str, monkeypatch):
    """Force `import name` to raise ImportError even if installed."""
    real_import = builtins.__import__

    def fake_import(nm, *a, **kw):
        if nm == name or nm.startswith(name + "."):
            raise ImportError(f"blocked {nm}")
        return real_import(nm, *a, **kw)

    monkeypatch.setattr(builtins, "__import__", fake_import)


def _stub_module(name: str, monkeypatch, **attrs):
    mod = types.ModuleType(name)
    for k, v in attrs.items():
        setattr(mod, k, v)
    monkeypatch.setitem(sys.modules, name, mod)
    return mod


# ---- backend chain: mlx unavailable -> faster_whisper used ----

def test_faster_whisper_used_when_mlx_missing(fresh_media, monkeypatch):
    _block("mlx_whisper", monkeypatch)
    calls = {}

    def fake_transcribe(path, **kw):
        calls["path"] = path
        segs = [types.SimpleNamespace(start=0.0, end=1.0, text="hi"),
                types.SimpleNamespace(start=1.0, end=2.0, text="  ")]
        return (segs, None)

    fw = _stub_module("faster_whisper", monkeypatch)
    fw.WhisperModel = lambda *a, **kw: types.SimpleNamespace(
        transcribe=lambda path, **kw: fake_transcribe(path))
    monkeypatch.setattr(fresh_media, "_FFMPEG", shutil.which("ffmpeg") or "/usr/bin/ffmpeg")

    out = fresh_media.transcribe_audio("x.wav")
    assert out == [{"start": 0.0, "end": 1.0, "text": "hi"}]
    assert calls["path"] == "x.wav"


def test_faster_whisper_model_load_failure_falls_back(monkeypatch, fresh_media):
    """RuntimeError during WhisperModel load -> fall through to openai-whisper."""
    _block("mlx_whisper", monkeypatch)

    def boom(*a, **kw):
        raise RuntimeError("model load failed")

    fw = _stub_module("faster_whisper", monkeypatch)
    fw.WhisperModel = boom
    ow = _stub_module("whisper", monkeypatch)
    ow.transcribe = lambda path, **kw: {"segments": SEGS}
    monkeypatch.setattr(fresh_media, "_FFMPEG", shutil.which("ffmpeg") or "/usr/bin/ffmpeg")

    out = fresh_media.transcribe_audio("x.wav")
    assert out == SEGS


def test_chain_uses_openai_whisper_when_both_missing(monkeypatch, fresh_media):
    _block("mlx_whisper", monkeypatch)
    _block("faster_whisper", monkeypatch)
    ow = _stub_module("whisper", monkeypatch)
    ow.transcribe = lambda path, **kw: {"segments": SEGS}
    monkeypatch.setattr(fresh_media, "_FFMPEG", shutil.which("ffmpeg") or "/usr/bin/ffmpeg")

    assert fresh_media.transcribe_audio("x.wav") == SEGS


def test_chain_all_missing_raises_importerror(monkeypatch, fresh_media):
    _block("mlx_whisper", monkeypatch)
    _block("faster_whisper", monkeypatch)
    _block("whisper", monkeypatch)
    monkeypatch.setattr(fresh_media, "_FFMPEG", shutil.which("ffmpeg") or "/usr/bin/ffmpeg")

    with pytest.raises(ImportError):
        fresh_media.transcribe_audio("x.wav")


def test_env_defaults_faster_whisper(monkeypatch, fresh_media):
    """STT_MODEL/STT_DEVICE env vars flow into WhisperModel ctor."""
    _block("mlx_whisper", monkeypatch)
    seen = {}

    def ctor(model, device="cpu", compute_type="int8"):
        seen.update(model=model, device=device, compute_type=compute_type)
        return types.SimpleNamespace(
            transcribe=lambda path, **kw: ([], None))

    fw = _stub_module("faster_whisper", monkeypatch)
    fw.WhisperModel = ctor
    monkeypatch.setattr(fresh_media, "_FFMPEG", shutil.which("ffmpeg") or "/usr/bin/ffmpeg")
    monkeypatch.setenv("STT_MODEL", "medium")
    monkeypatch.setenv("STT_DEVICE", "cpu")

    fresh_media.transcribe_audio("x.wav")
    assert seen["model"] == "medium"
    assert seen["device"] == "cpu"
    assert seen["compute_type"] == "int8"


# ---- mp4 -> ffmpeg wav extraction ----

def _make_dummy_mp4(path):
    """1s silent mp4; skip test if ffmpeg not on PATH."""
    if shutil.which("ffmpeg") is None:
        pytest.skip("ffmpeg not available")
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "1",
         "-c:a", "aac", str(path)],
        check=True, capture_output=True)


def test_mp4_extracts_wav16k_mono(monkeypatch, fresh_media, tmp_path):
    mp4 = tmp_path / "in.mp4"
    _make_dummy_mp4(mp4)

    received = {}

    def fake_transcribe(path, **kw):
        received["path"] = path
        return {"segments": SEGS}

    ow = _stub_module("whisper", monkeypatch)
    ow.transcribe = fake_transcribe
    _block("mlx_whisper", monkeypatch)
    _block("faster_whisper", monkeypatch)
    monkeypatch.setattr(fresh_media, "_FFMPEG", shutil.which("ffmpeg"))

    out = fresh_media.transcribe_audio(str(mp4))
    assert out == SEGS
    # transcribe got a wav, not the mp4; temp file cleaned up
    assert received["path"].endswith(".wav")
    assert received["path"] != str(mp4)
    import os
    assert not os.path.exists(received["path"])


def test_mp4_extraction_no_ffmpeg(monkeypatch, fresh_media, tmp_path):
    """No ffmpeg binary: fall back to transcribing the original file."""
    mp4 = tmp_path / "in.mp4"
    mp4.write_bytes(b"FAKEVIDEO")

    received = {}

    def fake_transcribe(path, **kw):
        received["path"] = path
        return {"segments": SEGS}

    ow = _stub_module("whisper", monkeypatch)
    ow.transcribe = fake_transcribe
    _block("mlx_whisper", monkeypatch)
    _block("faster_whisper", monkeypatch)
    monkeypatch.setattr(fresh_media, "_FFMPEG", None)

    out = fresh_media.transcribe_audio(str(mp4))
    assert out == SEGS
    assert received["path"] == str(mp4)


def test_audio_not_reencoded(monkeypatch, fresh_media, tmp_path):
    """wav/mp3 pass straight to whisper — no ffmpeg extraction."""
    wav = tmp_path / "in.wav"
    wav.write_bytes(b"RIFF")

    received = {}

    def fake_transcribe(path, **kw):
        received["path"] = path
        return {"segments": SEGS}

    ow = _stub_module("whisper", monkeypatch)
    ow.transcribe = fake_transcribe
    _block("mlx_whisper", monkeypatch)
    _block("faster_whisper", monkeypatch)
    monkeypatch.setattr(fresh_media, "_FFMPEG", shutil.which("ffmpeg"))

    fresh_media.transcribe_audio(str(wav))
    assert received["path"] == str(wav)
