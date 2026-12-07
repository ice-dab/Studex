# RUN_ID=35ef3834 BLOCKED-resume + RUN_ID=473942a4-1576-460d-9f7e-a040601354e1
"""M8b GELOMBANG 3: B5 file asli utuh, B6 transcribe ulang, B7 bahasa,
B8 ingest URL, ask-relevance poin 21.

Semua OFFLINE (fixture JSON / monkeypatch) — tidak ada jaringan.
"""

from __future__ import annotations

import asyncio
import json
import os

import pytest
from fastapi.testclient import TestClient

from app.relevance import score_relevance
from app.models import Paper


# Chain reload dari tests/test_media_queue.py + modul yang meng-import
# SessionLocal by-name (projects, autopilot_sources) agar tidak pegang DB lama.
_RELOAD_CHAIN = ("app.db", "app.deps", "app.workspace", "app.pdfstudio",
                 "app.media", "app.media_worker", "app.projects",
                 "app.autopilot_sources", "app.main")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    import importlib

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "extractive")
    monkeypatch.setenv("STUDEX_TEST_WORKER_FAST", "1")
    # STT child stub (no model load): jalur subproses tanpa whisper asli.
    import sys as _sys

    stub = os.path.join(os.path.dirname(__file__), "stt_child_stub.py")
    monkeypatch.setenv("STT_CHILD_CMD", f"{_sys.executable} {stub}")
    monkeypatch.setitem(_sys.modules, "mlx_whisper", None)  # paksa jalur child
    monkeypatch.delenv("ILMU_API_KEY", raising=False)
    import app.db as db_mod
    importlib.reload(db_mod)
    for m in _RELOAD_CHAIN:
        importlib.reload(importlib.import_module(m))
    import app.main as main_mod
    with TestClient(main_mod.app) as c:
        yield c
    import app.media_worker as mw

    mw.stop_worker()
    monkeypatch.undo()
    for m in _RELOAD_CHAIN:
        importlib.reload(importlib.import_module(m))



def _paper(**kw) -> Paper:
    return Paper(**{k: v for k, v in kw.items() if k in Paper.model_fields})


# ---- B5: file asli byte-identical setelah konversi ----


def _upload_pdf(c, h) -> str:
    import fitz

    doc = fitz.open()
    page = doc.new_page()
    page.insert_textbox(fitz.Rect(50, 50, 500, 100), "B5 original content")
    data = doc.tobytes()
    doc.close()
    r = c.post("/api/files/upload", headers=h, files={"file": ("original.pdf", data, "application/pdf")})
    assert r.status_code == 201, r.text
    return r.json()["file_id"]


def test_b5_convert_output_new_file_original_untouched(client, tmp_path):
    from tests.test_m8_backend import signup

    h = signup(client, "b5@example.com")
    c = client
    fid = _upload_pdf(c, h)
    db_row = _get_file_row(c, h, fid)
    orig_path, orig_name = db_row["path"], db_row["name"]
    before = open(orig_path, "rb").read()

    r = c.post("/api/pdf/convert", headers=h, json={"file_id": fid, "target": "txt"})
    assert r.status_code == 200, r.text
    body = r.json()
    out = _get_file_row(c, h, body["file_id"])
    # file BARU: id dan path berbeda
    assert out["id"] != fid
    assert out["path"] != orig_path
    # nama output = nama asli + sufiks (bukan menimpa "converted.txt" generik)
    assert out["name"] == "original-converted.txt"
    # file asli byte-identical
    after = open(orig_path, "rb").read()
    assert before == after
    # isi terjemahan ada
    dl = c.get(f"/api/files/download/{body['file_id']}", headers=h)
    assert "B5 original content" in dl.text
    # file asli masih ter-download sebagai PDF
    dl2 = c.get(f"/api/files/download/{fid}", headers=h)
    assert dl2.content == before


