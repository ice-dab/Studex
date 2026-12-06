"""Wave 4 tests (M-A/M-B/M-C): offline, ILMU mocked, Whisper monkeypatched.

Real tiny PDFs generated in-test with PyMuPDF; docx reopened with python-docx.
"""
from __future__ import annotations

import io
import os
import uuid

import fitz
import pytest
from docx import Document
from fastapi.testclient import TestClient

os.environ.setdefault("ILMU_MODEL", "il/ilmu-glm-5.3")

from app.db import DEFAULT_DB  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    import importlib

    import app.db as db_mod
    importlib.reload(db_mod)
    # workspace module caches nothing, but pdfstudio/chatpdf/media/matrix hold
    # SessionLocal refs -> reload them too so they use the fresh db_mod
    import app.deps as deps_mod
    importlib.reload(deps_mod)
    import app.workspace as ws_mod
    importlib.reload(ws_mod)
    import app.pdfstudio as pdf_mod
    importlib.reload(pdf_mod)
    import app.chatpdf as chat_mod
    importlib.reload(chat_mod)
    import app.media as media_mod
    importlib.reload(media_mod)
    import app.matrix as matrix_mod
    importlib.reload(matrix_mod)
    # K1/QA-022 -n auto flaky: modul route ber-ORM (projects, research,
    # sources, advisor, paper_ai, synthesis, discovery) TIDAK di-reload —
    # mereka memegang kelas dari registry app.db LAMA; registry lama adalah
    # weak-registry, setelah GC kelas hilang -> mapper configure KeyError
    # 'Profile' (sqlalchemy). Samakan dengan RELOAD_MODULES test_w19.
    for m in ("projects", "research", "sources", "advisor", "paper_ai",
              "synthesis", "discovery", "account", "me"):
        importlib.reload(importlib.import_module(f"app.{m}"))
    # QA-021: research_assistant holds a SessionLocal ref; without a reload a
    # second test in the same process gets the stale DB -> 404 File not found
    import app.research_assistant as ra_mod
    importlib.reload(ra_mod)
    # K1/QA-022: autopilot worker loop thread juga memegang SessionLocal ref
    # (stale DB saat fixture reload) — samakan pola J1: stop + join sebelum
    # reload, main startup restart via TestClient lifespan.
    import app.autopilot_worker as aw_mod
    aw_mod.stop_worker()
    import app.media_worker as mw_mod
    importlib.reload(mw_mod)
    monkeypatch.setenv("STUDEX_TEST_WORKER_FAST", "1")
    import app.main as main_mod
    importlib.reload(main_mod)
    with TestClient(main_mod.app) as c:  # startup runs init_db
        yield c
    mw_mod.stop_worker()


MOCK_EMAIL = "wave4@example.com"
MOCK_PASSWORD = "password123"


