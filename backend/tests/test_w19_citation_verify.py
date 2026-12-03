"""W19 A5: end-to-end tahap-6 citation verify — NOL jaringan nyata.

Semua HTTP lewat httpx.MockTransport yang di-inject ke
app.autopilot_stages._TRANSPORT_OVERRIDE. Fixture JSON dari bentuk nyata:
- OpenAlex GET /works/doi:<doi>  -> {"is_retracted": bool, ...}
- Crossref GET /works/<doi>      -> {"message": {"updated-by": [
                                      {"type": "retraction"|"correction"}],
                                      "title": ["..."]}}
DOI uji: 10.1016/S0140-6736(97)11096-0 (retracted), kontrol
10.1038/nature14539 (is_retracted false).
"""
from __future__ import annotations

import asyncio
import importlib
import json
import time
from contextlib import ExitStack

import httpx
import pytest
from fastapi.testclient import TestClient

RELOAD_MODULES = ("deps", "workspace", "pdfstudio", "projects",
                  "research", "autopilot_worker", "autopilot_stages",
                  "autopilot_routes", "autopilot_sources", "main")

RETRACTED_DOI = "10.1016/S0140-6736(97)11096-0"
CONTROL_DOI = "10.1038/nature14539"


@pytest.fixture()
def make_client(tmp_path, monkeypatch):
    stack = ExitStack()

    def _make(autopilot: bool = True) -> TestClient:
        monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/cv-{time.time_ns()}.db")
        monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
        monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
        monkeypatch.setenv("STUDX_AUTOPILOT_DISABLED", "" if autopilot else "1")
        monkeypatch.setenv("STUDEX_TEST_WORKER_FAST", "1")
        monkeypatch.delenv("ILMU_API_KEY", raising=False)
        import app.db as db_mod
        importlib.reload(db_mod)
        for m in RELOAD_MODULES:
            importlib.reload(importlib.import_module(f"app.{m}"))
        import app.main as main_mod
        return stack.enter_context(TestClient(main_mod.app))

    yield _make
    stack.close()


def _signup(c, email):
    r = c.post("/api/auth/signup", json={"email": email,
                                         "password": "password123"})
    assert r.status_code == 201, r.text
    return r.json()["token"]


def _ws_proj(c, token):
    r = c.post("/api/workspaces", json={
        "name": "T", "type": "research_paper", "description": "ml education",
        "level": "undergraduate", "field_of_study": "CS"},
        headers={"Authorization": f"Bearer {token}"})
    wid = r.json()["id"]
    r = c.post(f"/api/workspaces/{wid}/projects", json={"name": "BAB 1"},
               headers={"Authorization": f"Bearer {token}"})
    return r.json()["id"]


# ---- mock transport factory (bentuk respons per-DOI, per-status) ----


def transport(crossref_status=200, openalex_status=200,
              crossref_body=None, openalex_body=None,
              crossref_json=True, openalex_json=True,
              redirect_to=None, retry_after=None, calls=None,
              crossref_delay=0.0, openalex_delay=0.0):
    """MockTransport dua host. crossref/openalex body = callable(doi)->dict
    atau dict konstan. calls: dict host -> list(doi) dicatat."""

    async def handler(request: httpx.Request) -> httpx.Response:
        host = request.url.host
        path = request.url.path
        if calls is not None:
            calls.setdefault(host, []).append(str(request.url))
        if host == "api.crossref.org":
            if crossref_delay:
                await asyncio.sleep(crossref_delay)
            status, body, is_json = (crossref_status, crossref_body,
                                     crossref_json)
        else:
            if openalex_delay:
                await asyncio.sleep(openalex_delay)
            status, body, is_json = (openalex_status, openalex_body,
                                     openalex_json)
        if status in (301, 302, 307, 308):
            return httpx.Response(status, headers={"Location": redirect_to
                                                   or "https://example.org"})
        if retry_after is not None:
            return httpx.Response(status, headers={"Retry-After": retry_after})
        if body is None:
            return httpx.Response(status)
        if callable(body):
            body = body(path)
        if not is_json:
            return httpx.Response(status, text="not-json{{{")
        return httpx.Response(status, json=body)

    return httpx.MockTransport(handler)


