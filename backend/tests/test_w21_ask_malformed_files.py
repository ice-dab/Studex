# RUN_ID=1aac0fa4-f1a5-4cab-8909-50347ae51aad
"""DEFEK A (TASK-2026-12-03-BUGSITUDEX fix2): E2E prod menemukan ask 500
saat satu berkas pptx malformed. doc_chunks (research_assistant.py) memanggil
python-pptx; file tanpa presentation rels -> KeyError "no relationship with
key 'rId2'" SAAT ITERASI SLIDES (setelah Presentation(path) sukses), sehingga
except per-berkas yang ada tidak menangkapnya -> 500 untuk SELURUH project.

TDD: tulis test dulu (RED), fix di projects.py `_do_ask` (log warning +
skipped_files di respons; doc_chunks pptx wrap iterasi jadi 400).
Kontrak lama (mode/citations/session_id) tidak berubah; 'skipped_files'
field tambahan bentuk minimal, frontend boleh abaikan.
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
    for m in ("deps", "workspace", "research", "research_assistant", "advisor",
              "projects", "paper_ai", "synthesis", "pdfstudio", "library",
              "me", "chatpdf", "media", "matrix", "main"):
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


def _upload_workspace(client, h, wid, pid, name, data):
    """Workspace-scope ask melihat semua project di workspace: upload ke
    workspace lalu attach ke project scratch 'WS-DOCS' milik workspace."""
    r = client.post("/api/files/upload",
                    files={"file": (name, data, "application/octet-stream")}, headers=h)
    assert r.status_code == 201, r.text
    fid = r.json()["file_id"]
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/documents",
                    headers=h, json={"file_id": fid})
    assert r.status_code == 201, r.text
    return fid


Q = "What is the problem statement and scope of the study?"


# ---- RED: pptx malformed + 1 txt valid -> 200, sitasi dari txt ----

def test_project_ask_malformed_pptx_plus_txt_200(client):
    h = signup(client, "fix2a-p@example.com")
    wid, pid = _mk_project(client, h)
    _upload_project(client, h, wid, pid, "bad.pptx", _files("malformed.pptx"))
    _upload_project(client, h, wid, pid, "good.txt",
                    b"The problem statement covers rural internet access.\n\n"
                    b"The scope is limited to three regencies in East Java.")
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                    json={"question": Q})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "extractive" or body["mode"] in ("general", "llm")
    assert isinstance(body["answer"], str) and body["answer"]
    assert body.get("skipped_files") == ["bad.pptx"]


def test_project_ask_only_malformed_pptx_200_general(client):
    h = signup(client, "fix2a-po@example.com")
    wid, pid = _mk_project(client, h)
    _upload_project(client, h, wid, pid, "bad.pptx", _files("malformed.pptx"))
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                    json={"question": Q})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "general"
    assert body["citations"] == []
    assert body.get("skipped_files") == ["bad.pptx"]


def test_workspace_ask_malformed_pptx_plus_txt_200(client):
    h = signup(client, "fix2a-w@example.com")
    wid, pid = _mk_project(client, h)
    _upload_workspace(client, h, wid, pid, "bad.pptx", _files("malformed.pptx"))
    _upload_workspace(client, h, wid, pid, "good.txt",
                      b"The problem statement covers rural internet access.\n\n"
                      b"The scope is limited to three regencies in East Java.")
    r = client.post(f"/api/workspaces/{wid}/ask", headers=h, json={"question": Q})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body.get("skipped_files") == ["bad.pptx"]


# ---- varian docx & pdf korup ----

def test_project_ask_malformed_docx_skipped(client):
    h = signup(client, "fix2a-d@example.com")
    wid, pid = _mk_project(client, h)
    _upload_project(client, h, wid, pid, "bad.docx", _files("malformed.docx"))
    _upload_project(client, h, wid, pid, "good.txt",
                    b"The problem statement covers rural internet access.")
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                    json={"question": Q})
    assert r.status_code == 200, r.text
    assert r.json().get("skipped_files") == ["bad.docx"]


def test_project_ask_corrupt_pdf_skipped(client):
    h = signup(client, "fix2a-f@example.com")
    wid, pid = _mk_project(client, h)
    # QA-021/bad7d65: PDF tanpa magic %PDF- ditolak 400 di upload (bukan skip saat ask).
    # Kontrak lama b1890ad (upload 201 lalu skip saat ask) sudah digantikan guard boundary.
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/upload",
                    files={"file": ("bad.pdf", _files("malformed.pdf"), "application/octet-stream")}, headers=h)
    assert r.status_code == 400, r.text
    _upload_project(client, h, wid, pid, "good.txt",
                    b"The problem statement covers rural internet access.")
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                    json={"question": Q})
    assert r.status_code == 200, r.text
    assert r.json().get("skipped_files") is None or "bad.pdf" not in (r.json().get("skipped_files") or [])


# ---- kontrak lama tidak berubah: valid.pptx tetap disitasi ----

def test_project_ask_valid_pptx_cited(client):
    h = signup(client, "fix2a-v@example.com")
    wid, pid = _mk_project(client, h)
    _upload_project(client, h, wid, pid, "ok.pptx", _files("valid.pptx"))
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                    json={"question": "What is the survey design and how many respondents?"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["citations"], body
    assert body.get("skipped_files") in (None, [], 0)