def test_b5_convert_pdf_target_original_untouched(client):
    from tests.test_m8_backend import signup

    h = signup(client, "b5b@example.com")
    import io

    data = b"hello markdown # Heading"
    r = c_post = client.post("/api/files/upload", headers=h,
                             files={"file": ("notes.txt", data, "text/plain")})
    assert r.status_code == 201
    fid = r.json()["file_id"]
    row = _get_file_row(client, h, fid)
    before = open(row["path"], "rb").read()
    r = client.post("/api/pdf/convert", headers=h, json={"file_id": fid, "target": "pdf"})
    assert r.status_code == 200, r.text
    out = _get_file_row(client, h, r.json()["file_id"])
    assert out["id"] != fid and out["path"] != row["path"]
    assert out["name"] == "notes-converted.pdf"
    assert open(row["path"], "rb").read() == before


def test_b5_split_and_compress_new_files(client):
    from tests.test_m8_backend import signup

    h = signup(client, "b5c@example.com")
    fid = _upload_pdf(client, h)
    row = _get_file_row(client, h, fid)
    before = open(row["path"], "rb").read()
    r = client.post("/api/pdf/split", headers=h, json={"file_id": fid, "pages": "1"})
    assert r.status_code == 200
    assert r.json()["file_id"] != fid
    r = client.post("/api/pdf/compress", headers=h,
                    json={"file_id": fid, "level": "light"})
    assert r.status_code == 200
    assert r.json()["file_id"] != fid
    assert open(row["path"], "rb").read() == before


def _get_file_row(c, h, fid):
    """Ambil storage_path lewat DB (endpoint tidak mengekspos path)."""
    import app.db as db_mod

    db = db_mod.SessionLocal()
    try:
        row = db.get(db_mod.WorkspaceFile, fid)
        return {"id": row.id, "path": row.storage_path, "name": row.name,
                "kind": row.kind}
    finally:
        db.close()


# ---- B6: transcribe dua kali = dua job sukses ----


def test_b6_transcribe_twice_two_jobs(client, monkeypatch):
    from tests.test_m8_backend import signup

    h = signup(client, "b6@example.com")
    wav = b"RIFF" + b"\x00" * 100
    r = client.post("/api/media/transcribe", headers=h,
                    files={"file": ("interview.wav", wav, "audio/wav")})
    assert r.status_code == 202, r.text
    fid = None
    # temukan file id yang baru dibuat (job merujuk file)
    job1 = r.json()["job_id"]

    st1 = None

    def _wait_done(c, h, jid, timeout=10.0):
        import time

        st = None
        t0 = time.monotonic()
        while time.monotonic() - t0 < timeout:
            r = c.get(f"/api/media/jobs/{jid}", headers=h)
            if r.status_code == 404:
                time.sleep(0.05)
                continue
            st = r.json()
            if st["status"] in ("done", "failed"):
                return st
            time.sleep(0.05)
        raise AssertionError(f"job {jid} tidak selesai: {st}")

    st1 = _wait_done(client, h, job1)
    assert st1["status"] == "done", st1
    assert st1["segments"]

    # transcribe KEDUA kalinya pada file yang sama: job BARU harus sukses
    import app.db as db_mod

    db = db_mod.SessionLocal()
    try:
        fid = db.get(db_mod.SttJob, job1).file_id
    finally:
        db.close()
    r = client.post("/api/media/transcribe", headers=h,
                    params={"file_id": fid})
    assert r.status_code == 202, r.text
    job2 = r.json()["job_id"]
    assert job2 != job1
    st2 = _wait_done(client, h, job2)
    assert st2["status"] == "done", st2
    assert st2["segments"]
    # dua transcript berbeda
    assert st2["transcript_id"] != st1["transcript_id"]


# ---- B7: bahasa journal + terjemahan judul/abstrak ----

FI_PAPER = {
    "id": "fi1",
    "title": "Tekoäly koulutuksessa",
    "abstract": "Tutkimme tekoälyn käyttöä opetuksessa.",
    "language": "fi",
    "citation_count": 10,
}


def test_b7_detect_language_charsets():
    from app.langdetect import detect_language

    assert detect_language("The quick brown fox jumps") == "en"
    assert detect_language(FI_PAPER["title"] + " " + FI_PAPER["abstract"]) == "fi"
    assert detect_language("") == "en"


def test_b7_translate_pure_fallback():
    from app.langdetect import translate_text

    out = translate_text("Tekoäly koulutuksessa", target="en")
    # tanpa LLM: fallback jujur = label bahasa + teks asli
    assert out["language"] == "fi"
    assert out["text"] == "Tekoäly koulutuksessa"
    assert out["mode"] == "fallback"


