#!/usr/bin/env python3
"""Smoke script for Wave 4 — walks M-A -> M-B -> M-C end to end.

External calls (ILMU, Whisper) mocked by default (offline-safe).
STUDX_LIVE=1 uses the real ILMU router for chat/matrix/summarize.
Run: python3 scripts/smoke_wave4.py
"""
from __future__ import annotations

import io
import os
import sys
import tempfile
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/smoke.db")
os.environ.setdefault("STUDX_WORKSPACE_DIR", f"{tempfile.mkdtemp()}/workspace")

import fitz  # noqa: E402
from docx import Document  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import init_db  # noqa: E402
from app.main import app  # noqa: E402
from tests.test_wave2 import mock_sources  # noqa: E402

LIVE = os.environ.get("STUDX_LIVE") == "1"

steps: list[tuple[str, bool, str]] = []


def step(name: str, ok: bool, detail: str = "") -> None:
    steps.append((name, ok, detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f" — {detail}" if detail else ""))


def tiny_pdf(pages: list[str]) -> bytes:
    doc = fitz.open()
    for text in pages:
        doc.new_page().insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


class _MP:
    def setattr(self, obj, name, value):
        setattr(obj, name, value)


def mock_ilmu(response: str):
    import app.chatpdf as chat_mod
    import app.matrix as matrix_mod
    import app.media as media_mod

    async def fake(messages, max_tokens=600):
        return response

    for mod in (chat_mod, matrix_mod, media_mod):
        _MP().setattr(mod, "ilmu_chat", fake)


def mock_whisper():
    import app.media as media_mod

    def fake(path):
        return [
            {"start": 0.0, "end": 2.0, "text": "Can you tell me about your research?"},
            {"start": 2.8, "end": 9.5, "text": "Yes, we studied machine learning in education"},
            {"start": 10.5, "end": 12.0, "text": "What sample did you use?"},
            {"start": 12.8, "end": 20.0, "text": "We surveyed 300 undergraduate students"},
        ]

    _MP().setattr(media_mod, "transcribe_audio", fake)


MATRIX_LLM = ("methodology: survey study\nsample: 300 students\n"
              "key_findings: strong effects\nresearch_gap: lacks longitudinal data")


