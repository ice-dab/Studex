"""DEFEK B (TASK-2026-12-03-BUGSITUDEX fix2): STT child process.

Dijalankan sebagai `python -m app.stt_child <media_path>` oleh
media_worker._run_child(). Memuat model whisper DI DALAM PROSES INI,
mengirim hasil (segments+language+text) sebagai satu JSON object ke stdout,
lalu exit — memori kembali ke OS, proses API tidak pernah memuat model.

Backend chain sama dengan media.transcribe_audio: mlx_whisper (dev macOS)
-> faster_whisper (CPU int8) -> openai-whisper. cpu_threads=2 untuk
faster_whisper (t4g.small 2 vCPU). RLIMIT_AS dipasang oleh parent
(Linux only, resource.setrlimit di worker); child tidak perlu set sendiri.
"""
from __future__ import annotations

import json
import os
import sys


def _segs(segments) -> list[dict]:
    return [
        {"start": float(getattr(s, "start", s.get("start", 0.0) if isinstance(s, dict) else 0.0)),
         "end": float(getattr(s, "end", s.get("end", 0.0) if isinstance(s, dict) else 0.0)),
         "text": str(getattr(s, "text", s.get("text", "")) if isinstance(s, dict) else "").strip()}
        for s in segments
        if str(getattr(s, "text", "") if not isinstance(s, dict) else s.get("text", "")).strip()
    ]


def transcribe_in_child(path: str) -> dict:
    """Return {'segments': [...], 'language': str, 'text': str}."""
    try:
        import mlx_whisper  # dev macOS fast path

        result = mlx_whisper.transcribe(path)
        segs = _segs(result.get("segments", []))
        return {"segments": segs, "language": result.get("language", "unknown"),
                "text": " ".join(s["text"] for s in segs)}
    except ImportError:
        pass
    try:
        from faster_whisper import WhisperModel

        model = WhisperModel(os.environ.get("STT_MODEL", "small"),
                             device=os.environ.get("STT_DEVICE", "cpu"),
                             compute_type="int8", cpu_threads=2)
        segments, info = model.transcribe(path)
        segs = _segs(segments)
        return {"segments": segs, "language": getattr(info, "language", "unknown") or "unknown",
                "text": " ".join(s["text"] for s in segs)}
    except (ImportError, RuntimeError, OSError):
        pass
    import whisper  # last resort: openai-whisper

    result = whisper.transcribe(path)
    segs = _segs(result.get("segments", []))
    return {"segments": segs, "language": result.get("language", "unknown"),
            "text": " ".join(s["text"] for s in segs)}


def main() -> int:
    if len(sys.argv) != 2:
        sys.stderr.write("usage: python -m app.stt_child <media_path>\n")
        return 2
    path = sys.argv[1]
    try:
        out = transcribe_in_child(path)
    except Exception as e:  # child crash = job failed di parent, API aman
        sys.stderr.write(f"stt_child error: {type(e).__name__}: {e}\n")
        return 1
    sys.stdout.write(json.dumps(out))
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
