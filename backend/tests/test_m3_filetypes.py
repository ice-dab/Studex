# RUN_ID=889e5a0c-eedf-48d6-a6d9-8751d34ef3e3
# M3 (RUN_ID delegasi: fd8a41a4-550d-4865-aa38-a2d85efdbf0a) — allow-list tunggal.
"""M3 TDD (RED dulu): filetypes.py + GET /api/filetypes + xlsx di doc_chunks.

Kontrak (D-milestones M3 + E-12/E-13/E-14):
- GET /api/filetypes: publik (tanpa auth), 200, body {document, image, audio,
  video, research_ask, converter, max_mb} memuat pptx DAN xlsx.
- workspace.ALLOWED_EXTS == derive filetypes; media.MEDIA_EXTS == {mp3,wav,m4a,mp4}.
- .pptx + .xlsx valid -> upload 201 + ask menyitasi file itu.
- .xlsx malformed -> 200 + skipped_files (bukan 500).
"""
from __future__ import annotations

import importlib

import pytest
from fastapi.testclient import TestClient

MOCK_PASSWORD = "password123"
FILES_DIR = "~/.hermes/cache/scratch/situdex-e2e-prod-20261204/files"


def _files(name: str) -> bytes:
    import os
    with open(os.path.expanduser(f"{FILES_DIR}/{name}"), "rb") as f:
        return f.read()


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "extractive")
    monkeypatch.delenv("ILMU_API_KEY", raising=False)
    import app.db as db_mod
    importlib.reload(db_mod)
    for m in ("deps", "workspace", "filetypes", "media", "research",
              "research_assistant", "advisor", "projects", "paper_ai",
              "synthesis", "pdfstudio", "library", "me", "chatpdf", "matrix",
              "main"):
        importlib.reload(importlib.import_module(f"app.{m}"))
    import app.main as main_mod
    with TestClient(main_mod.app) as c:
        yield c


def signup(client, email: str) -> dict:
    r = client.post("/api/auth/signup", json={"email": email, "password": MOCK_PASSWORD})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _mk_project(client, h) -> tuple[str, str]:
    r = client.post("/api/workspaces", headers=h, json={"name": "W"})
    assert r.status_code == 201, r.text
    wid = r.json()["id"]
    r = client.post(f"/api/workspaces/{wid}/projects", headers=h, json={"name": "P"})
    assert r.status_code == 201, r.text
    return wid, r.json()["id"]


def _upload_project(client, h, wid, pid, name, data):
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/upload",
                    files={"file": (name, data, "application/octet-stream")}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["file_id"]


# ---- E-12: GET /api/filetypes publik, 200, memuat pptx + xlsx ----

def test_filetypes_endpoint_public_200(client):
    r = client.get("/api/filetypes")  # tanpa header Authorization
    assert r.status_code == 200, r.text
    body = r.json()
    for key in ("document", "image", "audio", "video", "research_ask",
                "converter", "max_mb"):
        assert key in body, f"missing key {key}"
    assert "pptx" in body["research_ask"], body["research_ask"]
    assert "xlsx" in body["research_ask"], body["research_ask"]
    assert "pptx" in body["document"]
    assert "xlsx" in body["document"]
    assert "mp3" in body["audio"]
    assert "mp4" in body["video"]
    assert body["max_mb"] == 25


# ---- E-14: derive tunggal ----

def test_allowed_exts_equals_derive():
    from app import filetypes
    from app.workspace import ALLOWED_EXTS, EXT_TO_KIND
    assert ALLOWED_EXTS == filetypes.ALLOWED_EXTS
    assert EXT_TO_KIND == filetypes.EXT_TO_KIND
    assert "xlsx" in ALLOWED_EXTS
    assert EXT_TO_KIND["xlsx"] == "xlsx"


def test_media_exts_unchanged():
    from app.media import MEDIA_EXTS
    assert MEDIA_EXTS == {"mp3", "wav", "m4a", "mp4"}


# ---- E-13: pptx + xlsx valid -> 201 + sitasi ----

def test_pptx_valid_upload_and_cite(client):
    h = signup(client, "m3-p@example.com")
    wid, pid = _mk_project(client, h)
    _upload_project(client, h, wid, pid, "ok.pptx", _files("valid.pptx"))
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                    json={"question": "What is the survey design and how many respondents?"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["citations"], body
    assert any(c.get("file_name") == "ok.pptx" for c in body["citations"]), body


def test_xlsx_valid_upload_and_cite(client):
    h = signup(client, "m3-x@example.com")
    wid, pid = _mk_project(client, h)
    _upload_project(client, h, wid, pid, "ok.xlsx", _files("sample.xlsx"))
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                    json={"question": "What is the Situdex E2E test value?"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["citations"], body
    assert any(c.get("file_name") == "ok.xlsx" for c in body["citations"]), body


# ---- E-13: xlsx malformed -> 200 + skipped_files, bukan 500 ----

def test_xlsx_malformed_skipped(client):
    h = signup(client, "m3-xm@example.com")
    wid, pid = _mk_project(client, h)
    _upload_project(client, h, wid, pid, "bad.xlsx", b"not a real xlsx")
    _upload_project(client, h, wid, pid, "good.txt",
                    b"The problem statement covers rural internet access.")
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                    json={"question": "What is the problem statement?"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body.get("skipped_files") == ["bad.xlsx"], body
    assert body["citations"], body
