"""Wave 13 F3: explainable credibility score (0-100, 6 components).

TDD: RED first — these fail until app/scoring.py + wiring exist.
"""
from __future__ import annotations

import pytest

from app.models import Paper


def paper(**kw) -> Paper:
    base = dict(
        id="p1", title="A Study of Machine Learning in Education",
        authors=["A. Author", "B. Author"], year=2022, citation_count=40,
        is_retracted=False, doi="10.1/p1", journal="Good Journal of Education",
        publisher="Springer",
    )
    base.update(kw)
    return Paper(**base)  # type: ignore[arg-type]


from app.scoring import (  # noqa: E402
    DEFAULT_WEIGHTS,
    ScoreBreakdownComponent,
    normalize_weights,
    score_paper_v2,
    tier_of,
)


# 1. Retracted hard rule
def test_retracted_paper_scores_zero_and_hidden():
    r = score_paper_v2(paper(is_retracted=True))
    assert r.score == 0
    assert r.tier == "Low"
    assert r.badges == ["Retracted"]
    assert r.hidden is True
    assert any("Retracted" in reason for c in r.breakdown for reason in c.reasons)


# 2. Strong paper reaches High tier
def test_strong_paper_high_tier():
    r = score_paper_v2(paper(doc_type="article", fwci=4.0, is_doaj=True,
                             venue_h_index=80, has_abstract=True))
    assert r.score >= 75
    assert r.tier == "High"
    assert r.hidden is False


# 3. Tier boundaries
def test_tier_boundaries():
    assert tier_of(75) == "High"
    assert tier_of(74) == "Medium"
    assert tier_of(50) == "Medium"
    assert tier_of(49) == "Low"
    assert tier_of(0) == "Low"


# 4. Empty paper scores Low (not crash)
def test_empty_paper_low():
    r = score_paper_v2(Paper(id="e", title=""))
    assert 0 <= r.score < 50
    assert r.tier == "Low"


# 5. FWCI used when present
def test_fwci_drives_citation_component():
    hi = score_paper_v2(paper(fwci=5.0))
    lo = score_paper_v2(paper(fwci=0.1))
    hi_c = next(c for c in hi.breakdown if c.name == "citation_impact")
    lo_c = next(c for c in lo.breakdown if c.name == "citation_impact")
    assert hi_c.points > lo_c.points


# 6. Citation percentile fallback when no FWCI
def test_citation_percentile_fallback():
    old = score_paper_v2(paper(year=2015, citation_count=500))  # 50+ cites/yr
    new = score_paper_v2(paper(year=2024, citation_count=0))
    oc = next(c for c in old.breakdown if c.name == "citation_impact")
    nc = next(c for c in new.breakdown if c.name == "citation_impact")
    assert oc.points > nc.points


# 7. DOAJ boost in venue component
def test_doaj_boost_venue():
    with_doaj = score_paper_v2(paper(is_doaj=True))
    without = score_paper_v2(paper())
    w = next(c for c in with_doaj.breakdown if c.name == "venue")
    wo = next(c for c in without.breakdown if c.name == "venue")
    assert w.points > wo.points


# 8. Predatory flags penalize venue
def test_predatory_penalty_venue():
    flagged = score_paper_v2(paper(journal="International Journal of Everything",
                                   publisher=None))
    clean = score_paper_v2(paper())
    f = next(c for c in flagged.breakdown if c.name == "venue")
    c = next(c for c in clean.breakdown if c.name == "venue")
    assert f.points < c.points
    assert f.reasons  # explainable


# 9. doc_type ordering: article > conference > preprint
def test_doc_type_ordering():
    art = score_paper_v2(paper(doc_type="article"))
    conf = score_paper_v2(paper(doc_type="conference"))
    pre = score_paper_v2(paper(doc_type="preprint"))
    a = next(c for c in art.breakdown if c.name == "doc_type")
    cf = next(c for c in conf.breakdown if c.name == "doc_type")
    p = next(c for c in pre.breakdown if c.name == "doc_type")
    assert a.points > cf.points > p.points


# 10. Author/institution heuristic
def test_author_institution_component():
    ok = score_paper_v2(paper(authors=["A", "B", "C"]))
    bad = score_paper_v2(paper(authors=[]))
    o = next(c for c in ok.breakdown if c.name == "author")
    b = next(c for c in bad.breakdown if c.name == "author")
    assert o.points > b.points


# 11. Recency preference changes score (no persist)
def test_recency_preference():
    old_paper = paper(year=2012)
    pref_new = score_paper_v2(old_paper, recency_preference="recent")
    pref_old = score_paper_v2(old_paper, recency_preference="older")
    neutral = score_paper_v2(old_paper)
    r_new = next(c for c in pref_new.breakdown if c.name == "recency")
    r_old = next(c for c in pref_old.breakdown if c.name == "recency")
    r_neu = next(c for c in neutral.breakdown if c.name == "recency")
    assert r_old.points > r_neu.points > r_new.points


# 12. Integrity component: DOI + abstract + no concern
def test_integrity_component():
    full = score_paper_v2(paper(has_abstract=True))
    missing = score_paper_v2(paper(doi=None, has_abstract=False))
    f = next(c for c in full.breakdown if c.name == "integrity")
    m = next(c for c in missing.breakdown if c.name == "integrity")
    assert f.points > m.points


# 13. Custom weights change score
def test_custom_weights_change_score():
    base = score_paper_v2(paper())
    w = {"citation_impact": 100, "venue": 0, "doc_type": 0, "author": 0,
         "recency": 0, "integrity": 0}
    only_cite = score_paper_v2(paper(fwci=0.05), weights=w)
    assert only_cite.score < base.score


# 14. Weight validation + normalization
def test_normalize_weights_validation():
    assert normalize_weights(None) == DEFAULT_WEIGHTS
    assert normalize_weights({}) == DEFAULT_WEIGHTS
    norm = normalize_weights({"citation_impact": 50, "venue": 50})
    assert norm["citation_impact"] == 50 and norm["venue"] == 50
    # rescales to 100 total
    rs = normalize_weights({"citation_impact": 2, "venue": 2})
    assert rs["citation_impact"] == 50 and rs["venue"] == 50
    # zero total -> default
    assert normalize_weights({k: 0 for k in DEFAULT_WEIGHTS}) == DEFAULT_WEIGHTS
    with pytest.raises(ValueError):
        normalize_weights({"citation_impact": -5})
    with pytest.raises(ValueError):
        normalize_weights({"unknown_component": 10})


# 15. Score range + component weights present
def test_score_structure():
    # RUN_ID b581e5da: import in-function — test lain (route audit) me-reload
    # app.*; kelas pydantic dari import modul-level = identitas lama, objek
    # baru isinstance False walau struktur identik.
    from app.scoring import ScoreBreakdownComponent as _SBC

    r = score_paper_v2(paper())
    assert 0 <= r.score <= 100
    names = {c.name for c in r.breakdown}
    assert names == set(DEFAULT_WEIGHTS)
    for c in r.breakdown:
        assert isinstance(c, _SBC)
        assert 0 <= c.points <= 100
        assert c.reasons  # every component explains itself
    # weights sum to 100
    assert sum(DEFAULT_WEIGHTS.values()) == 100