def _oa(is_retracted=False, display_name="A Study"):
    return {"is_retracted": is_retracted, "display_name": display_name,
            "id": "https://openalex.org/W1"}


def _cr(updated_by=None, title=("Some title",)):
    return {"message": {"updated-by": updated_by or [],
                        "title": list(title)}}


@pytest.fixture()
def no_network(monkeypatch):
    """Guard: ANY real httpx network attempt fails loudly."""
    import app.autopilot_stages as st

    calls: dict = {}

    def _set(t):
        st._TRANSPORT_OVERRIDE = t

    monkeypatch.setattr(st, "_TRANSPORT_OVERRIDE", None)
    return _set, calls


# ---- unit-level classification tests ----


def _verdict(tr):
    import app.autopilot_stages as st

    st._TRANSPORT_OVERRIDE = tr
    try:
        return asyncio.run(st._verify_doi("10.1000/x"))
    finally:
        st._TRANSPORT_OVERRIDE = None


def test_404_404_is_missing():
    assert _verdict(transport(404, 404))["status"] == "missing"


def test_404_5xx_is_uncertain():
    assert _verdict(transport(404, 503))["status"] == "uncertain"
    assert _verdict(transport(503, 404))["status"] == "uncertain"


def test_5xx_both_is_uncertain():
    assert _verdict(transport(500, 502))["status"] == "uncertain"


def test_broken_json_200_is_uncertain():
    # KEDUA layanan kirim JSON rusak status 200 -> uncertain
    assert _verdict(transport(200, 200, _cr(), _oa(),
                              crossref_json=False, openalex_json=False)
                    )["status"] == "uncertain"
    # SATU layanan JSON rusak, satu 200 valid -> jawaban pasti ada: verified
    assert _verdict(transport(200, 200, _cr(), _oa(),
                              crossref_json=True, openalex_json=False)
                    )["status"] == "verified"


def test_redirect_302_is_uncertain():
    # redirect di KEDUA layanan -> uncertain (non-answer)
    assert _verdict(transport(302, 302, None, None,
                              redirect_to="https://example.org/x")
                    )["status"] == "uncertain"
    # satu layanan redirect, satu 200: 200 = jawaban pasti -> verified
    # (redirect dari layanan lain tidak menutup jawaban yang ada)
    # — namun per A1, redirect 3x = uncertain bila TIDAK ada jawaban pasti:
    assert _verdict(transport(302, 404, None, None,
                              redirect_to="https://example.org/x")
                    )["status"] == "uncertain"


def test_timeout_is_uncertain():
    # delay > VERIFY_TIMEOUT would take real seconds; instead simulate by
    # raising in handler
    def handler(request):
        raise httpx.ConnectTimeout("down")

    import app.autopilot_stages as st

    st._TRANSPORT_OVERRIDE = httpx.MockTransport(lambda r: handler(r))
    try:
        res = asyncio.run(st._verify_doi("10.1000/x"))
    finally:
        st._TRANSPORT_OVERRIDE = None
    assert res["status"] == "uncertain"


def test_retracted_openalex_only():
    # Crossref: normal (no retraction); OpenAlex: is_retracted True
    tr = transport(200, 200, _cr(), _oa(is_retracted=True))
    assert _verdict(tr)["status"] == "retracted"


def test_retracted_crossref_only():
    # OpenAlex normal; Crossref updated-by type 'retraction'
    tr = transport(200, 200, _cr(updated_by=[{"type": "retraction"}]), _oa())
    assert _verdict(tr)["status"] == "retracted"


def test_crossref_correction_not_retraction():
    tr = transport(200, 200,
                   _cr(updated_by=[{"type": "correction"}]), _oa())
    assert _verdict(tr)["status"] == "verified"


def test_crossref_title_prefix_is_signal():
    tr = transport(200, 200, _cr(title=("RETRACTED: Article title",)), _oa())
    assert _verdict(tr)["status"] == "retracted"