def test_b7_search_filters_language_openalex_param(monkeypatch):
    import app.sources as src

    captured = {}

    async def fake_oa(query, limit, language=None):
        captured["query"] = query
        captured["language"] = language
        captured["limit"] = limit
        return [_paper(id="oa1", title="Artificial Intelligence in Education",
                       abstract="AI education", language="en")]

    async def boom(query, limit, language=None):
        raise RuntimeError("no network")

    monkeypatch.setattr(src, "_fetch_semantic_scholar", boom)
    monkeypatch.setattr(src, "_fetch_openalex", fake_oa)
    monkeypatch.setattr(src, "_fetch_crossref", boom)
    monkeypatch.delenv("CORE_API_KEY", raising=False)
    monkeypatch.setattr(src, "_get_cache", lambda key: None)
    out = asyncio.run(src.guided_fetch(
        {"research_topic": "AI in education", "field": "", "level": ""}, limit=10))
    # Kontrak baru S1 (keputusan sir): filter language:en DIHAPUS dari
    # OpenAlex param. Tanpa profile.language eksplisit -> tanpa kw language
    # (None). JANGAN kembalikan default "en" lama.
    assert captured["language"] is None
    assert captured["limit"] == 10
    assert out["papers"]


def test_b7_non_en_papers_get_translated_fields(monkeypatch):
    import app.sources as src

    async def fake_oa(query, limit, language=None):
        return [_paper(id="fi1", title=FI_PAPER["title"], abstract=FI_PAPER["abstract"],
                       language="fi", citation_count=10)]

    async def boom(query, limit, language=None):
        raise RuntimeError("no network")

    monkeypatch.setattr(src, "_fetch_semantic_scholar", boom)
    monkeypatch.setattr(src, "_fetch_openalex", fake_oa)
    monkeypatch.setattr(src, "_fetch_crossref", boom)
    monkeypatch.delenv("CORE_API_KEY", raising=False)
    monkeypatch.setattr(src, "_get_cache", lambda key: None)
    out = asyncio.run(src.guided_fetch(
        {"research_topic": "AI in education", "field": "", "level": ""}, limit=10))
    assert out["papers"], "paper non-EN tidak boleh dibuang oleh reranker minim metadata"
    p = out["papers"][0]
    assert p.language == "fi"
    # Kontrak baru S1: tanpa profile.language eksplisit, guided_fetch TIDAK
    # menerjemahkan field paper (skip `not target_lang`; translate query
    # adalah tanggung jawab /api/search). Paper non-EN tetap dipertahankan.
    assert p.translated_title is None
    # Dengan target bahasa eksplisit ("en"), paper non-EN diterjemahkan:
    # tanpa LLM -> fallback jujur (teks asli + label bahasa).
    monkeypatch.delenv("ILMU_API_KEY", raising=False)
    out2 = asyncio.run(src.guided_fetch(
        {"research_topic": "AI in education", "field": "", "level": "",
         "language": "en"}, limit=10))
    assert out2["papers"]
    p2 = out2["papers"][0]
    assert p2.language == "fi"
    assert p2.translated_title is not None
    assert p2.translated_title.get("language") == "fi"


def test_b7_project_source_language_persisted_and_translated(client):
    from tests.test_m8_backend import create_project, create_ws, signup

    h = signup(client, "b7@example.com")
    wid = create_ws(client, h, "WS B7")["id"]
    pid = create_project(client, h, wid, "P")["id"]
    r = client.post(f"/api/projects/{pid}/sources", headers=h, json={
        "title": FI_PAPER["title"], "abstract": FI_PAPER["abstract"],
        "language": "fi", "year": 2021})
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    r = client.get(f"/api/workspaces/{wid}/sources", headers=h)
    assert r.status_code == 200
    s = next(x for x in r.json()["sources"] if x["id"] == sid)
    assert s["language"] == "fi"
    assert s["translated_title"] is not None
    assert s["translated_title"]["language"] == "fi"
    # terjemahan judul via LLM ketika tersedia; tanpa LLM: fallback label bahasa
    assert "text" in s["translated_title"]


