# RUN_ID=85283faa-69f0-46d1-a303-d95ac7c08fba
"""Regression tests FIXER r3: QA-022 NUL 422, QA-021 PDF terenkripsi 400,
QA-023 magic-byte image.

QA-012 (limiter XFF) ada di src/app/api/csp-report/route.ts (FE) — bukan di
sini (koordinasi: agen FE sedang memegang src/*).
QA-026 (flaky) = perbaikan determinisme di tests/test_w19_autopilot.py,
bukan test baru.

Struktur: tiap test signup 1 user + workspace + project + upload file di
sqlite; QA-022 juga diverifikasi ulang di Postgres disposable via
tools/qa022_nul_postgres.py (port 55433, container e2e).
"""
from __future__ import annotations

import io

import fitz
from fastapi.testclient import TestClient

# client fixture dari wave4 (DB sqlite tmp + reload app)
from tests.test_wave4 import client  # noqa: E402,F401


# ---------- helpers ----------


def _signup(c: TestClient, email: str) -> dict:
    r = c.post("/api/auth/signup", json={"email": email, "password": "password123"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _make_ws_proj(c: TestClient, h: dict) -> tuple[str, str]:
    r = c.post("/api/workspaces", json={"name": "W"}, headers=h)
    assert r.status_code == 201, r.text
    wid = r.json()["id"]
    r = c.post(f"/api/workspaces/{wid}/projects", json={"name": "P"}, headers=h)
    assert r.status_code == 201, r.text
    return wid, r.json()["id"]


def _plain_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "plain text for tools")
    data = doc.tobytes()
    doc.close()
    return data


def _encrypted_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "secret")
    import io

    buf = io.BytesIO()
    doc.save(buf, encryption=fitz.PDF_ENCRYPT_AES_128, user_pw="pw", owner_pw="op")  # type: ignore[attr-defined]
    doc.close()
    return buf.getvalue()


# ---------- QA-022: NUL -> 422 ----------


def test_qa022_signup_email_nul_422(client):
    r = client.post("/api/auth/signup",
                    json={"email": "nu\x00l@example.com", "password": "password123"})
    assert r.status_code == 422, r.text
    assert "NUL" in r.text


def test_qa022_login_email_nul_422(client):
    r = client.post("/api/auth/login",
                    json={"email": "nu\x00l@example.com", "password": "password123"})
    assert r.status_code == 422, r.text


def test_qa022_workspace_name_nul_422(client):
    h = _signup(client, "qa022a@example.com")
    r = client.post("/api/workspaces", json={"name": "bad\x00name"}, headers=h)
    assert r.status_code == 422, r.text


def test_qa022_project_name_nul_422(client):
    h = _signup(client, "qa022b@example.com")
    wid, _ = _make_ws_proj(c=client, h=h)
    r = client.post(f"/api/workspaces/{wid}/projects",
                    json={"name": "p\x00"}, headers=h)
    assert r.status_code == 422, r.text


def test_qa022_ask_question_nul_422(client):
    h = _signup(client, "qa022c@example.com")
    wid, pid = _make_ws_proj(client, h)
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask",
                    json={"question": "qu\x00estion"}, headers=h)
    assert r.status_code == 422, r.text


def test_qa022_research_ask_question_nul_422(client):
    h = _signup(client, "qa022d@example.com")
    r = client.post("/api/research/ask",
                    json={"file_id": "x" * 32, "question": "qu\x00estion"}, headers=h)
    assert r.status_code == 422, r.text


def test_qa022_nested_dict_nul_422(client):
    # DraftPatchRequest.sections: dict[str, str] -> NUL di value juga ditolak.
    # Route-nya PATCH /api/drafts/{id} (tidak ada POST /api/drafts) — buat
    # draft minimal via POST /api/research/{tid}/draft dulu.
    h = _signup(client, "qa022e@example.com")
    wid, pid = _make_ws_proj(client, h)
    from tests.test_wave2 import mock_sources, signup_and_profile  # noqa: E402

    # build a draft through the research suite with mocked sources
    c = client
    r = c.post("/api/auth/signup", json={"email": "q022e2@example.com", "password": "password123"})
    hh = {"Authorization": f"Bearer {r.json()['token']}"}
    c.post("/api/profile", json={
        "field": "Computer Science", "department": "Education Technology",
        "research_topic": "machine learning in education",
        "level": "undergraduate", "study_year": "3", "preferred_language": "en",
    }, headers=hh)
    import app.sources as src  # noqa: E402
    from tests.test_wave2 import MOCK_SS_PAPERS, MOCK_OA_PAPERS

    async def fake_ss(query, limit):
        return [src.Paper(id=p["paperId"], title=p["title"],
                          authors=[a["name"] for a in p["authors"]], year=p["year"],
                          citation_count=p["citationCount"], is_retracted=p["isRetracted"],
                          doi=p["externalIds"]["DOI"], source_url=p["url"],
                          journal=(p["publicationVenue"] or {}).get("display_name") or p["venue"],
                          publisher=(p["publicationVenue"] or {}).get("publisher"))
                for p in MOCK_SS_PAPERS]

    async def fake_oa(query, limit, language=None):
        return [src.Paper(id=p["id"].rsplit("/", 1)[-1], title=p["title"],
                          authors=[a["author"]["display_name"] for a in p["authorships"]],
                          year=p["publication_year"], citation_count=p["cited_by_count"],
                          is_retracted=False, doi=p["doi"].replace("https://doi.org/", ""),
                          source_url=p["doi"],
                          journal=(p.get("primary_location") or {}).get("source", {}).get("display_name"))
                for p in MOCK_OA_PAPERS]

    async def fake_cr(query, limit):
        return []

    import pytest  # noqa: E402

    pytest.MonkeyPatch().setattr(src, "_fetch_semantic_scholar", fake_ss)
    pytest.MonkeyPatch().setattr(src, "_fetch_openalex", fake_oa)
    pytest.MonkeyPatch().setattr(src, "_fetch_crossref", fake_cr)
    pytest.MonkeyPatch().setattr(src, "_get_cache", lambda key: None)
    r = c.post("/api/research/start", json={"purpose": "literature_review"}, headers=hh)
    assert r.status_code == 201, r.text
    tid = r.json()["id"]
    r = c.post(f"/api/research/{tid}/run", headers=hh)
    assert r.status_code == 200, r.text
    r = c.post(f"/api/research/{tid}/draft", json={"style": "apa"}, headers=hh)
    assert r.status_code == 201, r.text
    did = r.json()["id"]
    r = c.patch(f"/api/drafts/{did}",
                json={"sections": {"intro": "a\x00"}}, headers=hh)
    assert r.status_code == 422, r.text