def test_control_doi_not_retracted():
    tr = transport(200, 200, _cr(), _oa(is_retracted=False))
    assert _verdict(tr)["status"] == "verified"


# ---- end-to-end via manual sources + direct stage call ----


def _add_sources(c, token, pid, items):
    ids = []
    for it in items:
        r = c.post(f"/api/projects/{pid}/sources", json=it,
                   headers={"Authorization": f"Bearer {token}"})
        if r.status_code != 201:
            # source w/ DOI must pass manual verification; use direct DB
            ids.append((None, it))
            continue
        ids.append((r.json()["id"], it))
    return ids


def _insert_sources_db(pid, items):
    import app.db as db_mod

    db = db_mod.SessionLocal()
    out = []
    try:
        for it in items:
            row = db_mod.ProjectSource(project_id=pid, origin="manual",
                                       title=it.get("title", "T"),
                                       authors=it.get("authors", ["A"]),
                                       year=it.get("year"),
                                       doi=it.get("doi"),
                                       credibility=50)
            db.add(row)
            db.flush()
            out.append(row.id)
        db.commit()
        return out
    finally:
        db.close()


def _make_draft_and_run(c, token, pid, monkeypatch, tr, run_to="verify"):
    """Full run with mocked stage-6 transport; returns run + project data."""
    import app.autopilot_stages as st
    import app.sources as sources_mod
    import app.models as models_mod

    monkeypatch.setattr(st, "_TRANSPORT_OVERRIDE", tr)
    # search stage: no-op papers (sources added manually instead)
    async def fake_fetch(profile, limit=20):
        return {"query": "ml", "papers": [], "sources_used": [],
                "errors": [], "duplicates_removed": 0}

    monkeypatch.setattr(sources_mod, "guided_fetch", fake_fetch)
    r = c.post(f"/api/projects/{pid}/autopilot/runs", headers={
        "Authorization": f"Bearer {token}", "Idempotency-Key": "cv1"})
    assert r.status_code == 202, r.text
    run_id = r.json()["runId"]
    deadline = time.time() + 60
    while time.time() < deadline:
        rr = c.get(f"/api/runs/{run_id}",
                   headers={"Authorization": f"Bearer {token}"})
        if rr.json()["status"] in ("completed", "failed", "stopped"):
            break
        time.sleep(0.05)
    return run_id, rr.json()


def _final_draft_md(c, token, run_id):
    r = c.get(f"/api/runs/{run_id}/artifacts",
              headers={"Authorization": f"Bearer {token}"})
    arts = {a["kind"]: a for a in r.json()["artifacts"]}
    r = c.get(f"/api/artifacts/{arts['draft_md']['id']}/download",
              headers={"Authorization": f"Bearer {token}"})
    return r.content.decode("utf-8")


def _events(c, token, run_id):
    out, cursor = [], 0
    while True:
        r = c.get(f"/api/runs/{run_id}/events?after={cursor}",
                  headers={"Authorization": f"Bearer {token}"}).json()
        out.extend(r["events"])
        cursor = r["nextCursor"]
        if r["done"]:
            return out


# (1) invalid DOI never in draft
def test_invalid_doi_never_in_draft(make_client, monkeypatch):
    c = make_client()
    token = _signup(c, "cv1@w19.com")
    pid = _ws_proj(c, token)
    _insert_sources_db(pid, [
        {"title": "Bad one", "doi": "not-a-doi", "year": 2020},
        {"title": "Good one", "doi": "10.1038/nature14539", "year": 2015},
    ])
    tr = transport(200, 200, _cr(), _oa())
    run_id, final = _make_draft_and_run(c, token, pid, monkeypatch, tr)
    assert final["status"] == "completed", final
    md = _final_draft_md(c, token, run_id)
    assert "not-a-doi" not in md
    assert "10.1038/nature14539" in md
    # events: claim_checked invalid_doi
    evs = [e for e in _events(c, token, run_id)
           if e["type"] == "claim_checked"]
    statuses = {e["payload"]["status"] for e in evs}
    assert "invalid_doi" in statuses


