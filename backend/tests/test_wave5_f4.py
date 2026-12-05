"""Wave 5 F4: AI Research Assistant (grounded ask over uploaded docs).

All F1 formats accepted (pdf/md/txt/docx). BM25 retriever (pure stdlib),
composer interface with extractive + ilmu providers, provider select via
RESEARCH_LLM_PROVIDER (default "auto": ILMU then graceful fallback).

Offline (extractive provider) for every deterministic case; the "auto with
dead ILMU" case uses an unreachable base URL.
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

import fitz
import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("ILMU_MODEL", "il/ilmu-glm-5.3")

MOCK_EMAIL = "wave5f4@example.com"
MOCK_PASSWORD = "password123"

MD_DOC = (
    "# Photosynthesis Study\n\n"
    "Photosynthesis converts light energy into chemical energy stored in glucose. "
    "The process occurs in the chloroplasts of plant cells.\n\n"
    "## Light Reactions\n\n"
    "The light reactions happen in the thylakoid membrane and produce ATP and NADPH. "
    "Water molecules are split to release oxygen as a byproduct.\n\n"
    "## Calvin Cycle\n\n"
    "The Calvin cycle fixes carbon dioxide using the enzyme rubisco in the stroma "
    "to build three-carbon sugars."
)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.delenv("RESEARCH_LLM_PROVIDER", raising=False)
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "extractive")  # offline default for tests
    import importlib

    import app.db as db_mod
    importlib.reload(db_mod)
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
    import app.research_assistant as ra_mod
    importlib.reload(ra_mod)
    import app.main as main_mod
    importlib.reload(main_mod)
    with TestClient(main_mod.app) as c:
        yield c


def signup(client, email=MOCK_EMAIL) -> dict:
    r = client.post("/api/auth/signup", json={"email": email, "password": MOCK_PASSWORD, "name": "W5F4"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def tiny_pdf(pages: list[str]) -> bytes:
    doc = fitz.open()
    for text in pages:
        page = doc.new_page()
        page.insert_text((72, 72), text, fontsize=10)
        # second line lower on the page
    data = doc.tobytes()
    doc.close()
    return data


def upload(client, h, data: bytes, name: str) -> str:
    r = client.post("/api/files/upload", files={"file": (name, data, "application/octet-stream")}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["file_id"]


def ask(client, h, file_id: str, question: str):
    return client.post("/api/research/ask", json={"file_id": file_id, "question": question}, headers=h)


# ---- F4-1: md ask, extractive mode ----


def test_ask_md_extractive_quote_and_citation(client):
    h = signup(client)
    fid = upload(client, h, MD_DOC.encode(), "photo.md")
    r = ask(client, h, fid, "Where do the light reactions happen?")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "extractive"
    assert "AI assistant is not available" in body["answer"]
    # grounded: answer quotes source text
    assert "thylakoid membrane" in body["answer"]
    # >=1 valid citation
    assert len(body["citations"]) >= 1
    c = body["citations"][0]
    assert c["page"] == 1  # md -> single page
    assert c["segment_index"] >= 0
    assert c["snippet"] and "thylakoid" in c["snippet"].lower()


def test_ask_txt_docx_accepted(client):
    h = signup(client)
    fid_txt = upload(client, h, b"Rubisco fixes carbon dioxide in the stroma.", "note.txt")
    r = ask(client, h, fid_txt, "What fixes carbon dioxide?")
    assert r.status_code == 200, r.text
    assert "rubisco" in r.json()["answer"].lower()

    import io

    from docx import Document

    d = Document()
    d.add_paragraph("Mitochondria produce ATP through oxidative phosphorylation.")
    buf = io.BytesIO()
    d.save(buf)
    fid_dx = upload(client, h, buf.getvalue(), "note.docx")
    r = ask(client, h, fid_dx, "What produces ATP?")
    assert r.status_code == 200, r.text
    assert "oxidative phosphorylation" in r.json()["answer"]


# ---- F4-2: pdf ask, page citation correct ----


def test_ask_pdf_page_citation(client):
    h = signup(client)
    pdf = tiny_pdf([
        "Alpha intro about photosynthesis overview.",
        "The stroma hosts the Calvin cycle with rubisco enzyme fixing carbon.",
        "Unrelated third page about shipping logistics.",
    ])
    fid = upload(client, h, pdf, "doc.pdf")
    r = ask(client, h, fid, "Which enzyme fixes carbon?")
    assert r.status_code == 200, r.text
    body = r.json()
    cits = body["citations"]
    assert cits, body
    best = cits[0]
    assert best["page"] == 2, cits  # rubisco sentence lives on page 2
    assert "rubisco" in best["snippet"].lower()


def test_ask_pdf_empty_text_400(client):
    # image-only pdf -> no extractable text
    doc = fitz.open()
    page = doc.new_page()
    pix = page.get_pixmap(dpi=50)
    page.insert_image(page.rect, stream=pix.tobytes("png"))
    data = doc.tobytes()
    doc.close()
    h = signup(client)
    fid = upload(client, h, data, "scan.pdf")
    r = ask(client, h, fid, "anything")
    assert r.status_code == 400, r.text


# ---- F4-3: provider env "extractive" -> mode + label (covered above) ----


def test_provider_extractive_label_present(client):
    h = signup(client)
    fid = upload(client, h, MD_DOC.encode(), "photo.md")
    body = ask(client, h, fid, "What is produced in light reactions?").json()
    assert body["mode"] == "extractive"
    assert body["answer"].startswith("The AI assistant is not available")


# ---- F4-4: cross-user 404 ----


def test_ask_other_users_file_404(client):
    h1 = signup(client, email="f4a@example.com")
    fid = upload(client, h1, MD_DOC.encode(), "photo.md")
    h2 = signup(client, email="f4b@example.com")
    r = ask(client, h2, fid, "What is photosynthesis?")
    assert r.status_code == 404, r.text


def test_ask_missing_file_404(client):
    h = signup(client)
    r = ask(client, h, "0" * 32, "question")
    assert r.status_code == 404, r.text


# ---- F4-5: unauth 401 ----


def test_ask_unauth_401(client):
    r = client.post("/api/research/ask", json={"file_id": "x", "question": "y"})
    assert r.status_code == 401, r.text


def test_ask_validation_422(client):
    h = signup(client)
    r = client.post("/api/research/ask", json={"file_id": "x", "question": ""}, headers=h)
    assert r.status_code == 422, r.text


# ---- F4-6: ILMU dead -> fallback extractive, not 503 ----


def test_auto_fallback_extractive_when_ilmu_down(client, monkeypatch):
    # default provider is "auto"; point ILMU at a dead port
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "auto")
    monkeypatch.setenv("ILMU_BASE_URL", "http://localhost:1/v1")
    import app.research as research_mod
    import app.research_assistant as ra_mod

    ra_mod.research = research_mod  # ensure live module reference
    research_mod.ILMU_DEAD = True  # marker ignored; real path is the bad URL
    h = signup(client, email="f4dead@example.com")
    fid = upload(client, h, MD_DOC.encode(), "photo.md")
    r = ask(client, h, fid, "Where does photosynthesis occur?")
    assert r.status_code == 200, r.text  # NOT 503
    body = r.json()
    assert body["mode"] == "extractive", body
    assert "AI assistant is not available" in body["answer"]
    assert body["citations"]


def test_provider_ilmu_direct_never_503(client, monkeypatch):
    # even explicit "ilmu" with dead endpoint degrades to extractive (no 503)
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "ilmu")
    monkeypatch.setenv("ILMU_BASE_URL", "http://localhost:1/v1")
    import app.research_assistant as ra_mod

    ra_mod.research = __import__("app.research", fromlist=["ilmu_chat"])
    h = signup(client, email="f4dead2@example.com")
    fid = upload(client, h, MD_DOC.encode(), "photo.md")
    r = ask(client, h, fid, "Where does photosynthesis occur?")
    assert r.status_code == 200, r.text
    assert r.json()["mode"] == "extractive"


# ---- F4-7: BM25 + chunking unit behaviour ----


def test_bm25_ranks_relevant_chunk_first():
    from app.research_assistant import bm25_rank, paragraph_chunks

    chunks = paragraph_chunks(
        "alpha beta gamma.\n\n" "delta epsilon zeta.\n\n" "photosynthesis light reactions chloroplast.",
    )
    ranked = bm25_rank(chunks, "light reactions photosynthesis")
    assert ranked[0].text == "photosynthesis light reactions chloroplast."


def test_chunk_fallback_long_paragraph():
    from app.research_assistant import paragraph_chunks

    long_para = " ".join(f"word{i}" for i in range(300))  # ~1800 chars
    chunks = paragraph_chunks(long_para)
    assert all(len(c.text) <= 1200 for c in chunks)
    assert len(chunks) >= 2


def test_chunk_carries_page_and_segment_index():
    from app.research_assistant import paragraph_chunks

    chunks = paragraph_chunks("page one text.\n\nsecond paragraph.")
    assert [c.page for c in chunks] == [1, 1]
    assert [c.segment_index for c in chunks] == [0, 1]


# ---- F4-8: CORS default ----


def test_cors_default_includes_local_dev_origins(client):
    import app.main as main_mod

    from fastapi.middleware.cors import CORSMiddleware

    cors = next(m for m in main_mod.app.user_middleware if m.cls is CORSMiddleware)
    origins = {o for o in cors.kwargs.get("allow_origins", [])}
    for o in ("http://localhost:3000", "http://127.0.0.1:3000",
              "http://localhost:3111", "http://127.0.0.1:3111"):
        assert o in origins, (o, origins)


# ---- F4-9: chatpdf regression guard (route untouched) ----


def test_chatpdf_route_still_pdf_only_400(client):
    h = signup(client)
    fid = upload(client, h, MD_DOC.encode(), "photo.md")
    r = client.post(f"/api/chat/pdf/{fid}", json={"question": "hi"}, headers=h)
    assert r.status_code == 400, r.text  # md rejected by chatpdf (unchanged)