def main() -> int:
    monkey = _MP()
    mock_sources(monkey)  # offline Semantic Scholar + OpenAlex
    if not LIVE:
        mock_ilmu("Offline answer.")
        mock_whisper()

    with TestClient(app) as client:
        init_db()
        email = f"w4-{uuid.uuid4().hex[:8]}@example.com"
        r = client.post("/api/auth/signup", json={"email": email, "password": "password123"})
        step("auth signup", r.status_code == 201)
        h = {"Authorization": f"Bearer {r.json()['token']}"}
        client.post("/api/profile", json={
            "field": "Computer Science", "research_topic": "machine learning in education",
            "level": "undergraduate",
        }, headers=h)

        # ---- M-A: research topic -> matrix -> save paper ----
        r = client.post("/api/research/start", json={"purpose": "literature_review"}, headers=h)
        tid = r.json()["id"]
        r = client.post(f"/api/research/{tid}/run", headers=h)
        step("M-A research run", r.status_code == 200)
        journals = [j for j in r.json()["journals"] if j["prisma_stage"] == "included"]
        step("M-A included papers", len(journals) >= 1, f"n={len(journals)}")

        if not LIVE:
            mock_ilmu(MATRIX_LLM)
        r = client.post("/api/literature/matrix", json={"topic_id": tid}, headers=h)
        ok = r.status_code == 200 and r.json()["row_source"] in ("llm", "cache", "mock")
        step("M-A matrix", ok, f"row_source={r.json().get('row_source')} rows={len(r.json().get('rows', []))}")
        r2 = client.post("/api/literature/matrix", json={"topic_id": tid}, headers=h)
        step("M-A matrix cache", r2.status_code == 200 and r2.json()["row_source"] in ("cache", "llm", "mock"))

        paper = journals[0]
        r = client.post("/api/files/save-paper", json={"paper_id": paper["id"]}, headers=h)
        ok = r.status_code == 201 and r.json()["kind"] in ("pdf", "txt")
        step("M-A save-paper", ok, f"kind={r.json().get('kind')} note={bool(r.json().get('note'))}")
        saved_fid = r.json()["file_id"]

        # ---- M-B: upload, merge, split, compress, convert, chat ----
        r = client.post("/api/files/upload", files={"file": ("a.pdf", tiny_pdf(["A1", "A2"]), "application/pdf")}, headers=h)
        a = r.json()["file_id"]
        r = client.post("/api/files/upload", files={"file": ("b.pdf", tiny_pdf(["B1"]), "application/pdf")}, headers=h)
        b = r.json()["file_id"]
        step("M-B upload x2", a and b)

        r = client.post("/api/pdf/merge", json={"file_ids": [a, b]}, headers=h)
        merged = r.json()["file_id"]
        out = client.get(r.json()["download_url"], headers=h)
        doc = fitz.open(stream=out.content, filetype="pdf")
        step("M-B merge (3 pages)", doc.page_count == 3)
        doc.close()

        r = client.post("/api/pdf/split", json={"file_id": merged, "pages": "1-3"}, headers=h)
        out = client.get(r.json()["download_url"], headers=h)
        doc = fitz.open(stream=out.content, filetype="pdf")
        step("M-B split 1-3", doc.page_count == 3, f"pages={doc.page_count}")
        doc.close()

        r = client.post("/api/pdf/compress", json={"file_id": merged, "level": "standard"}, headers=h)
        step("M-B compress", r.status_code == 200 and "before_bytes" in r.json(),
             f"{r.json().get('before_bytes')} -> {r.json().get('after_bytes')}")

        r = client.post("/api/pdf/convert", json={"file_id": merged, "target": "docx"}, headers=h)
        out = client.get(r.json()["download_url"], headers=h)
        d = Document(io.BytesIO(out.content))
        step("M-B convert docx", r.status_code == 200 and len(d.paragraphs) > 0)

        r = client.post("/api/pdf/convert", json={"file_id": merged, "target": "images"}, headers=h)
        step("M-B convert images", r.status_code == 200 and len(r.json()["file_ids"]) == 3)

        if not LIVE:
            mock_ilmu('Answer about education. [{"page": 1, "text": "A1"}]')
        r = client.post(f"/api/chat/pdf/{merged}", json={"question": "what is on page 1?"}, headers=h)
        ok = r.status_code == 200 and r.json()["citations"]
        step("M-B chat-with-pdf", ok, f"status={r.status_code} cites={len(r.json().get('citations', []))}")

        if not LIVE:
            mock_ilmu("terjemahan")
        r = client.post(f"/api/chat/pdf/{merged}/translate", json={"direction": "en_id", "page": 1}, headers=h)
        step("M-B translate", r.status_code == 200 and "translation" in r.json())

        # saved paper appears in My Library
        files = client.get("/api/files", headers=h).json()["files"]
        step("M-B my library has saved paper", any(f["id"] == saved_fid for f in files),
             f"files={len(files)}")

        # ---- M-C: transcribe, summarize, export ----
        r = client.post("/api/media/transcribe",
                        files={"file": ("iv.mp3", b"FAKEAUDIO", "audio/mpeg")}, headers=h)
        ok = r.status_code == 201 and r.json()["transcript_id"]
        step("M-C transcribe", ok, f"segments={len(r.json().get('segments', []))}")
        tid_m = r.json()["transcript_id"]
        speakers = {s["speaker"] for s in r.json().get("segments", [])}
        step("M-C diarization", speakers <= {"Interviewer", "Respondent", "Unknown"}, str(speakers))

        if not LIVE:
            mock_ilmu("EXECUTIVE SUMMARY: covers ML education research.\nKEY QUOTES:\n[00:02] we studied machine learning")
        r = client.post(f"/api/media/{tid_m}/summarize",
                        json={"actions": ["executive_summary", "key_quotes"]}, headers=h)
        step("M-C summarize", r.status_code == 200 and (r.json()["summary"] or r.json()["key_quotes"]))

        r = client.post(f"/api/media/{tid_m}/export", json={"format": "docx"}, headers=h)
        out = client.get(r.json()["download_url"], headers=h)
        d = Document(io.BytesIO(out.content))
        step("M-C export docx", r.status_code == 200 and len(d.paragraphs) > 0)

        # unauth
        r = client.get("/api/files")
        step("Auth: unauth 401", r.status_code == 401)

    print()
    failed = [s for s in steps if not s[1]]
    print(f"SUMMARY: {len(steps) - len(failed)}/{len(steps)} PASS" + (f", {len(failed)} FAIL" if failed else ""))
    for name, _, detail in failed:
        print(f"  FAILED: {name} ({detail})")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