# ---- B8: ingest URL untuk chat ----

FAKE_PAGE = """<html><head><title>Research Portal</title>
<meta name="description" content="Portal page about AI education research">
</head><body>
<nav>skip nav junk skip nav junk skip nav junk</nav>
<article><p>This article studies artificial intelligence in education.
Teachers use AI tools in classrooms across multiple universities.
The findings show improvement in learning outcomes.</p>
<p>Second paragraph with more detail about the methodology used here.</p>
</article>
<footer>footer junk</footer>
</body></html>"""


def test_b8_extract_readability():
    from app.ingest import extract_main_text

    out = extract_main_text(FAKE_PAGE)
    assert "artificial intelligence in education" in out["text"].lower()
    assert "skip nav junk" not in out["text"]
    assert "footer junk" not in out["text"]
    assert out["language"] == "en"


def test_b8_extract_fallback_meta(monkeypatch):
    from app import ingest

    # page tanpa <article>/<p> berarti: meta description dipakai
    page = "<html><head><title>t</title><meta name='description' content='AI education meta'></head><body><div>x</div></body></html>"
    out = ingest.extract_main_text(page)
    assert "AI education meta" in out["text"]


def test_b8_ingest_caches_and_summary(monkeypatch):
    from app import ingest

    calls = {"n": 0}

    async def fake_fetch(url):
        calls["n"] += 1
        return FAKE_PAGE

    monkeypatch.setattr(ingest, "_fetch_html", fake_fetch)
    monkeypatch.setattr(ingest, "_cache", {})
    out1 = asyncio.run(ingest.ingest_url("https://example.com/paper"))
    assert out1["ok"] is True
    assert out1["summary"]
    assert "artificial intelligence" in out1["text"].lower()
    out2 = asyncio.run(ingest.ingest_url("https://example.com/paper"))
    assert out2["cached"] is True
    assert calls["n"] == 1  # cache per URL


def test_b8_ingest_honest_failure(monkeypatch):
    from app import ingest

    async def bad_fetch(url):
        raise RuntimeError("boom")

    monkeypatch.setattr(ingest, "_fetch_html", bad_fetch)
    out = asyncio.run(ingest.ingest_url("https://example.com/unreadable"))
    assert out["ok"] is False
    assert "tidak bisa dibaca" in out["error"]


def test_b8_chat_uses_ingested_url(client, monkeypatch):
    """User paste link -> jawaban memakai isi hasil ingest, bukan 'belum ada dokumen'."""
    from tests.test_m8_backend import create_project, create_ws, signup

    h = signup(client, "b8@example.com")
    wid = create_ws(client, h, "WS B8")["id"]
    pid = create_project(client, h, wid, "P8")["id"]
    import app.projects as projects_mod
    from app import ingest

    async def fake_ingest(url, target_lang="en", user_id=None):
        # M8b-3 S1 fix (RUN_ID 0d48c6a2): produksi kini kirim user_id (F2 cache
        # per-user) — fake ikut kontrak baru; asser isi jawaban tidak berubah.
        ex = ingest.extract_main_text(FAKE_PAGE)
        return {"ok": True, "url": url, "title": ex["title"], "text": ex["text"],
                "summary": ingest.extractive_summary(ex["text"]),
                "language": ex["language"], "translated": None, "cached": False}

    # target = nama yang di-import projects.py (bukan ingest._fetch_html)
    monkeypatch.setattr(projects_mod, "ingest_url", fake_ingest)

    q = "Apa isi dari https://example.com/paper tentang?"
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask",
                    headers=h, json={"question": q})
    assert r.status_code == 200, r.text
    body = r.json()
    assert "belum ada dokumen" not in body["answer"]
    assert "artificial intelligence" in body["answer"].lower()


# ---- poin 21: POST /api/ask-relevance ----


def test_ask_relevance_relevant_paper(client):
    from tests.test_m8_backend import signup

    h = signup(client, "rel@example.com")
    r = client.post("/api/ask-relevance", headers=h, json={
        "query": "AI in education",
        "paper": {"title": "Artificial Intelligence in Education: A Review",
                  "abstract": "Applications of artificial intelligence in teaching."}})
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["relevant"] is True
    assert b["recommendation"] == "include"
    assert 0 <= b["relevance_score"] <= 100
    assert b["reasons"]
    assert "covered_concepts" in b
    assert isinstance(b["missing"], list)
    assert b["translated"] is None  # EN


