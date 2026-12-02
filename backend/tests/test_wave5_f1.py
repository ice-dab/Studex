"""Wave 5 F1: pdf -> md/html, md -> pdf round-trip, ephemeral cleanup.

Offline; same fixture pattern as test_wave4.py.
"""
from __future__ import annotations

import html as html_mod
import os
from datetime import datetime, timedelta, timezone

import fitz
import pytest
from fastapi.testclient import TestClient

from app.db import WorkspaceFile

os.environ.setdefault("ILMU_MODEL", "il/ilmu-glm-5.3")

MOCK_EMAIL = "wave5@example.com"
MOCK_PASSWORD = "password123"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")  # no scheduler in tests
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
    import app.main as main_mod
    importlib.reload(main_mod)
    with TestClient(main_mod.app) as c:
        yield c


def signup(client, email=MOCK_EMAIL) -> dict:
    r = client.post("/api/auth/signup", json={"email": email, "password": MOCK_PASSWORD, "name": "W5"})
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


def upload(client, h, data: bytes, name: str) -> str:
    r = client.post("/api/files/upload", files={"file": (name, data, "application/octet-stream")}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["file_id"]


# ---- corrupted pdf guard (appsec F1 T-1/T-2) ----


def _user_id_for(email: str) -> str:
    import app.db as db_mod
    from sqlalchemy import select

    from app.db import User

    db = db_mod.SessionLocal()
    try:
        u = db.scalars(select(User).where(User.email == email)).one()
        return u.id
    finally:
        db.close()


def test_upload_non_pdf_content_rejected(client):
    # T-2: file named .pdf whose content is not a PDF -> 400 at upload
    h = signup(client, email="t2-upload@example.com")
    r = client.post(
        "/api/files/upload",
        files={"file": ("fake.pdf", b"not a pdf", "application/pdf")},
        headers=h,
    )
    assert r.status_code == 400, r.text


def test_convert_corrupted_pdf_returns_400_not_500(client):
    # T-1: corrupt/mime-mismatch .pdf that somehow got stored -> convert 400, not 500
    h = signup(client, email="t1-convert@example.com")
    import app.db as db_mod
    import app.workspace as ws_mod

    uid = _user_id_for("t1-convert@example.com")
    db = db_mod.SessionLocal()
    try:
        row = ws_mod.save_bytes(uid, b"not a pdf at all", "pdf", name="bad.pdf", db=db)
        row_id = row.id
    finally:
        db.close()
    for target in ("txt", "md", "html", "docx", "images"):
        r = client.post(
            "/api/pdf/convert", json={"file_id": row_id, "target": target}, headers=h
        )
        assert r.status_code == 400, (target, r.status_code, r.text)


# ---- pdf -> md ----


def test_pdf_to_md(client):
    h = signup(client)
    fid = upload(client, h, tiny_pdf(["alpha beta", "gamma delta"]), "doc.pdf")
    r = client.post("/api/pdf/convert", json={"file_id": fid, "target": "md"}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["target"] == "md" and body["file_id"]
    out = client.get(body["download_url"], headers=h)
    text = out.content.decode()
    assert "## Page 1" in text and "## Page 2" in text
    assert "alpha beta" in text and "gamma delta" in text
    # page separator present between pages
    assert text.index("## Page 1") < text.index("## Page 2")


# ---- pdf -> html ----


def test_pdf_to_html(client):
    h = signup(client)
    fid = upload(client, h, tiny_pdf(["hello world", "<b>raw</b> & amp"]), "doc.pdf")
    r = client.post("/api/pdf/convert", json={"file_id": fid, "target": "html"}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["target"] == "html" and body["file_id"]
    out = client.get(body["download_url"], headers=h)
    text = out.content.decode()
    assert 'charset="utf-8"' in text.lower()
    assert "<html" in text.lower() and "</html>" in text.lower()
    # per-page sections
    assert text.count("<section") == 2
    assert "hello world" in text
    # user text escaped, not evaluated
    assert "&lt;b&gt;raw&lt;/b&gt;" in text and "raw &amp; amp" not in text
    assert html_mod.escape("<b>raw</b> & amp") in text


# ---- md -> pdf round-trip ----


MD_SAMPLE = (
    "# Title Here\n"
    "\n"
    "Intro paragraph about roundtrip content.\n"
    "\n"
    "## Section Two\n"
    "\n"
    "- bullet one\n"
    "- bullet two\n"
    "\n"
    "Closing paragraph with keyword zanzibar.\n"
)


def test_md_to_pdf_roundtrip_txt_source(client):
    h = signup(client)
    fid = upload(client, h, MD_SAMPLE.encode(), "note.txt")
    assert client.get("/api/files").status_code == 401  # sanity: auth enforced
    r = client.post("/api/pdf/convert", json={"file_id": fid, "target": "pdf"}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["target"] == "pdf" and body["file_id"]
    out = client.get(body["download_url"], headers=h)
    assert out.content[:5] == b"%PDF-"
    doc = fitz.open(stream=out.content, filetype="pdf")
    text = " ".join(p.get_text() for p in doc)
    doc.close()
    # round-trip: original prose comes back
    assert "Title Here" in text
    assert "roundtrip content" in text
    assert "Section Two" in text
    assert "bullet one" in text and "bullet two" in text
    assert "zanzibar" in text


def test_md_to_pdf_docx_source(client):
    import io

    from docx import Document

    d = Document()
    d.add_paragraph("# Heading From Docx")
    d.add_paragraph("paragraph from docx file")
    buf = io.BytesIO()
    d.save(buf)
    h = signup(client)
    fid = upload(client, h, buf.getvalue(), "note.docx")
    r = client.post("/api/pdf/convert", json={"file_id": fid, "target": "pdf"}, headers=h)
    assert r.status_code == 200, r.text
    out = client.get(r.json()["download_url"], headers=h)
    doc = fitz.open(stream=out.content, filetype="pdf")
    text = " ".join(p.get_text() for p in doc)
    doc.close()
    assert "Heading From Docx" in text and "paragraph from docx file" in text


def test_md_to_pdf_bad_source_kind(client):
    h = signup(client)
    fid = upload(client, h, tiny_pdf(["x"]), "doc.pdf")
    r = client.post("/api/pdf/convert", json={"file_id": fid, "target": "pdf"}, headers=h)
    assert r.status_code == 400  # pdf input with pdf target still invalid


# ---- md upload + round-trip (hotfix) ----


def test_md_upload_then_pdf_roundtrip(client):
    h = signup(client)
    r = client.post(
        "/api/files/upload",
        files={"file": ("note.md", MD_SAMPLE.encode(), "application/octet-stream")},
        headers=h,
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["kind"] == "txt"  # md stored as kind txt for existing txt logic
    fid = body["file_id"]
    # ext .md preserved on disk / listing
    files = client.get("/api/files", headers=h).json()["files"]
    row = next(f for f in files if f["id"] == fid)
    assert row["name"].endswith(".md")
    r = client.post("/api/pdf/convert", json={"file_id": fid, "target": "pdf"}, headers=h)
    assert r.status_code == 200, r.text
    out = client.get(r.json()["download_url"], headers=h)
    assert out.content[:5] == b"%PDF-"
    doc = fitz.open(stream=out.content, filetype="pdf")
    text = " ".join(p.get_text() for p in doc)
    doc.close()
    assert "Title Here" in text and "zanzibar" in text and "bullet one" in text


# ---- cleanup ----


def _age_file(client, h, file_id: str, hours: float) -> None:
    from app.db import SessionLocal, WorkspaceFile

    db = SessionLocal()
    try:
        row = db.get(WorkspaceFile, file_id)
        row.created_at = datetime.now(timezone.utc) - timedelta(hours=hours)
        db.commit()
    finally:
        db.close()


def test_cleanup_removes_old_keeps_new_and_other_users(client, tmp_path):
    h = signup(client)
    old_id = upload(client, h, tiny_pdf(["old"]), "old.pdf")
    new_id = upload(client, h, tiny_pdf(["new"]), "new.pdf")
    # second user's old file must not be touched
    h2 = signup(client, email="other5@example.com")
    other_old = upload(client, h2, tiny_pdf(["other old"]), "other.pdf")

    _age_file(client, h, old_id, 30)  # older than 24h default TTL
    _age_file(client, h2, other_old, 30)

    r = client.post("/api/files/cleanup", headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["deleted"] == 1

    # old file gone (404 on download), new file intact
    assert client.get(f"/api/files/download/{old_id}", headers=h).status_code == 404
    out = client.get(f"/api/files/download/{new_id}", headers=h)
    assert out.status_code == 200 and out.content[:5] == b"%PDF-"
    # other user's old file untouched
    out2 = client.get(f"/api/files/download/{other_old}", headers=h2)
    assert out2.status_code == 200

    # DB row gone for user 1's old file
    files = client.get("/api/files", headers=h).json()["files"]
    ids = [f["id"] for f in files]
    assert old_id not in ids and new_id in ids
    files2 = client.get("/api/files", headers=h2).json()["files"]
    assert other_old in [f["id"] for f in files2]

    # disk file deleted
    ws_root = tmp_path / "workspace"
    stored = {p.name for p in ws_root.rglob("*.pdf")}
    assert f"{old_id}.pdf" not in stored
    assert f"{new_id}.pdf" in stored and f"{other_old}.pdf" in stored


def test_cleanup_custom_ttl(client):
    h = signup(client)
    fid = upload(client, h, tiny_pdf(["aged"]), "aged.pdf")
    _age_file(client, h, fid, 30)  # 30h old
    # audit T1: ttl_hours is clamped to >= default (24h) — sub-default values
    # behave like the default, they cannot widen the deletion window
    r = client.post("/api/files/cleanup?ttl_hours=1", headers=h)
    assert r.status_code == 200
    assert r.json()["deleted"] == 1
    assert r.json()["ttl_hours"] == 24.0
    assert client.get(f"/api/files/download/{fid}", headers=h).status_code == 404


def test_cleanup_unauth_401(client):
    r = client.post("/api/files/cleanup")
    assert r.status_code == 401


# ---- audit round 2 (T2/T1/T3) ----


MD_LONG = (
    "# Long Document Title\n\n"
    + "\n\n".join(
        f"Paragraph {i} " + " ".join(f"word{i}j{j}" for j in range(20))
        for i in range(1, 13)
    )
    + "\n\n## Bullets\n\n"
    + "\n".join(f"- bullet item number {i} with tail text {i}" for i in range(1, 8))
)


def test_md_to_pdf_long_doc_all_text_present(client):
    # T2 HIGH: 150+ words must ALL appear in the output PDF (multi-page flow)
    h = signup(client)
    fid = upload(client, h, MD_LONG.encode(), "long.md")
    r = client.post("/api/pdf/convert", json={"file_id": fid, "target": "pdf"}, headers=h)
    assert r.status_code == 200, r.text
    out = client.get(r.json()["download_url"], headers=h)
    doc = fitz.open(stream=out.content, filetype="pdf")
    assert doc.page_count >= 2
    text = " ".join(p.get_text() for p in doc)
    doc.close()
    for i in range(1, 13):
        assert f"Paragraph {i}" in text
    for i in range(1, 8):
        assert f"bullet item number {i}" in text
    assert f"tail text {i}" in text


def test_cleanup_ttl_zero_clamped_not_mass_delete(client):
    # T1: ttl_hours=0 must not delete freshly created files (clamped to default TTL)
    h = signup(client)
    fid = upload(client, h, tiny_pdf(["fresh"]), "fresh.pdf")
    r = client.post("/api/files/cleanup?ttl_hours=0", headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["deleted"] == 0
    assert client.get(f"/api/files/download/{fid}", headers=h).status_code == 200


def test_cleanup_spares_search_saved(client):
    # T3: search_saved files must survive cleanup even when old
    h = signup(client)
    import app.db as db_mod
    import app.workspace as ws_mod

    uid = _user_id_for(MOCK_EMAIL)
    db = db_mod.SessionLocal()
    try:
        row = ws_mod.save_bytes(uid, tiny_pdf(["paper"]), "pdf", name="paper.pdf",
                                source="search_saved", db=db)
        saved_id = row.id
        old = db.get(WorkspaceFile, saved_id)
        old.created_at = datetime.now(timezone.utc) - timedelta(hours=48)
        db.commit()
    finally:
        db.close()
    # manual endpoint
    r = client.post("/api/files/cleanup", headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["deleted"] == 0
    assert client.get(f"/api/files/download/{saved_id}", headers=h).status_code == 200
    # background path (all users) also spares it
    from app.pdfstudio import cleanup_expired_files

    assert cleanup_expired_files() == 0
    assert client.get(f"/api/files/download/{saved_id}", headers=h).status_code == 200
