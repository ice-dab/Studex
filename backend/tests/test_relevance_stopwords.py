"""RUN_ID=relstop-20261206-owl: kata bantu/modal bukan konsep wajib (STOP diperluas)."""
from app.models import Paper
from app.relevance import _concepts, rerank


def test_concepts_drop_modal_and_helper_words():
    cs = _concepts("can mathematics help solve real world problems")
    assert "can" not in cs and "help" not in cs
    assert len(cs) <= 5, cs


def test_rerank_keeps_paper_covering_core_concepts():
    papers = [Paper(id="p1", title="Real-World Problems as Contexts for Proof",
                    abstract="real world problems proof contexts", citation_count=3)]
    kept, dropped = rerank(papers, "can mathematics help solve real world problems")
    assert [p.id for p in kept] == ["p1"]
    assert dropped == []


def test_w12_regression_still_passes():
    papers = [
        Paper(id="a", title="Artificial Intelligence in Education", abstract="AI teaching",
              citation_count=10),
        Paper(id="b", title="Comments on my papers", abstract="Personal notes.",
              citation_count=500),
    ]
    kept, dropped = rerank(papers, "AI in education")
    assert [p.id for p in kept] == ["a"]
    assert any(d["title"] == "Comments on my papers" for d in dropped)