def test_ask_relevance_off_topic(client):
    from tests.test_m8_backend import signup

    h = signup(client, "rel2@example.com")
    r = client.post("/api/ask-relevance", headers=h, json={
        "query": "AI in education",
        "paper": {"title": "Comments on my papers",
                  "abstract": "Personal notes about previous papers."}})
    assert r.status_code == 200
    b = r.json()
    assert b["relevant"] is False
    assert b["recommendation"] == "skip"
    assert b["missing"]


def test_ask_relevance_non_en_translated(client, monkeypatch):
    from tests.test_m8_backend import signup

    h = signup(client, "rel3@example.com")
    # paper EN dengan judul Finlandia (skenario: paper non-EN)
    r = client.post("/api/ask-relevance", headers=h, json={
        "query": "AI in education",
        "paper": {"title": "Tekoäly koulutuksessa ja opetuksessa",
                  "abstract": "Tutkimme tekoälyn ja koneoppimisen käyttöä.",
                  "language": "fi"}})
    assert r.status_code == 200
    b = r.json()
    # terjemahan disediakan (fallback jujur tanpa LLM)
    assert b["translated"] is not None
    assert b["translated"].get("title") is not None
    assert b["language"] == "fi"


def test_ask_relevance_validation(client):
    from tests.test_m8_backend import signup

    h = signup(client, "rel4@example.com")
    r = client.post("/api/ask-relevance", headers=h, json={"query": ""})
    assert r.status_code == 422
    r = client.post("/api/ask-relevance", headers=h,
                    json={"query": "x", "paper": {}})
    assert r.status_code == 422


def test_ask_relevance_auth_required(client):
    r = client.post("/api/ask-relevance",
                    json={"query": "x", "paper": {"title": "t"}})
    assert r.status_code == 401


# ---- reranker keputusan OWL: passes = covered >= required ----

OW_FIXTURE = [
    {"id": "m1", "title": "Artificial Intelligence in Education: A Review",
     "abstract": "AI in teaching and learning.", "citation_count": 200},
    {"id": "m2", "title": "Applications of artificial intelligence and machine learning in education",
     "abstract": None, "citation_count": 1, "language": "fi"},
]


def test_owl_decision_metadata_light_paper_not_discarded():
    """Konsep query tercakup judul (tanpa abstrak) -> passes walau skor rendah."""
    r = score_relevance("AI in education",
                        "Applications of artificial intelligence and machine learning in education",
                        None)
    assert r["covered"] >= r["required"]
    assert r["passes"] is True


def test_off_topic_papers_rejected_strict():
    for title, abstract in [
        ("Comments on my papers", "Personal comments."),
        ("A Workshop on How to Find Current Topics For Research", "Workshop notes."),
        ("#Trending topics in careers", "Social media trends."),
    ]:
        r = score_relevance("AI in education", title, abstract)
        assert r["passes"] is False, f"{title} harus gagal (covered < required)"
        assert r["covered"] < r["required"]


# ---- RESTORE gelombang 1-2 (kontrak lama hilang saat overwrite) ----
# Endpoint: /api/workspaces/{wid}/sources(+/prisma, /{sid}/summarize|citation),
# /api/search (relevance + source_errors), tier boundary, expansion.


def _seed_source(client, h, pid, title, abstract, cred=None):
    r = client.post(f"/api/projects/{pid}/sources", headers=h, json={
        "title": title, "abstract": abstract, "year": 2022,
        "authors": ["Doe, J."], "journal": "J Test"})
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    if cred is not None:
        import app.db as db_mod

        db = db_mod.SessionLocal()
        try:
            row = db.get(db_mod.ProjectSource, sid)
            row.credibility = cred
            db.commit()
        finally:
            db.close()
    return sid


def _ws_with_project(client, email):
    from tests.test_m8_backend import create_project, create_ws, signup

    h = signup(client, email)
    wid = create_ws(client, h, "WS W12")["id"]
    pid = create_project(client, h, wid, "P12")["id"]
    return h, wid, pid