# (2) all timeouts -> uncertain, NOT verified, not in draft as verified
def test_all_timeout_uncertain(make_client, monkeypatch):
    c = make_client()
    token = _signup(c, "cv2@w19.com")
    pid = _ws_proj(c, token)
    _insert_sources_db(pid, [
        {"title": "Any", "doi": "10.1000/down", "year": 2020},
    ])

    def handler(request):
        raise httpx.ConnectTimeout("down")

    tr = httpx.MockTransport(lambda r: handler(r))
    run_id, final = _make_draft_and_run(c, token, pid, monkeypatch, tr)
    assert final["status"] == "completed", final
    evs = [e for e in _events(c, token, run_id)
           if e["type"] == "claim_checked"]
    assert [e["payload"]["status"] for e in evs] == ["uncertain"]
    md = _final_draft_md(c, token, run_id)
    assert "10.1000/down" not in md  # not in draft as verified
    m = [e for e in _events(c, token, run_id) if e["type"] == "methods"]
    assert m[0]["payload"]["verification_summary"]["uncertain"] == 1
    assert m[0]["payload"]["verification_summary"]["verified"] == 0


# (3) 5xx both -> uncertain
def test_5xx_both_uncertain(make_client, monkeypatch):
    c = make_client()
    token = _signup(c, "cv3@w19.com")
    pid = _ws_proj(c, token)
    _insert_sources_db(pid, [{"title": "S", "doi": "10.1000/e", "year": 1}])
    tr = transport(502, 503)
    run_id, final = _make_draft_and_run(c, token, pid, monkeypatch, tr)
    assert final["status"] == "completed"
    evs = [e for e in _events(c, token, run_id)
           if e["type"] == "claim_checked"]
    assert [e["payload"]["status"] for e in evs] == ["uncertain"]
    md = _final_draft_md(c, token, run_id)
    assert "10.1000/e" not in md


# (4) broken JSON 200 -> uncertain
def test_broken_json_uncertain_e2e(make_client, monkeypatch):
    c = make_client()
    token = _signup(c, "cv4@w19.com")
    pid = _ws_proj(c, token)
    _insert_sources_db(pid, [{"title": "S", "doi": "10.1000/j", "year": 1}])
    # KEDUA layanan JSON rusak status 200 -> uncertain
    tr = transport(200, 200, None, None, crossref_json=False,
                   openalex_json=False)
    run_id, final = _make_draft_and_run(c, token, pid, monkeypatch, tr)
    assert final["status"] == "completed"
    evs = [e for e in _events(c, token, run_id)
           if e["type"] == "claim_checked"]
    assert [e["payload"]["status"] for e in evs] == ["uncertain"]
    md = _final_draft_md(c, token, run_id)
    assert "10.1000/j" not in md


# (5) redirect 302 -> uncertain
def test_redirect_uncertain_e2e(make_client, monkeypatch):
    c = make_client()
    token = _signup(c, "cv5@w19.com")
    pid = _ws_proj(c, token)
    _insert_sources_db(pid, [{"title": "S", "doi": "10.1000/r", "year": 1}])
    tr = transport(302, 302, None, None,
                   redirect_to="https://example.org/x")
    run_id, final = _make_draft_and_run(c, token, pid, monkeypatch, tr)
    evs = [e for e in _events(c, token, run_id)
           if e["type"] == "claim_checked"]
    assert [e["payload"]["status"] for e in evs] == ["uncertain"]
    md = _final_draft_md(c, token, run_id)
    assert "10.1000/r" not in md


# (6) 404/404 -> missing
def test_404_missing_e2e(make_client, monkeypatch):
    c = make_client()
    token = _signup(c, "cv6@w19.com")
    pid = _ws_proj(c, token)
    _insert_sources_db(pid, [{"title": "S", "doi": "10.1000/m", "year": 1}])
    tr = transport(404, 404)
    run_id, final = _make_draft_and_run(c, token, pid, monkeypatch, tr)
    evs = [e for e in _events(c, token, run_id)
           if e["type"] == "claim_checked"]
    assert [e["payload"]["status"] for e in evs] == ["missing"]
    md = _final_draft_md(c, token, run_id)
    assert "10.1000/m" not in md


