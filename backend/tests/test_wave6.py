"""Wave 6: pptx ingest + rule-based research advisor (Leedy-Ormrod corpus).

Deterministic tests: provider pinned to extractive (offline), advisor is
pure rule-based retrieval (no LLM). Dummy .pptx built in-test with
python-pptx; dummy proposal docs with/without each rubric element.
"""
from __future__ import annotations

import io
import os

import pytest
from fastapi.testclient import TestClient

MOCK_EMAIL = "wave6@example.com"
MOCK_PASSWORD = "password123"

# ---- pptx fixtures ----


def make_pptx(slides: list[list[str]]) -> bytes:
    """Build a small pptx: each slide = list of text lines."""
    from pptx import Presentation
    from pptx.util import Inches

    prs = Presentation()
    blank = prs.slide_layouts[6]
    for lines in slides:
        slide = prs.slides.add_slide(blank)
        for i, text in enumerate(lines):
            box = slide.shapes.add_textbox(Inches(1), Inches(1 + i), Inches(8), Inches(1))
            box.text_frame.text = text
    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


# ---- advisor dummy docs ----

GOOD_PROPOSAL = """# Research Proposal

## 1. Problem Statement
Students' manual attendance process is error-prone and slow. The manual
process causes trust and reputation issues for the faculty. This research
addresses the problem of manual attendance fraud.

## 2. Research Questions and Hypothesis
RQ1: What is the current cost issue of the manual attendance process?
RQ2: How can process efficiency be improved by automation?
Hypothesis: Automation reduces attendance processing cost by at least 30%.
Research objective: to deliver a measurable, demo-able attendance system.

## 3. Literature Review
Several prior studies reviewed the gap in attendance research; they
identify limitations and future research directions. The literature review
finds the problem gap and related prior work on face recognition and
measurement tools used in similar studies.

## 4. Methodology
This study uses a mixed methods design: a quantitative survey with
questionnaire measured on a Likert scale, and qualitative interviews
with the experimental group. A pretest-posttest control group design
is applied; the population sample is selected with random sampling.

## 5. Data Analysis
Descriptive statistics summarise the survey data; inferential statistics
(t-test, correlation between variables) are used to draw conclusions from
the sample. Validity and reliability of the instrument are checked.

## 6. Report Structure
The final research report presents the problem, method, results with
tables, interpretation of the findings, conclusion and references.
"""

BAD_DOC = """# Random Notes

Today I ate nasi goreng. The weather is sunny. My cat sleeps a lot.
Shopping list: milk, eggs, coffee. Nothing about research at all here.
"""


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "extractive")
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
    import app.advisor as adv_mod
    importlib.reload(adv_mod)
    import app.main as main_mod
    importlib.reload(main_mod)
    with TestClient(main_mod.app) as c:
        yield c