def test_w12_tier_boundary():
    from app.scoring import tier_of

    assert tier_of(75) == "High"
    assert tier_of(74) == "Medium"
    assert tier_of(50) == "Medium"
    assert tier_of(49) == "Low"


def test_w12_workspace_sources_list_tier_and_citations(client):
    h, wid, pid = _ws_with_project(client, "w12a@example.com")
    _seed_source(client, h, pid, "Strong paper", "AI study", cred=80)
    _seed_source(client, h, pid, "Weak paper", "AI notes", cred=40)
    r = client.get(f"/api/workspaces/{wid}/sources", headers=h)
    assert r.status_code == 200, r.text
    srcs = r.json()["sources"]
    assert len(srcs) == 2
    by_title = {s["title"]: s for s in srcs}
    assert by_title["Strong paper"]["tier"] == "High"
    assert by_title["Weak paper"]["tier"] == "Low"
    assert "relevance" in by_title["Strong paper"]
    assert "citation_count" in by_title["Strong paper"]


def test_w12_sources_scoped_per_project_and_user(client):
    h, wid, pid = _ws_with_project(client, "w12b@example.com")
    _seed_source(client, h, pid, "Only mine", "AI", cred=60)
    r = client.get(f"/api/workspaces/{wid}/projects/{pid}/sources", headers=h)
    assert r.status_code == 200 and len(r.json()["sources"]) == 1
    h2 = {"Authorization": h["Authorization"]}
    other = client.post("/api/auth/signup", json={"email": "w12other@example.com",
                                                  "password": "password123"})
    h_other = {"Authorization": f"Bearer {other.json()['token']}"}
    r = client.get(f"/api/workspaces/{wid}/sources", headers=h_other)
    assert r.status_code == 404  # lintas-user tidak boleh bocor
    assert h2


def test_w12_prisma_stages(client):
    h, wid, pid = _ws_with_project(client, "w12c@example.com")
    _seed_source(client, h, pid, "High one", "AI", cred=80)
    _seed_source(client, h, pid, "Medium one", "AI", cred=60)
    _seed_source(client, h, pid, "Low one", "AI", cred=30)
    r = client.get(f"/api/workspaces/{wid}/sources/prisma", headers=h)
    assert r.status_code == 200, r.text
    st = {s["stage"]: s for s in r.json()["stages"]}
    assert st["identified"]["count"] == 3
    assert st["screened"]["count"] == 2   # cred >= 50
    assert st["included"]["count"] == 1   # tier High (>= 75)
    assert st["excluded"]["count"] == 2
    assert st["excluded"]["exclude_reasons"]
    assert r.json()["counts"]["total"] == 3


def test_w12_summarize_on_demand_cached(client):
    h, wid, pid = _ws_with_project(client, "w12d@example.com")
    sid = _seed_source(client, h, pid, "Summarize me",
                       "Artificial intelligence improves learning outcomes. "
                       "Teachers adopt tools widely.", cred=70)
    r = client.post(f"/api/workspaces/{wid}/sources/{sid}/summarize", headers=h)
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["source_id"] == sid
    assert b["cached"] is False
    assert b["mode"] in ("extractive", "ilmu")
    r2 = client.post(f"/api/workspaces/{wid}/sources/{sid}/summarize", headers=h)
    assert r2.json()["cached"] is True


def test_w12_citation_formats_and_style_validation(client):
    h, wid, pid = _ws_with_project(client, "w12e@example.com")
    sid = _seed_source(client, h, pid, "Citable paper", "AI", cred=70)
    r = client.get(f"/api/workspaces/{wid}/sources/{sid}/citation", headers=h)
    assert r.status_code == 200, r.text
    assert set(r.json()["citations"]) == {"apa", "mla", "ieee", "bibtex"}
    r = client.post(f"/api/workspaces/{wid}/sources/{sid}/citation",
                    headers=h, json={"style": "mla"})
    assert r.status_code == 200 and r.json()["style"] == "mla"
    r = client.post(f"/api/workspaces/{wid}/sources/{sid}/citation",
                    headers=h, json={"style": "chicago"})
    assert r.status_code == 422