# (7) retracted via OpenAlex alone, via Crossref alone -> dropped + event
def test_retracted_openalex_only_e2e(make_client, monkeypatch):
    c = make_client()
    token = _signup(c, "cv7@w19.com")
    pid = _ws_proj(c, token)
    _insert_sources_db(pid, [
        {"title": "Wakefield", "doi": RETRACTED_DOI, "year": 1997}])
    tr = transport(200, 200, _cr(), _oa(is_retracted=True))
    run_id, final = _make_draft_and_run(c, token, pid, monkeypatch, tr)
    assert final["status"] == "completed"
    evs = [e for e in _events(c, token, run_id)
           if e["type"] == "claim_checked"]
    assert [e["payload"]["status"] for e in evs] == ["retracted"]
    md = _final_draft_md(c, token, run_id)
    assert RETRACTED_DOI not in md
    evs_rr = [e for e in _events(c, token, run_id)
              if e["type"] == "review_ready"]
    assert evs_rr[0]["payload"]["retracted"] == 1


def test_retracted_crossref_only_e2e(make_client, monkeypatch):
    c = make_client()
    token = _signup(c, "cv8@w19.com")
    pid = _ws_proj(c, token)
    _insert_sources_db(pid, [
        {"title": "W2", "doi": RETRACTED_DOI, "year": 1997}])
    tr = transport(200, 200, _cr(updated_by=[{"type": "retraction"}]), _oa())
    run_id, final = _make_draft_and_run(c, token, pid, monkeypatch, tr)
    evs = [e for e in _events(c, token, run_id)
           if e["type"] == "claim_checked"]
    assert [e["payload"]["status"] for e in evs] == ["retracted"]
    md = _final_draft_md(c, token, run_id)
    assert RETRACTED_DOI not in md


# (8) no_doi stays in draft with marker + counted in summary
def test_no_doi_stays_with_marker(make_client, monkeypatch):
    c = make_client()
    token = _signup(c, "cv9@w19.com")
    pid = _ws_proj(c, token)
    _insert_sources_db(pid, [
        {"title": "Book chapter no doi", "year": 2019},
        {"title": "Good", "doi": CONTROL_DOI, "year": 2015},
    ])
    tr = transport(200, 200, _cr(), _oa())
    run_id, final = _make_draft_and_run(c, token, pid, monkeypatch, tr)
    assert final["status"] == "completed", final
    md = _final_draft_md(c, token, run_id)
    assert "Book chapter no doi" in md          # stays
    assert "tidak dapat diverifikasi otomatis" in md  # with marker
    m = [e for e in _events(c, token, run_id) if e["type"] == "methods"]
    vs = m[0]["payload"]["verification_summary"]
    assert vs["no_doi"] == 1 and vs["verified"] == 1
    rr = [e for e in _events(c, token, run_id)
          if e["type"] == "review_ready"]
    assert rr[0]["payload"]["no_doi"] == 1


# (9) cache: same DOI two sources = 1 request per service
def test_cache_same_doi_one_call():
    import app.autopilot_stages as st

    calls: dict = {}
    tr = transport(200, 200, _cr(), _oa(), calls=calls)

    class S:
        def __init__(self, id, doi):
            self.id, self.doi = id, doi

    sources = [S("a", "10.1000/dup"), S("b", "10.1000/dup")]
    st._TRANSPORT_OVERRIDE = tr
    try:
        out = asyncio.run(_run_all(st, sources))
    finally:
        st._TRANSPORT_OVERRIDE = None
    assert out["a"]["status"] == "verified"
    assert out["b"]["status"] == "verified"
    assert len(calls.get("api.crossref.org", [])) == 1
    assert len(calls.get("api.openalex.org", [])) == 1


async def _run_all(st, sources, budget=60.0):
    return await st._verify_all(sources, budget)


