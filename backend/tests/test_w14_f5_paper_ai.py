"""W14 F5: per-paper AI — extractive fallback, LLM-gated path, cache/idempotency.

Library paper fixture: POST /api/projects/{pid}/documents/from-paper
(wave10 pattern). Offline: ILMU_API_KEY absent -> mode='extractive'.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

ABSTRACT = (
    "The objective of this study was to evaluate machine learning tutoring for "
    "undergraduate students. We conducted a survey of 120 participants across "
    "two universities. Results showed a 15% improvement in exam scores "
    "(p<0.05). Limitations include the small sample and single-country "
    "setting. Future work should test other populations."
)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "extractive")
    monkeypatch.delenv("ILMU_API_KEY", raising=False)
    import importlib

    import app.db as db_mod
    importlib.reload(db_mod)
    import app.deps as deps_mod
    importlib.reload(deps_mod)
    import app.workspace as ws_mod
    importlib.reload(ws_mod)
    import app.research_assistant as ra_mod
    importlib.reload(ra_mod)
    import app.advisor as adv_mod
    importlib.reload(adv_mod)
    import app.projects as proj_mod
    importlib.reload(proj_mod)
    import app.paper_ai as pai_mod
    importlib.reload(pai_mod)
    import app.synthesis as syn_mod
    importlib.reload(syn_mod)
    import app.main as main_mod
    importlib.reload(main_mod)
    with TestClient(main_mod.app) as c:
        yield c


def _h(client) -> dict:
    r = client.post("/api/auth/signup", json={"email": "w14f5@example.com", "password": "password123"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _library_paper(client, h, title="ML Tutoring Study", abstract=ABSTRACT) -> str:
    wid = client.post("/api/workspaces", json={"name": "WS"}, headers=h).json()["id"]
    pid = client.post(f"/api/workspaces/{wid}/projects", json={"name": "Ch2"}, headers=h).json()["id"]
    r = client.post(f"/api/projects/{pid}/documents/from-paper", json={
        "title": title, "text": abstract, "authors": "A. Author, B. Author",
        "year": 2023, "venue": "J. Example Stud.",
        "url": "https://doi.org/10.1/w14f5",
    }, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["file_id"]


# ---- pure extractive functions ----

def test_extractive_summary_fields():
    from app.paper_ai import extractive_summary
    s = extractive_summary("T", ABSTRACT)
    assert set(s) == {"objective", "method", "findings", "limitations"}
    assert "objective" in s["objective"].lower()
    assert "survey of 120" in s["method"]
    assert "15% improvement" in s["findings"]
    assert "small sample" in s["limitations"]


def test_extractive_summary_never_fabricates():
    from app.paper_ai import extractive_summary
    s = extractive_summary("T", "")
    assert s == {k: "Not stated in the available abstract."
                 for k in ("objective", "method", "findings", "limitations")}


def test_extractive_key_data_numbers():
    from app.paper_ai import extractive_key_data
    data = extractive_key_data("T", ABSTRACT)
    kinds = {d["type"]: d["value"] for d in data}
    assert kinds.get("percentage") == "15%"
    assert "120" in kinds.get("sample_size", "")
    assert kinds.get("statistic") == "p<0.05"


def test_relevance_score_and_reason():
    from app.paper_ai import relevance_score
    score, reason = relevance_score({"machine", "tutoring"}, "ML paper", ABSTRACT)
    assert 0 < score <= 100
    assert "machine" in reason or "tutoring" in reason
    score0, reason0 = relevance_score({"quantum"}, "ML paper", ABSTRACT)
    assert score0 == 0
    assert "No overlap" in reason0


# ---- endpoint: extractive fallback without LLM key ----

def test_paper_ai_endpoint_extractive_mode(client):
    h = _h(client)
    fid = _library_paper(client, h)
    r = client.post(f"/api/library/papers/{fid}/ai", headers=h,
                    params={"project_context": "machine learning tutoring for students"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "extractive"
    assert body["paper_file_id"] == fid
    assert body["cached"] is False
    assert set(body["summary"]) == {"objective", "method", "findings", "limitations"}
    assert body["relevance"]["score"] > 0
    assert "review before use" in body["disclaimer"]
    assert isinstance(body["key_data"], list)


def test_paper_ai_cache_idempotent(client):
    h = _h(client)
    fid = _library_paper(client, h)
    r1 = client.post(f"/api/library/papers/{fid}/ai", headers=h)
    r2 = client.post(f"/api/library/papers/{fid}/ai", headers=h)
    assert r1.status_code == r2.status_code == 200
    assert r1.json()["cached"] is False
    assert r2.json()["cached"] is True
    assert r2.json()["summary"] == r1.json()["summary"]
    # refresh recomputes
    r3 = client.post(f"/api/library/papers/{fid}/ai", headers=h, params={"refresh": True})
    assert r3.json()["cached"] is False


def test_paper_ai_404_other_user(client):
    h = _h(client)
    fid = _library_paper(client, h)
    r2 = client.post("/api/auth/signup", json={"email": "w14f5b@example.com", "password": "password123"})
    h2 = {"Authorization": f"Bearer {r2.json()['token']}"}
    r = client.post(f"/api/library/papers/{fid}/ai", headers=h2)
    assert r.status_code == 404


def test_paper_ai_unauth_401(client):
    fid = "whatever"
    r = client.post(f"/api/library/papers/{fid}/ai")
    assert r.status_code == 401


def test_paper_ai_llm_path_used_when_key_and_json(client, monkeypatch):
    """ILMU path: with ILMU_API_KEY set and a fake ilmu_chat returning valid
    JSON, mode='ilmu'; malformed answer falls back to extractive."""
    h = _h(client)
    fid = _library_paper(client, h)
    monkeypatch.setenv("ILMU_API_KEY", "test-key")
    import app.paper_ai as pai
    import app.research as research_mod

    good = ('{"objective": "To evaluate ML tutoring.", "method": "Survey.", '
            '"findings": "15% improvement.", "limitations": "Small sample.", '
            '"key_data": [{"type": "percentage", "value": "15%"}], '
            '"relevance": {"score": 80, "reason": "Matches topic."}}')
    async def fake_chat(messages, max_tokens=600):
        return good
    monkeypatch.setattr(research_mod, "ilmu_chat", fake_chat)
    # paper_ai imports ilmu_chat from app.research at module load: repoint
    monkeypatch.setattr(pai, "ilmu_chat", fake_chat)
    r = client.post(f"/api/library/papers/{fid}/ai", headers=h, params={"refresh": True})
    body = r.json()
    assert r.status_code == 200, r.text
    assert body["mode"] == "ilmu"
    assert body["summary"]["objective"] == "To evaluate ML tutoring."
    assert body["relevance"]["score"] == 80
    assert body["key_data"] == [{"type": "percentage", "value": "15%"}]


def test_paper_ai_llm_malformed_falls_back(client, monkeypatch):
    h = _h(client)
    fid = _library_paper(client, h)
    monkeypatch.setenv("ILMU_API_KEY", "test-key")
    import app.paper_ai as pai

    async def fake_chat(messages, max_tokens=600):
        return "I refuse to produce JSON."
    monkeypatch.setattr(pai, "ilmu_chat", fake_chat)
    r = client.post(f"/api/library/papers/{fid}/ai", headers=h, params={"refresh": True})
    body = r.json()
    assert r.status_code == 200
    assert body["mode"] == "extractive"
    assert "objective" in body["summary"]
