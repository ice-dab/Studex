# RUN_ID=f54a06c3-b37b-4cf1-bb73-3ba5aabd711c
"""BUG 2: jalur ILMU untuk ask 0 dokumen — mock ilmu_chat, mode general."""
from __future__ import annotations

import importlib

import pytest
from fastapi.testclient import TestClient

MOCK_PASSWORD = "password123"


@pytest.fixture()
def client_ilmu(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("ILMU_API_KEY", "test-key")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "auto")
    import app.db as db_mod
    importlib.reload(db_mod)
    for m in ("deps", "workspace", "research", "research_assistant", "advisor",
              "projects", "paper_ai", "synthesis", "pdfstudio", "library",
              "me", "chatpdf", "media", "matrix", "main"):
        importlib.reload(importlib.import_module(f"app.{m}"))

    async def fake_ilmu_chat(messages, max_tokens=600):
        return "Jawaban umum dari ILMU mock."

    import app.research as research_mod
    import app.general_ask as ga
    monkeypatch.setattr(research_mod, "ilmu_chat", fake_ilmu_chat)
    # general_ask memakai research.ilmu_chat via atribut modul — patch sudah
    # cukup karena ask_general() resolve research.ilmu_chat saat panggil.
    import app.main as main_mod
    with TestClient(main_mod.app) as c:
        yield c


def test_zero_docs_ilmu_general(client_ilmu):
    r = client_ilmu.post("/api/auth/signup",
                         json={"email": "bug2-ilmu@example.com", "password": MOCK_PASSWORD})
    assert r.status_code == 201, r.text
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    r = client_ilmu.post("/api/workspaces", headers=h, json={"name": "W"})
    wid = r.json()["id"]
    r = client_ilmu.post(f"/api/workspaces/{wid}/projects", headers=h, json={"name": "P"})
    pid = r.json()["id"]
    r = client_ilmu.post(f"/api/workspaces/{wid}/projects/{pid}/ask", headers=h,
                         json={"question": "Apa itu metodologi?"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "general"
    assert body["answer"] == "Jawaban umum dari ILMU mock."
    assert body["citations"] == []