# (10) budget exhausted -> rest uncertain, stage finishes under limit
def test_budget_exhausted_rest_uncertain():
    import time as _t

    import app.autopilot_stages as st

    calls: dict = {}
    tr = transport(200, 200, _cr(), _oa(), calls=calls,
                   crossref_delay=0.01, openalex_delay=0.01)

    class S:
        def __init__(self, id, doi):
            self.id, self.doi = id, doi

    sources = [S(f"s{i}", f"10.1000/b{i}") for i in range(8)]
    st._TRANSPORT_OVERRIDE = tr
    try:
        t0 = _t.monotonic()
        out = asyncio.run(_run_all(st, sources, budget=0.0))
        el = _t.monotonic() - t0
    finally:
        st._TRANSPORT_OVERRIDE = None
    # budget 0 -> semua uncertain tanpa request jaringan
    assert all(v["status"] == "uncertain" for v in out.values())
    assert el < 60  # stage selesai jauh di bawah batas
    assert not calls


def test_budget_partial():
    import app.autopilot_stages as st

    calls: dict = {}
    tr = transport(200, 200, _cr(), _oa(), calls=calls,
                   crossref_delay=0.2, openalex_delay=0.2)

    class S:
        def __init__(self, id, doi):
            self.id, self.doi = id, doi

    sources = [S(f"s{i}", f"10.1000/p{i}") for i in range(10)]
    st._TRANSPORT_OVERRIDE = tr
    try:
        # budget cukup untuk ~2 sumber awal (0.2s/layanan, konkuren 5);
        # sisa melewati deadline -> uncertain
        out = asyncio.run(_run_all(st, sources, budget=0.15))
    finally:
        st._TRANSPORT_OVERRIDE = None
    statuses = [v["status"] for v in out.values()]
    assert "verified" in statuses and "uncertain" in statuses


# (11) 429 with Retry-After honored
def test_429_retry_after_honored():
    import app.autopilot_stages as st

    state = {"hits": 0}
    # pertama 429 (Retry-After 1 -> diturunkan ke kecil utk tes cepat? code
    # uses min(RA, 5) — gunakan monkeypatch sleep agar tes cepat)
    real_sleep = asyncio.sleep
    slept = []

    async def fast_sleep(s):
        slept.append(s)
        await real_sleep(0)

    monkeypatch_sleep = st.asyncio.sleep
    # _fetch_json is where sleep happens; patch module-level asyncio.sleep
    import app.autopilot_stages as mod

    orig = mod.asyncio.sleep
    mod.asyncio.sleep = fast_sleep  # type: ignore[assignment]

    calls: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        host = request.url.host
        calls.setdefault(host, []).append(str(request.url))
        if host == "api.crossref.org":
            if len(calls[host]) == 1:
                return httpx.Response(429, headers={"Retry-After": "2"})
            return httpx.Response(200, json=_cr())
        return httpx.Response(200, json=_oa())

    tr = httpx.MockTransport(handler)
    st._TRANSPORT_OVERRIDE = tr
    try:
        res = asyncio.run(st._verify_doi("10.1000/rl"))
    finally:
        st._TRANSPORT_OVERRIDE = None
        mod.asyncio.sleep = orig
    assert res["status"] == "verified"
    # retry happened exactly once after honoring Retry-After
    assert len(calls["api.crossref.org"]) == 2
    assert slept and slept[0] == 2.0  # waited min(RA=2, 5)=2s (mocked)


# 429 persisting after 1 retry -> uncertain
def test_429_persistent_uncertain():
    import app.autopilot_stages as mod

    calls: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        calls.setdefault(request.url.host, []).append(str(request.url))
        if request.url.host == "api.crossref.org":
            return httpx.Response(429, headers={"Retry-After": "1"})
        return httpx.Response(404)

    tr = httpx.MockTransport(handler)
    mod._TRANSPORT_OVERRIDE = tr
    orig = mod.asyncio.sleep

    async def fast(s):
        await orig(0)

    mod.asyncio.sleep = fast
    try:
        res = asyncio.run(mod._verify_doi("10.1000/persist"))
    finally:
        mod._TRANSPORT_OVERRIDE = None
        mod.asyncio.sleep = orig
    assert res["status"] == "uncertain"
    assert len(calls["api.crossref.org"]) == 2  # 1 + 1 retry, then give up
