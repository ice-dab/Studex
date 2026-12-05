"""Wave 4 M-C: Media Transcriber — Whisper transcription, 2-speaker diarization
(best-effort heuristic), ILMU summary + key quotes, docx/txt export.

Transcription backend: mlx_whisper (macOS) with fallback import to openai-whisper.
Tests monkeypatch `media.transcribe_audio` — no model load in CI.
"""
from __future__ import annotations

import asyncio
import os
import re
import shutil
import subprocess
import tempfile
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session as OrmSession

from .db import SessionLocal, Transcript, User
from .deps import current_user
from .models import (
    MediaExportRequest,
    SttJobResponse,
    SummarizeRequest,
    SummarizeResponse,
    ToolFileResponse,
    TranscribeResponse,
)
from .research import ilmu_chat
from . import workspace as ws
from .filetypes import AUDIO_EXTS, VIDEO_EXTS

router = APIRouter(prefix="/api/media", tags=["wave4"])

# M3: derive dari filetypes.py (single source, E-14).
MEDIA_EXTS = set(AUDIO_EXTS) | set(VIDEO_EXTS)  # from .filetypes

_FFMPEG = shutil.which("ffmpeg")

# Audio-only containers go straight to whisper; video (mp4) is decoded to
# 16kHz mono wav first because whisper expects raw audio, not a video file.
_AUDIO_EXTS = {"mp3", "wav", "m4a"}

_FFMPEG = shutil.which("ffmpeg")

def _extract_wav_16k_mono(src: str) -> str:
    """ffmpeg mp4 -> temp wav 16kHz mono. Caller must delete the temp file."""
    fd, tmp = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        subprocess.run(
            [_FFMPEG, "-y", "-i", src, "-ar", "16000", "-ac", "1", tmp],
            check=True, capture_output=True)
        return tmp
    except Exception:
        os.unlink(tmp)
        raise


def _segs(result) -> list[dict]:
    return [
        {"start": float(s.get("start", 0.0)), "end": float(s.get("end", 0.0)),
         "text": str(s.get("text", "")).strip()}
        for s in result.get("segments", []) if str(s.get("text", "")).strip()
    ]


def transcribe_audio(path: str) -> list[dict]:
    """Run Whisper on a media file -> [{start,end,text}]. Swappable in tests.

    Backend chain: mlx_whisper (macOS) -> faster_whisper (CPU int8, EC2
    deploy target) -> openai-whisper. ImportError moves to the next backend;
    RuntimeError/model-load failure on faster_whisper also falls through.
    """
    wav_tmp = None
    if _FFMPEG and os.path.splitext(path)[1].lstrip(".").lower() not in _AUDIO_EXTS:
        wav_tmp = _extract_wav_16k_mono(path)
        path = wav_tmp
    try:
        try:
            try:
                import mlx_whisper

                result = mlx_whisper.transcribe(path)
            except ImportError:
                try:
                    from faster_whisper import WhisperModel

                    model = WhisperModel(os.environ.get("STT_MODEL", "small"),
                                         device=os.environ.get("STT_DEVICE", "cpu"),
                                         compute_type="int8")
                    segments, _info = model.transcribe(path, vad_filter=True)
                    return _segs({"segments": [
                        {"start": s.start, "end": s.end, "text": s.text} for s in segments]})
                except (ImportError, RuntimeError, OSError):
                    import whisper

                    result = whisper.transcribe(path)
            return _segs(result)
        finally:
            if wav_tmp:
                os.unlink(wav_tmp)
    except FileNotFoundError:
        os.unlink(wav_tmp)
        raise