def signup(client, email=MOCK_EMAIL) -> dict:
    r = client.post("/api/auth/signup", json={"email": email, "password": MOCK_PASSWORD, "name": "W6"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def upload(client, h, data: bytes, name: str) -> str:
    r = client.post("/api/files/upload", files={"file": (name, data, "application/octet-stream")}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["file_id"]


def ask(client, h, file_id: str, question: str):
    return client.post("/api/research/ask", json={"file_id": file_id, "question": question}, headers=h)


def advise(client, h, file_id: str):
    return client.post("/api/research/advisor", json={"file_id": file_id}, headers=h)


# ---- W6-1: pptx upload + extract, citations point at slides ----


def test_pptx_upload_and_ask_slide_citation(client):
    h = signup(client)
    data = make_pptx([
        ["Introduction", "Overview of the topic"],
        ["Data Analysis", "Descriptive statistics summarise the survey data"],
        ["Conclusion", "Summary of findings"],
    ])
    fid = upload(client, h, data, "deck.pptx")
    r = ask(client, h, fid, "What summarises the survey data?")
    assert r.status_code == 200, r.text
    body = r.json()
    assert "descriptive statistics" in body["answer"].lower()
    cits = body["citations"]
    assert cits, body
    assert cits[0]["page"] == 2, cits  # Slide 2 = page 2


def test_pptx_segments_have_slide_marker(client):
    from app.research_assistant import doc_chunks

    import app.research_assistant as ra

    class _Row:
        kind = "pptx"
        storage_path = None

    data = make_pptx([["Alpha slide", "content one"], ["Beta slide", "content two"]])
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".pptx", delete=False) as f:
        f.write(data)
        path = f.name
    _Row.storage_path = path
    chunks = ra.doc_chunks(_Row)
    os.unlink(path)
    assert len(chunks) >= 2
    assert any("Slide 1" in c.text for c in chunks)
    assert any("Slide 2" in c.text for c in chunks)
    assert chunks[0].page == 1 and chunks[-1].page == 2


def test_pptx_empty_400(client):
    # pptx with no text at all
    from pptx import Presentation

    prs = Presentation()
    prs.slides.add_slide(prs.slide_layouts[6])  # blank slide, no shapes
    buf = io.BytesIO()
    prs.save(buf)
    h = signup(client, email="w6b@example.com")
    fid = upload(client, h, buf.getvalue(), "empty.pptx")
    r = ask(client, h, fid, "anything")
    assert r.status_code == 400, r.text


def test_pptx_corrupted_400(client):
    h = signup(client, email="w6c@example.com")
    fid = upload(client, h, b"not a zip file", "bad.pptx")
    r = ask(client, h, fid, "anything")
    assert r.status_code == 400, r.text


# ---- W6-2: advisor rubric ----


def test_advisor_good_doc_scores_higher_than_bad(client):
    h = signup(client)
    good = upload(client, h, GOOD_PROPOSAL.encode(), "good-proposal.md")
    bad = upload(client, h, BAD_DOC.encode(), "random-notes.md")
    r_good = advise(client, h, good)
    r_bad = advise(client, h, bad)
    assert r_good.status_code == 200, r_good.text
    assert r_bad.status_code == 200, r_bad.text
    g, b = r_good.json(), r_bad.json()
    assert g["total_score"] > b["total_score"] + 3, (g["total_score"], b["total_score"])
    # all 6 criteria present
    names = [c["criterion"] for c in g["criteria"]]
    assert len(names) == 6
    # good doc: most criteria present=True with quotes + corpus citations
    assert sum(1 for c in g["criteria"] if c["present"]) >= 5, g["criteria"]
    for c in g["criteria"]:
        if c["present"]:
            assert c["quote"], c
            assert c["corpus_citations"], c
            for cit in c["corpus_citations"]:
                assert cit["source"].startswith("CH")
                assert cit["slide"] >= 1
    # bad doc: nothing present
    assert not any(c["present"] for c in b["criteria"]), b["criteria"]


def test_advisor_rq_element_detection_differs(client):
    # doc with an explicit RQ vs same doc without -> only that criterion flips
    with_rq = "Research question: What is the effect of gamification on student motivation?"
    without_rq = "We will look at student motivation somehow eventually."
    h = signup(client, email="w6d@example.com")
    f1 = upload(client, h, with_rq.encode(), "a.md")
    f2 = upload(client, h, without_rq.encode(), "b.md")
    r1 = advise(client, h, f1).json()
    r2 = advise(client, h, f2).json()
    rq1 = next(c for c in r1["criteria"] if "RQ" in c["criterion"] or "research question" in c["criterion"].lower())
    rq2 = next(c for c in r2["criteria"] if c["criterion"] == rq1["criterion"])
    assert rq1["present"] is True
    assert rq2["present"] is False


def test_advisor_labels_itself_rule_based(client):
    h = signup(client)
    fid = upload(client, h, GOOD_PROPOSAL.encode(), "p.md")
    body = advise(client, h, fid).json()
    assert body["mode"] == "rule-based advisor"


def test_advisor_other_users_file_404(client):
    h1 = signup(client, email="w6e@example.com")
    fid = upload(client, h1, GOOD_PROPOSAL.encode(), "p.md")
    h2 = signup(client, email="w6f@example.com")
    assert advise(client, h2, fid).status_code == 404


def test_advisor_unauth_401(client):
    r = client.post("/api/research/advisor", json={"file_id": "x"})
    assert r.status_code == 401, r.text


def test_advisor_missing_file_404(client):
    h = signup(client)
    assert advise(client, h, "0" * 32).status_code == 404


def test_advisor_works_on_pptx(client):
    h = signup(client)
    data = make_pptx([
        ["Problem Statement", "Manual process causes inefficiency and cost issue"],
        ["Research Question and Hypothesis", "RQ: what is the cost issue? Hypothesis: automation reduces cost"],
    ])
    fid = upload(client, h, data, "proposal-deck.pptx")
    r = advise(client, h, fid)
    assert r.status_code == 200, r.text
    body = r.json()
    assert any(c["present"] for c in body["criteria"]), body