def test_w12_source_not_found_is_404(client):
    h, wid, pid = _ws_with_project(client, "w12f@example.com")
    r = client.get(f"/api/workspaces/{wid}/sources/nope/citation", headers=h)
    assert r.status_code == 404


def test_w12_search_relevance_and_source_errors(client, monkeypatch):
    """/api/search: paper off-topic dibuang rerank, source_errors diteruskan."""
    from app import main as main_mod
    from app.models import Paper

    seen_limit = {}

    async def fake_fetch(profile, limit=20):
        seen_limit["limit"] = limit
        return {"query": profile["research_topic"], "queries": ["q"],
                "papers": [
                    Paper(id="W1", title="Artificial Intelligence in Education",
                          abstract="AI in teaching", citation_count=50, source="openalex"),
                    Paper(id="W2", title="Comments on my papers",
                          abstract="Personal notes.", citation_count=1, source="openalex"),
                ],
                "source_errors": [{"source": "crossref", "reason": "HTTP 503"}]}

    monkeypatch.setattr(main_mod, "guided_fetch", fake_fetch)
    from tests.test_m8_backend import signup

    h = signup(client, "w12g@example.com")
    assert client.post("/api/profile", headers=h, json={
        "field": "CS", "research_topic": "AI in education",
        "level": "undergraduate"}).status_code == 200
    r = client.post("/api/search", headers=h,
                    json={"query": "AI in education", "limit": 7})
    assert r.status_code == 200, r.text
    assert seen_limit["limit"] == 7  # limit param dari request diteruskan
    b = r.json()
    assert b["query"] == "AI in education"
    # Kontrak baru: reason mentah "HTTP 503" dipetakan ramah di respons
    # (main.py _friendly_source_reason); source diteruskan apa adanya.
    assert b["source_errors"] == [{"source": "crossref",
        "reason": "temporarily unavailable, showing results from other sources"}]
    assert b["queries"] == ["q"]


def test_w12_search_empty_query_422(client):
    from tests.test_m8_backend import signup

    h = signup(client, "w12h@example.com")
    assert client.post("/api/search", headers=h, json={"query": ""}).status_code == 422


def test_w12_rerank_drops_offtopic_keeps_relevant():
    from app.models import Paper
    from app.relevance import rerank

    papers = [
        Paper(id="a", title="Artificial Intelligence in Education", abstract="AI teaching",
              citation_count=10),
        Paper(id="b", title="Comments on my papers", abstract="Personal notes.",
              citation_count=500),
    ]
    kept, dropped = rerank(papers, "AI in education")
    assert [p.id for p in kept] == ["a"]
    assert kept[0].relevance is not None
    assert any(d["title"] == "Comments on my papers" for d in dropped)


def test_w12_expansion_expands_abbrev():
    from app.relevance import expand_query

    out = expand_query("AI in education")
    assert out["queries"], out
    assert any("artificial intelligence" in q.lower() for q in out["queries"]), out
    assert len(out["queries"]) <= 2


def test_w12_source_errors_of_mapping():
    from app.sources import source_errors_of

    out = source_errors_of({"source_errors": [{"source": "core", "reason": "timeout"}]})
    assert out == [{"source": "core", "reason": "timeout"}]


def test_w12_citation_chain_skips_non_openalex_ids():
    import asyncio

    from app.models import Paper
    from app.sources import citation_chain_expansion

    seeds = [Paper(id="10.1/abc", title="x", citation_count=5)]
    assert asyncio.run(citation_chain_expansion(seeds, max_extra=5)) == []


def test_b5_convert_md_html_images_names_keep_real_ext(client):
    from tests.test_m8_backend import signup

    h = signup(client, "b5d@example.com")
    fid = _upload_pdf(client, h)
    for target, want in (("md", "original-converted.md"),
                         ("html", "original-converted.html")):
        r = client.post("/api/pdf/convert", headers=h, json={"file_id": fid, "target": target})
        assert r.status_code == 200, r.text
        assert _get_file_row(client, h, r.json()["file_id"])["name"] == want
    r = client.post("/api/pdf/convert", headers=h, json={"file_id": fid, "target": "images"})
    assert r.status_code == 200, r.text
    assert _get_file_row(client, h, r.json()["file_ids"][0])["name"] == "original-page-1.png"