def diarize(segments: list[dict]) -> list[dict]:
    """Best-effort 2-speaker labeling (Interviewer/Respondent).

    Heuristic: segments are split into speaker turns at pause gaps (>1s) or
    wherever segment length flips short/long around the median (Q/A
    alternation). Long, non-question turns -> Respondent (monologue);
    short or question-like turns -> Interviewer. Runs of same-type segments
    stay grouped; odd leftovers get "Unknown". Deterministic, documented as
    best-effort per PRD risk table.
    """
    segs = [dict(s) for s in segments]
    n = len(segs)
    if n == 0:
        return segs

    # split into turns at gaps; a turn break also starts wherever the segment
    # length flips between "short" and "long" relative to the running median
    # (question/answer alternation even without big pauses)
    raw = [dict(s) for s in segments]
    segs = raw
    n = len(segs)
    if n == 0:
        return segs

    durs = [s["end"] - s["start"] for s in segs]
    med = sorted(durs)[n // 2]
    # speaker-type of a segment: question-like short turns vs monologue
    question_words = ("what", "why", "how", "tell", "could", "can", "apakah", "bagaimana", "mengapa")

    def seg_type(i: int) -> str:
        text = segs[i]["text"].lower()
        q = text.endswith("?") or any(w in text for w in question_words)
        return "interviewer" if (q or durs[i] < med) else "respondent"

    # group consecutive same-type segments into turns
    turns: list[list[int]] = [[0]]
    for i in range(1, n):
        gap = segs[i]["start"] - segs[i - 1]["end"]
        new_type = seg_type(i) != seg_type(i - 1)
        big_pause = gap > 1.0 and durs[i] > durs[i - 1] * 1.5
        if new_type or big_pause:
            turns.append([])
        turns[-1].append(i)

    def turn_len(t: list[int]) -> float:
        return sum(segs[i]["end"] - segs[i]["start"] for i in t)

    def label(t: list[int]) -> str:
        # whole turn labeled by its dominant segment type
        types = {seg_type(i) for i in t}
        if len(types) == 1:
            return "Interviewer" if "interviewer" in types else "Respondent"
        # mixed: long monologue turns -> Respondent, else Interviewer
        med_len = sorted(turn_len(x) for x in turns)[len(turns) // 2]
        return "Respondent" if turn_len(t) > med_len else "Interviewer"

    for t in turns:
        sp = label(t)
        for i in t:
            segs[i]["speaker"] = sp

    # QA-047: konsistensi label pembicara. Heuristik per-turn bisa
    # menghasilkan label sama berurutan ('Interviewer' dua kali) yang
    # mustahil dalam percakapan 2 pembicara bergantian, dan ekor kalimat
    # bisa salah diberikan. Perbaikan murah: enforce pergantian — bila dua
    # turn berurutan berlabel sama, turn yang LEBIH PANJANG di-flip
    # (monolog panjang = Respondent, tanya-jawab pendek = Interviewer).
    if len(turns) > 1:
        for k in range(1, len(turns)):
            prev_sp = segs[turns[k - 1][0]].get("speaker")
            cur = turns[k]
            cur_sp = segs[cur[0]].get("speaker")
            if prev_sp == cur_sp and cur_sp in ("Interviewer", "Respondent"):
                flip = "Respondent" if cur_sp == "Interviewer" else "Interviewer"
                # flip turn yang lebih panjang (lebih mungkin Respondent)
                long_k = k if turn_len(cur) > turn_len(turns[k - 1]) else k - 1
                for i in turns[long_k]:
                    segs[i]["speaker"] = flip
    return segs


@router.post("/transcribe", status_code=202, response_model=TranscribeResponse)
def transcribe(file: UploadFile | None = File(None), file_id: str | None = None,
               user: User = Depends(current_user)) -> TranscribeResponse:
    """Queue a background STT job. Never blocks: worker (media_worker.py)
    claims the job and runs media.transcribe_audio — the only swap point."""
    if file is not None and file_id is None:
        ext = ws.validate_ext(file.filename or "")
        if ext not in MEDIA_EXTS:
            raise HTTPException(status_code=400, detail="Not a media file")
        db: OrmSession = SessionLocal()
        try:
            row, _ = ws.save_file_handle(user.id, file, ext, name=file.filename or "",
                                         source="upload", db=db)
        finally:
            db.close()
        fid = row.id
    elif file_id is not None and file is None:
        db = SessionLocal()
        try:
            row = ws.owned_file(db, user.id, file_id)
        finally:
            db.close()
        if row.kind != "media":
            raise HTTPException(status_code=400, detail="Not a media file")
        fid = row.id
    else:
        raise HTTPException(status_code=400, detail="Provide either a media file or file_id")

    from .db import SttJob

    db = SessionLocal()
    try:
        job = SttJob(user_id=user.id, file_id=fid)
        db.add(job)
        db.commit()
        db.refresh(job)
        return TranscribeResponse(job_id=job.id)
    finally:
        db.close()


@router.get("/jobs/{job_id}", response_model=SttJobResponse)
def job_status(job_id: str, user: User = Depends(current_user)) -> SttJobResponse:
    from .db import SttJob

    db: OrmSession = SessionLocal()
    try:
        job = db.get(SttJob, job_id)
        if job is None or job.user_id != user.id:
            raise HTTPException(status_code=404, detail="Job not found")
        segments = None
        if job.status == "done" and job.transcript_id:
            t = db.get(Transcript, job.transcript_id)
            segments = (t.segments or []) if t else None
        return SttJobResponse(
            job_id=job.id, status=job.status, progress=job.progress,
            eta_seconds=job.eta_seconds, transcript_id=job.transcript_id,
            segments=segments, error=job.error)
    finally:
        db.close()


def _mmss(seconds: float) -> str:
    m, s = divmod(int(round(seconds)), 60)
    return f"{m:02d}:{s:02d}"


@router.post("/{transcript_id}/summarize", response_model=SummarizeResponse)
def summarize_transcript(transcript_id: str, req: SummarizeRequest,
                         user: User = Depends(current_user)) -> SummarizeResponse:
    db: OrmSession = SessionLocal()
    try:
        t = db.get(Transcript, transcript_id)
        if t is None or t.user_id != user.id:
            raise HTTPException(status_code=404, detail="Transcript not found")
        segs = t.segments or []
        if not segs:
            raise HTTPException(status_code=400, detail="Transcript has no segments")
        lines = [
            f"[{_mmss(s['start'])}] {s.get('speaker', 'Unknown')}: {s['text']}"
            for s in segs
        ]
        system = (
            "You are an interview analyst. The user message contains a timestamped, "
            "speaker-labeled interview transcript. "
            "Depending on the requested actions, return: for executive_summary, a 4-6 "
            "sentence executive summary; for key_quotes, 3-5 notable verbatim quotes "
            "formatted as '[mm:ss] quote text' using the transcript timestamps. "
            "Do not invent quotes or timestamps."
        )
        from .prompt_guard import guard_system_user

        transcript = "\n".join(lines)[:12000]
        system, user_msg = guard_system_user(
            system, transcript, f"Requested actions: {', '.join(req.actions)}\n\n")
        try:
            answer = asyncio.run(ilmu_chat([
                {"role": "system", "content": system},
                {"role": "user", "content": user_msg},
            ], max_tokens=800))
        except Exception as e:
            raise HTTPException(status_code=503, detail=f"ILMU unavailable: {type(e).__name__}")

        summary: str | None = None
        quotes: list[str] = []
        if "executive_summary" in req.actions:
            m = re.search(r"(?is)EXECUTIVE SUMMARY:?\s*(.*?)(?:KEY QUOTES:|$)", answer)
            summary = (m.group(1) if m else answer).strip() or None
        if "key_quotes" in req.actions:
            quotes = re.findall(r"\[\d{2}:\d{2}\][^\n]+", answer)
            if not quotes:
                quotes = [
                    f"[{_mmss(s['start'])}] {s['text']}"
                    for s in segs if s.get("speaker") == "Respondent"
                ][:5]
        # store on the transcript row
        t.summary = summary if summary is not None else t.summary
        t.key_quotes = quotes if quotes else t.key_quotes
        db.commit()
        return SummarizeResponse(summary=summary, key_quotes=quotes)
    finally:
        db.close()


@router.post("/{transcript_id}/export", response_model=ToolFileResponse)
def export_transcript(transcript_id: str, req: MediaExportRequest,
                      user: User = Depends(current_user)) -> ToolFileResponse:
    db: OrmSession = SessionLocal()
    try:
        t = db.get(Transcript, transcript_id)
        if t is None or t.user_id != user.id:
            raise HTTPException(status_code=404, detail="Transcript not found")
        segs = t.segments or []
        lines = [f"[{_mmss(s['start'])}] {s.get('speaker', 'Unknown')}: {s['text']}"
                 for s in segs]
        text = "\n".join(lines)
        if t.summary:
            text = f"EXECUTIVE SUMMARY\n{t.summary}\n\nTRANSCRIPT\n{text}"
        if t.key_quotes:
            text += "\n\nKEY QUOTES\n" + "\n".join(t.key_quotes)

        if req.format == "txt":
            row = ws.save_bytes(user.id, text.encode(), "txt", name="transcript.txt",
                                source="generated", db=db)
        else:
            import io

            from docx import Document

            d = Document()
            d.add_heading("Interview Transcript", 0)
            if t.summary:
                d.add_heading("Executive Summary", 1)
                d.add_paragraph(t.summary)
            if t.key_quotes:
                d.add_heading("Key Quotes", 1)
                for q in t.key_quotes:
                    d.add_paragraph(q, style="List Bullet")
            d.add_heading("Transcript", 1)
            for line in lines:
                m = re.match(r"(\[[\d:]+\]) (\w+): (.*)", line)
                if m:
                    p = d.add_paragraph()
                    p.add_run(f"{m.group(1)} {m.group(2)}: ").bold = True
                    p.add_run(m.group(3))
                else:
                    d.add_paragraph(line)
            buf = io.BytesIO()
            d.save(buf)
            row = ws.save_bytes(user.id, buf.getvalue(), "docx", name="transcript.docx",
                                source="generated", db=db)
        return ToolFileResponse(file_id=row.id, download_url=ws.download_url(row.id))
    finally:
        db.close()