def signup(client) -> dict:
    r = client.post("/api/auth/signup", json={"email": MOCK_EMAIL, "password": MOCK_PASSWORD, "name": "W4"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def tiny_pdf(pages: list[str]) -> bytes:
    doc = fitz.open()
    for text in pages:
        page = doc.new_page()
        page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def upload_pdf(client, h, pages: list[str], name="doc.pdf") -> str:
    r = client.post("/api/files/upload", files={"file": (name, tiny_pdf(pages), "application/pdf")}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["file_id"]


# ---- upload validation ----

def test_upload_ok_and_list(client):
    h = signup(client)
    fid = upload_pdf(client, h, ["hello world page one"])
    r = client.get("/api/files", headers=h)
    assert r.status_code == 200
    files = r.json()["files"]
    assert any(f["id"] == fid and f["kind"] == "pdf" and f["source"] == "upload" for f in files)


def test_upload_too_large_413(client):
    h = signup(client)
    big = b"%PDF-1.4\n" + b"0" * (26 * 1024 * 1024)
    r = client.post("/api/files/upload", files={"file": ("big.pdf", big, "application/pdf")}, headers=h)
    assert r.status_code == 413, r.text


def test_upload_bad_ext_400(client):
    h = signup(client)
    r = client.post("/api/files/upload", files={"file": ("evil.exe", b"MZ...", "application/octet-stream")}, headers=h)
    assert r.status_code == 400, r.text


def test_upload_path_traversal_sanitized(client, tmp_path):
    h = signup(client)
    r = client.post("/api/files/upload", files={"file": ("../evil.sh", b"#!/bin/sh\n", "text/plain")}, headers=h)
    assert r.status_code == 400  # .sh not in allowlist -> rejected
    # traversal with allowed ext: stored file must have no slash anywhere
    r = client.post("/api/files/upload", files={"file": ("../../evil.txt", b"data", "text/plain")}, headers=h)
    assert r.status_code == 201, r.text
    fid = r.json()["file_id"]
    # find stored file on disk
    ws_root = tmp_path / "workspace"
    stored = list(ws_root.rglob("*.txt"))
    assert stored
    for p in stored:
        assert ".." not in p.name and "/" not in p.name
    r = client.get("/api/files", headers=h)
    row = [f for f in r.json()["files"] if f["id"] == fid][0]
    assert "/" not in row["name"] and ".." not in row["name"]


def test_download_ownership(client):
    h = signup(client)
    fid = upload_pdf(client, h, ["page one"])
    r = client.get(f"/api/files/download/{fid}", headers=h)
    assert r.status_code == 200
    assert r.content[:5] == b"%PDF-"
    # second user cannot download
    r2 = client.post("/api/auth/signup", json={"email": "other@example.com", "password": "password123"})
    h2 = {"Authorization": f"Bearer {r2.json()['token']}"}
    assert client.get(f"/api/files/download/{fid}", headers=h2).status_code == 404


# ---- pdf toolkit ----

def test_merge(client):
    h = signup(client)
    a = upload_pdf(client, h, ["A page 1", "A page 2"], name="a.pdf")
    b = upload_pdf(client, h, ["B page 1"], name="b.pdf")
    r = client.post("/api/pdf/merge", json={"file_ids": [a, b]}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    out = client.get(body["download_url"], headers=h)
    assert out.status_code == 200
    doc = fitz.open(stream=out.content, filetype="pdf")
    assert doc.page_count == 3
    doc.close()


def test_merge_needs_two_422(client):
    h = signup(client)
    a = upload_pdf(client, h, ["one"])
    r = client.post("/api/pdf/merge", json={"file_ids": [a]}, headers=h)
    assert r.status_code == 422


def test_merge_unknown_file_404(client):
    h = signup(client)
    r = client.post("/api/pdf/merge", json={"file_ids": ["a" * 32, "b" * 32]}, headers=h)
    assert r.status_code == 404


def test_split_exact_pages(client):
    h = signup(client)
    fid = upload_pdf(client, h, [f"page {i} text" for i in range(1, 11)])
    r = client.post("/api/pdf/split", json={"file_id": fid, "pages": "1-3,7"}, headers=h)
    assert r.status_code == 200, r.text
    out = client.get(r.json()["download_url"], headers=h)
    doc = fitz.open(stream=out.content, filetype="pdf")
    assert doc.page_count == 4
    texts = [p.get_text() for p in doc]
    assert "page 1" in texts[0] and "page 3" in texts[2] and "page 7" in texts[3]
    assert all("page 4" not in t for t in texts)
    doc.close()


def test_split_bad_range_400(client):
    h = signup(client)
    fid = upload_pdf(client, h, ["only one page"])
    for pages in ("0", "1-99", "5-2", "abc", "1,x"):
        r = client.post("/api/pdf/split", json={"file_id": fid, "pages": pages}, headers=h)
        assert r.status_code == 400, (pages, r.text)


def test_split_unknown_404(client):
    h = signup(client)
    r = client.post("/api/pdf/split", json={"file_id": "f" * 32, "pages": "1"}, headers=h)
    assert r.status_code == 404


def test_compress(client):
    h = signup(client)
    fid = upload_pdf(client, h, [f"page {i}" for i in range(1, 6)])
    r = client.post("/api/pdf/compress", json={"file_id": fid, "level": "standard"}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert isinstance(body["before_bytes"], int) and body["before_bytes"] > 0
    assert isinstance(body["after_bytes"], int) and body["after_bytes"] > 0
    out = client.get(body["download_url"], headers=h)
    doc = fitz.open(stream=out.content, filetype="pdf")
    assert doc.page_count == 5
    doc.close()
    # light level just resaves
    r = client.post("/api/pdf/compress", json={"file_id": fid, "level": "light"}, headers=h)
    assert r.status_code == 200
    r = client.post("/api/pdf/compress", json={"file_id": fid, "level": "extreme"}, headers=h)
    assert r.status_code == 422


def test_convert_txt_docx_images(client):
    h = signup(client)
    fid = upload_pdf(client, h, ["alpha beta gamma", "delta epsilon"])
    # txt
    r = client.post("/api/pdf/convert", json={"file_id": fid, "target": "txt"}, headers=h)
    assert r.status_code == 200, r.text
    out = client.get(r.json()["download_url"], headers=h)
    assert b"alpha" in out.content
    # docx: reopenable by python-docx
    r = client.post("/api/pdf/convert", json={"file_id": fid, "target": "docx"}, headers=h)
    assert r.status_code == 200, r.text
    out = client.get(r.json()["download_url"], headers=h)
    d = Document(io.BytesIO(out.content))
    assert any("alpha" in p.text for p in d.paragraphs)
    # images: PNGs openable by pymupdf
    r = client.post("/api/pdf/convert", json={"file_id": fid, "target": "images"}, headers=h)
    assert r.status_code == 200, r.text
    ids = r.json()["file_ids"]
    assert len(ids) == 2
    for i in ids:
        img = client.get(f"/api/files/download/{i}", headers=h)
        pix_doc = fitz.open(stream=img.content, filetype="png")
        assert pix_doc.page_count == 1
        pix_doc.close()
    # bad target
    r = client.post("/api/pdf/convert", json={"file_id": fid, "target": "pptx"}, headers=h)
    assert r.status_code == 422


def test_convert_images_to_pdf(client):
    h = signup(client)
    # upload a PNG (kind=image)
    pix = fitz.open()
    page = pix.new_page(width=200, height=100)
    page.insert_text((20, 50), "IMG")
    png = page.get_pixmap().tobytes("png")
    pix.close()
    r = client.post("/api/files/upload", files={"file": ("img.png", png, "image/png")}, headers=h)
    assert r.status_code == 201
    assert r.json()["kind"] == "image"
    img_id = r.json()["file_id"]
    r = client.post("/api/pdf/convert", json={"file_id": img_id, "target": "pdf"}, headers=h)
    assert r.status_code == 200, r.text
    out = client.get(r.json()["download_url"], headers=h)
    doc = fitz.open(stream=out.content, filetype="pdf")
    assert doc.page_count == 1
    doc.close()
    # pdf target on a pdf input -> 400
    fid = upload_pdf(client, h, ["x"])
    r = client.post("/api/pdf/convert", json={"file_id": fid, "target": "pdf"}, headers=h)
    assert r.status_code == 400


# ---- chat with pdf (ILMU mocked) ----

def _mock_ilmu(monkeypatch, response_fn):
    import app.chatpdf as chat_mod
    import app.matrix as matrix_mod
    import app.media as media_mod

    async def fake(messages, max_tokens=600):
        return response_fn(messages)

    monkeypatch.setattr(chat_mod, "ilmu_chat", fake)
    monkeypatch.setattr(matrix_mod, "ilmu_chat", fake)
    monkeypatch.setattr(media_mod, "ilmu_chat", fake)
    # research.py's ilmu_chat is a different binding; also patch for safety
    import app.research as res_mod
    monkeypatch.setattr(res_mod, "ilmu_chat", fake)
    return fake


def test_chat_pdf_citations_postvalidated(client, monkeypatch):
    h = signup(client)
    pages = [f"page {i} content" for i in range(1, 6)]
    pages[3] = "page 4 content about photosynthesis in chloroplasts"
    fid = upload_pdf(client, h, pages)

    captured = []

    def resp(messages):
        captured.append(messages)
        # model returns a citation for a REAL page with a real snippet,
        # plus a bogus page 99 and a snippet not from any page
        return (
            "Photosynthesis occurs in chloroplasts. "
            '[{"page": 4, "text": "content about photosynthesis"}, '
            '{"page": 99, "text": "bogus"}, '
            '{"page": 1, "text": "zzz not present anywhere"}]'
        )

    _mock_ilmu(monkeypatch, resp)
    r = client.post(f"/api/chat/pdf/{fid}", json={"question": "what is page 4 about?"}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert "photosynthesis" in body["answer"].lower()
    pages_cited = [c["page"] for c in body["citations"]]
    assert 4 in pages_cited
    assert 99 not in pages_cited
    for c in body["citations"]:
        assert 1 <= c["page"] <= 5
        assert c["text"].lower() in " ".join(pages).lower()
    # prompt structure: system + user
    assert [m["role"] for m in captured[0]] == ["system", "user"]


def test_chat_pdf_citation_fallback(client, monkeypatch):
    h = signup(client)
    fid = upload_pdf(client, h, ["uniquekeyword alpha", "page two text"])
    # model returns no valid citations at all
    _mock_ilmu(monkeypatch, lambda m: "Answer without citations.")
    r = client.post(f"/api/chat/pdf/{fid}", json={"question": "uniquekeyword?"}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["citations"], "fallback citation missing"
    c = body["citations"][0]
    assert c["page"] == 1  # top-scored page
    assert "uniquekeyword" in c["text"].lower()


def test_chat_pdf_ilmu_down_503(client, monkeypatch):
    h = signup(client)
    fid = upload_pdf(client, h, ["some text"])

    async def boom(messages, max_tokens=600):
        raise RuntimeError("ilmu down")

    import app.chatpdf as chat_mod
    monkeypatch.setattr(chat_mod, "ilmu_chat", boom)
    r = client.post(f"/api/chat/pdf/{fid}", json={"question": "anything"}, headers=h)
    assert r.status_code == 503
    assert "detail" in r.json()


def test_chat_pdf_unknown_file_404(client, monkeypatch):
    h = signup(client)
    _mock_ilmu(monkeypatch, lambda m: "x")
    r = client.post(f"/api/chat/pdf/{'a' * 32}", json={"question": "q"}, headers=h)
    assert r.status_code == 404


def test_translate_direction_validation(client, monkeypatch):
    h = signup(client)
    fid = upload_pdf(client, h, ["academic text"])
    _mock_ilmu(monkeypatch, lambda m: "teks akademik")
    r = client.post(f"/api/chat/pdf/{fid}/translate", json={"direction": "xx_yy"}, headers=h)
    assert r.status_code == 422
    r = client.post(f"/api/chat/pdf/{fid}/translate", json={"direction": "en_id", "page": 1}, headers=h)
    assert r.status_code == 200
    assert r.json()["translation"] == "teks akademik"
    r = client.post(f"/api/chat/pdf/{fid}/translate", json={"direction": "en_id", "page": 9}, headers=h)
    assert r.status_code == 400


def test_eli5(client, monkeypatch):
    h = signup(client)
    fid = upload_pdf(client, h, ["", "complicated jargon about statistics"])
    _mock_ilmu(monkeypatch, lambda m: "simple explanation")
    r = client.post(f"/api/chat/pdf/{fid}", json={"question": "explain", "action": "eli5", "page": 2}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["answer"] == "simple explanation"
    assert body["citations"] and body["citations"][0]["page"] == 2
    r = client.post(f"/api/chat/pdf/{fid}", json={"question": "x", "action": "eli9"}, headers=h)
    assert r.status_code == 422


# ---- media transcriber (whisper monkeypatched) ----

FIXTURE_SEGMENTS = [
    {"start": 0.0, "end": 2.0, "text": "Can you tell me about your research?"},
    {"start": 2.8, "end": 9.5, "text": "Yes, we studied machine learning in education for two years and found strong effects"},
    {"start": 10.5, "end": 12.0, "text": "What sample did you use?"},
    {"start": 12.8, "end": 20.0, "text": "We surveyed 300 undergraduate students across three universities and ran regressions"},
]


def _mock_whisper(monkeypatch, segments=FIXTURE_SEGMENTS):
    import app.media as media_mod

    def fake(path):
        return [dict(s) for s in segments]

    monkeypatch.setattr(media_mod, "transcribe_audio", fake)


import time


def _wait_job(client, h, job_id, timeout=15.0):
    """Poll job status until done/failed (background queue contract)."""
    deadline = time.monotonic() + timeout
    last = None
    while time.monotonic() < deadline:
        last = client.get(f"/api/media/jobs/{job_id}", headers=h).json()
        if last.get("status") in ("done", "failed"):
            return last
        time.sleep(0.05)
    return last


def test_transcribe_creates_transcript(client, monkeypatch):
    h = signup(client)
    _mock_whisper(monkeypatch)
    r = client.post("/api/media/transcribe", files={"file": ("interview.mp3", b"FAKEAUDIO" * 100, "audio/mpeg")}, headers=h)
    assert r.status_code == 202, r.text
    job = _wait_job(client, h, r.json()["job_id"])
    assert job["status"] == "done", job
    assert job["transcript_id"]
    assert len(job["segments"]) == 4
    for s in job["segments"]:
        assert set(s) >= {"start", "end", "text", "speaker"}
        assert s["speaker"] in ("Interviewer", "Respondent", "Unknown")
    # diarization: short question-like turns -> Interviewer at least once
    speakers = {s["speaker"] for s in job["segments"]}
    assert "Interviewer" in speakers and "Respondent" in speakers


def test_transcribe_bad_ext_400(client, monkeypatch):
    h = signup(client)
    _mock_whisper(monkeypatch)
    r = client.post("/api/media/transcribe", files={"file": ("note.txt", b"text", "text/plain")}, headers=h)
    assert r.status_code == 400


def test_transcribe_via_file_id(client, monkeypatch):
    h = signup(client)
    _mock_whisper(monkeypatch)
    r = client.post("/api/files/upload", files={"file": ("iv.mp4", b"FAKEVID" * 100, "video/mp4")}, headers=h)
    assert r.status_code == 201
    fid = r.json()["file_id"]
    r = client.post(f"/api/media/transcribe?file_id={fid}", headers=h)
    assert r.status_code == 202, r.text
    job = _wait_job(client, h, r.json()["job_id"])
    assert job["status"] == "done", job
    assert job["transcript_id"]


def test_summarize_stores_and_formats(client, monkeypatch):
    h = signup(client)
    _mock_whisper(monkeypatch)
    r = client.post("/api/media/transcribe", files={"file": ("iv.mp3", b"FAKE", "audio/mpeg")}, headers=h)
    job = _wait_job(client, h, r.json()["job_id"])
    tid = job["transcript_id"]

    _mock_ilmu(monkeypatch, lambda m: (
        "EXECUTIVE SUMMARY: The interview covers ML in education research.\n\n"
        "KEY QUOTES:\n[00:02] Yes, we studied machine learning in education\n[12:xx] bad"
    ))
    r = client.post(f"/api/media/{tid}/summarize", json={"actions": ["executive_summary", "key_quotes"]}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert "ML in education" in body["summary"]
    quotes = body["key_quotes"]
    assert any(q.startswith("[00:0") for q in quotes)

    # stored on the row: export includes it
    _mock_ilmu(monkeypatch, lambda m: "unused")
    r = client.post(f"/api/media/{tid}/export", json={"format": "docx"}, headers=h)
    assert r.status_code == 200, r.text
    out = client.get(r.json()["download_url"], headers=h)
    d = Document(io.BytesIO(out.content))
    text = "\n".join(p.text for p in d.paragraphs)
    assert "EXECUTIVE SUMMARY" in text or "Executive Summary" in text
    assert "Interviewer" in text or "Respondent" in text


def test_media_export_txt(client, monkeypatch):
    h = signup(client)
    _mock_whisper(monkeypatch)
    r = client.post("/api/media/transcribe", files={"file": ("iv.wav", b"FAKE", "audio/wav")}, headers=h)
    job = _wait_job(client, h, r.json()["job_id"])
    tid = job["transcript_id"]
    r = client.post(f"/api/media/{tid}/export", json={"format": "txt"}, headers=h)
    assert r.status_code == 200
    out = client.get(r.json()["download_url"], headers=h)
    assert b"TRANSCRIPT" in out.content or b"Interviewer" in out.content


def test_summarize_unknown_404(client):
    h = signup(client)
    r = client.post(f"/api/media/{'a' * 32}/summarize", json={"actions": ["executive_summary"]}, headers=h)
    assert r.status_code == 404


# ---- literature matrix ----

def _make_topic_with_journals(client, h, monkeypatch, included=2):
    """Create a completed topic with included papers (offline sources)."""
    import app.sources as src

    # profile required by /api/research/start
    r = client.post("/api/profile", json={
        "field": "Computer Science", "department": "Education Technology",
        "research_topic": "machine learning in education", "level": "undergraduate",
    }, headers=h)
    assert r.status_code == 200, r.text

    papers = [
        src.Paper(id=f"p{i}", title=f"Paper {i} on machine learning education computer science",
                  authors=[f"Author {i}"], year=2022, citation_count=100,
                  doi=f"10.1/p{i}", source_url=f"https://example.org/paper{i}.pdf",
                  journal="Journal of Testing", publisher="TestPub")
        for i in range(1, included + 1)
    ]

    async def fake_ss(query, limit):
        return papers

    async def fake_oa(query, limit, language=None):
        return []

    async def fake_cr(query, limit):
        # RUN_ID f589d790: crossref select fix membuat fetcher ini benar-benar
        # jalan (dulu 400 diam-diam) — mock supaya test tetap offline.
        return []

    async def fake_core(query, limit):
        # srcfix-20261206-owl: fix language dict membuat _fetch_core hidup —
        # tanpa mock ini test melakukan network call live.
        return []

    monkeypatch.setattr(src, "_fetch_semantic_scholar", fake_ss)
    monkeypatch.setattr(src, "_fetch_openalex", fake_oa)
    monkeypatch.setattr(src, "_fetch_crossref", fake_cr)
    monkeypatch.setattr(src, "_fetch_core", fake_core)
    monkeypatch.setattr(src, "_get_cache", lambda key: None)

    r = client.post("/api/research/start", json={"purpose": "literature_review"}, headers=h)
    assert r.status_code == 201, r.text
    tid = r.json()["id"]
    r = client.post(f"/api/research/{tid}/run", headers=h)
    assert r.status_code == 200, r.text
    return tid, r.json()["journals"]


def test_matrix_llm_rows_then_cache(client, monkeypatch):
    h = signup(client)
    tid, journals = _make_topic_with_journals(client, h, monkeypatch, included=2)
    included = [j for j in journals if j["prisma_stage"] == "included"]
    assert included, "no included journals"

    calls = []

    def resp(messages):
        calls.append(messages)
        return ("methodology: survey study\nsample: 300 students\n"
                "key_findings: strong effects\nresearch_gap: lacks longitudinal data")

    mock = _mock_ilmu(monkeypatch, resp)
    r = client.post("/api/literature/matrix", json={"topic_id": tid}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["row_source"] == "llm"
    assert len(body["rows"]) == len(included)
    row = body["rows"][0]
    assert set(row) == {"paper_id", "title", "authors", "badge", "methodology",
                        "sample", "key_findings", "research_gap"}
    assert row["methodology"] == "survey study"
    assert row["paper_id"] == included[0]["id"]
    first_calls = len(calls)

    # second call served from cache: no extra ILMU calls
    r2 = client.post("/api/literature/matrix", json={"topic_id": tid}, headers=h)
    assert r2.status_code == 200
    assert r2.json()["row_source"] == "cache"
    assert r2.json()["rows"] == body["rows"]
    assert len(calls) == first_calls


def test_matrix_ilmu_failure_mock_rows(client, monkeypatch):
    h = signup(client)
    tid, journals = _make_topic_with_journals(client, h, monkeypatch, included=2)

    async def boom(messages, max_tokens=600):
        raise RuntimeError("ilmu down")

    import app.matrix as matrix_mod
    monkeypatch.setattr(matrix_mod, "ilmu_chat", boom)
    r = client.post("/api/literature/matrix", json={"topic_id": tid}, headers=h)
    assert r.status_code == 200, r.text  # never 500
    body = r.json()
    assert body["row_source"] == "mock"
    assert len(body["rows"]) == 2
    for row in body["rows"]:
        assert "Demo fallback" in row["methodology"]

    # ILMU back: regenerate with refresh
    _mock_ilmu(monkeypatch, lambda m: (
        "methodology: mixed\nsample: 50\nkey_findings: ok\nresearch_gap: none"))
    r = client.post("/api/literature/matrix", json={"topic_id": tid, "refresh": True}, headers=h)
    assert r.status_code == 200
    assert r.json()["row_source"] == "llm"


def test_matrix_unknown_topic_404(client):
    h = signup(client)
    r = client.post("/api/literature/matrix", json={"topic_id": "n" * 32}, headers=h)
    assert r.status_code == 404


# ---- save paper ----

def test_save_paper_pdf_direct(client, monkeypatch):
    h = signup(client)
    tid, journals = _make_topic_with_journals(client, h, monkeypatch, included=2)
    paper = [j for j in journals if j["prisma_stage"] == "included"][0]

    import app.pdfstudio as pdf_mod
    import socket

    monkeypatch.setattr(socket, "getaddrinfo",
                        lambda *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))])

    class FakeResp:
        content = tiny_pdf(["saved paper body"])
        headers = {"content-type": "application/pdf"}
        is_redirect = False

        def raise_for_status(self):
            pass

        def iter_bytes(self):
            yield self.content

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    class FakeClient:
        def __init__(self, **kw):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def stream(self, method, url, **kw):
            # M8b-3 S1 fix (RUN_ID 0d48c6a2): produksi kirim headers/ekstensi
            # (Host + SNI pin F1) dan URL host = IP pin, bukan hostname.
            assert url == f"https://93.184.216.34/{paper['source_url'].rsplit('/', 1)[1]}"
            return FakeResp()

    monkeypatch.setattr(pdf_mod.httpx, "Client", FakeClient)
    r = client.post("/api/files/save-paper", json={"paper_id": paper["id"]}, headers=h)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["kind"] == "pdf"
    out = client.get(f"/api/files/download/{body['file_id']}", headers=h)
    assert out.content[:5] == b"%PDF-"
    # registered with source=search_saved and paper link
    files = client.get("/api/files", headers=h).json()["files"]
    row = [f for f in files if f["id"] == body["file_id"]][0]
    assert row["source"] == "search_saved" and row["paper_id"] == paper["id"]


def test_save_paper_stub_when_no_pdf(client, monkeypatch):
    h = signup(client)
    tid, journals = _make_topic_with_journals(client, h, monkeypatch, included=2)
    # pick a paper and give it a non-pdf URL
    paper = [j for j in journals if j["prisma_stage"] == "included"][0]
    from app.db import SessionLocal, TopicJournal

    db = SessionLocal()
    row = db.get(TopicJournal, paper["id"])
    row.source_url = "https://example.org/landing"
    db.commit()
    db.close()

    r = client.post("/api/files/save-paper", json={"paper_id": paper["id"]}, headers=h)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["kind"] == "txt"
    assert body["note"]
    files = client.get("/api/files", headers=h).json()["files"]
    row = [f for f in files if f["id"] == body["file_id"]][0]
    assert row["source"] == "search_saved"


def test_save_paper_unknown_404(client):
    h = signup(client)
    r = client.post("/api/files/save-paper", json={"paper_id": "zzz"}, headers=h)
    assert r.status_code == 404


def test_save_paper_qa001_unexpected_error_not_swallowed(client, monkeypatch, caplog):
    """QA-001 (RUN_ID b581e5da): bug kontrak (mis. TypeError dari kwargs)
    HARUS 500, bukan stub .txt senyap. Catch hanya httpx.HTTPError/ValueError.
    """
    h = signup(client)
    tid, journals = _make_topic_with_journals(client, h, monkeypatch, included=2)
    paper = [j for j in journals if j["prisma_stage"] == "included"][0]

    import logging

    import app.pdfstudio as pdf_mod

    def boom(url):
        raise TypeError("request_kwargs() got an unexpected keyword argument")

    monkeypatch.setattr(pdf_mod, "_fetch_paper_pdf", boom)
    # TestClient me-raise exception tak tertangani; di prod = 500. Yang diuji
    # di sini: TypeError TIDAK ditelan (tidak jadi stub .txt senyap).
    with pytest.raises(TypeError):
        client.post("/api/files/save-paper", json={"paper_id": paper["id"]}, headers=h)
    assert not any("save-paper PDF fetch" in m for m in caplog.messages)

    # path happy: error HTTP/ValueError -> tetap stub best-effort + log alasan
    def net_err(url):
        raise pdf_mod.httpx.ConnectError("boom")

    monkeypatch.setattr(pdf_mod, "_fetch_paper_pdf", net_err)
    with caplog.at_level(logging.WARNING, logger="studex.pdfstudio"):
        r2 = client.post("/api/files/save-paper", json={"paper_id": paper["id"]}, headers=h)
    assert r2.status_code == 201, r2.text
    assert r2.json()["kind"] == "txt"
    assert any("ConnectError" in m for m in caplog.messages), caplog.messages


# ---- unauth ----

def test_wave4_unauth_401(client):
    for method, path in [
        ("get", "/api/files"), ("post", "/api/files/upload"),
        ("get", "/api/files/download/xxx"), ("post", "/api/pdf/merge"),
        ("post", "/api/pdf/split"), ("post", "/api/pdf/compress"),
        ("post", "/api/pdf/convert"), ("post", "/api/chat/pdf/xxx"),
        ("post", "/api/media/transcribe"), ("post", "/api/literature/matrix"),
        ("post", "/api/files/save-paper"),
    ]:
        r = getattr(client, method)(path)
        assert r.status_code == 401, (path, r.status_code)