def test_qa022_valid_text_still_ok(client):
    # kontrol positif: string normal tetap diterima (signup 201)
    r = client.post("/api/auth/signup",
                    json={"email": "qa022ok@example.com", "password": "password123"})
    assert r.status_code == 201, r.text


# ---------- QA-021: PDF terenkripsi -> 400 di SEMUA endpoint PDF ----------


def _upload(c: TestClient, h: dict, data: bytes, name: str) -> str:
    r = c.post("/api/files/upload", files={"file": (name, data, "application/pdf")},
               headers=h)
    assert r.status_code == 201, r.text
    return r.json()["file_id"]


def test_qa021_split_encrypted_400(client):
    h = _signup(client, "qa021a@example.com")
    fid = _upload(client, h, _encrypted_pdf(), "enc.pdf")
    r = client.post("/api/pdf/split", json={"file_id": fid, "pages": "1"}, headers=h)
    assert r.status_code == 400, r.text
    assert "password" in r.json()["detail"].lower()


def test_qa021_merge_encrypted_400(client):
    h = _signup(client, "qa021b@example.com")
    fid = _upload(client, h, _encrypted_pdf(), "enc.pdf")
    fid2 = _upload(client, h, _encrypted_pdf(), "enc2.pdf")
    r = client.post("/api/pdf/merge", json={"file_ids": [fid, fid2]}, headers=h)
    assert r.status_code == 400, r.text


def test_qa021_compress_encrypted_400(client):
    h = _signup(client, "qa021c@example.com")
    fid = _upload(client, h, _encrypted_pdf(), "enc.pdf")
    r = client.post("/api/pdf/compress", json={"file_id": fid, "level": "light"}, headers=h)
    assert r.status_code == 400, r.text


def test_qa021_convert_encrypted_400(client):
    h = _signup(client, "qa021d@example.com")
    fid = _upload(client, h, _encrypted_pdf(), "enc.pdf")
    r = client.post("/api/pdf/convert", json={"file_id": fid, "target": "txt"}, headers=h)
    assert r.status_code == 400, r.text


def test_qa021_chat_encrypted_400(client):
    h = _signup(client, "qa021e@example.com")
    fid = _upload(client, h, _encrypted_pdf(), "enc.pdf")
    r = client.post(f"/api/chat/pdf/{fid}", json={"question": "hi"}, headers=h)
    assert r.status_code == 400, r.text


def test_qa021_research_ask_encrypted_400(client):
    h = _signup(client, "qa021f@example.com")
    fid = _upload(client, h, _encrypted_pdf(), "enc.pdf")
    r = client.post("/api/research/ask", json={"file_id": fid, "question": "hi"}, headers=h)
    assert r.status_code == 400, r.text


def test_qa021_plain_pdf_unaffected(client):
    # kontrol positif: PDF biasa tetap bisa di-split (200/201)
    h = _signup(client, "qa021g@example.com")
    fid = _upload(client, h, _plain_pdf(), "plain.pdf")
    r = client.post("/api/pdf/split", json={"file_id": fid, "pages": "1"}, headers=h)
    assert r.status_code == 200, r.text


# ---------- QA-023: magic-byte image ----------


PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8\xff\xe0"


def test_qa023_fake_png_400(client):
    h = _signup(client, "qa023a@example.com")
    r = client.post("/api/files/upload",
                    files={"file": ("t.png", b"not a png at all", "image/png")}, headers=h)
    assert r.status_code == 400, r.text
    assert "image" in r.json()["detail"].lower()


def test_qa023_fake_jpg_400(client):
    h = _signup(client, "qa023b@example.com")
    r = client.post("/api/files/upload",
                    files={"file": ("t.jpg", b"plain text", "image/jpeg")}, headers=h)
    assert r.status_code == 400, r.text


def test_qa023_real_png_201(client):
    h = _signup(client, "qa023c@example.com")
    body = PNG_MAGIC + b"\x00" * 32
    r = client.post("/api/files/upload",
                    files={"file": ("ok.png", body, "image/png")}, headers=h)
    assert r.status_code == 201, r.text
    assert r.json()["kind"] == "image"


def test_qa023_real_jpeg_201(client):
    h = _signup(client, "qa023d@example.com")
    body = JPEG_MAGIC + b"\x00" * 32
    r = client.post("/api/files/upload",
                    files={"file": ("ok.jpg", body, "image/jpeg")}, headers=h)
    assert r.status_code == 201, r.text


def test_qa023_txt_untouched_201(client):
    # kontrol positif: file teks biasa (ext bukan gambar) tidak kena sniff
    h = _signup(client, "qa023e@example.com")
    r = client.post("/api/files/upload",
                    files={"file": ("note.txt", b"teks biasa", "text/plain")}, headers=h)
    assert r.status_code == 201, r.text
