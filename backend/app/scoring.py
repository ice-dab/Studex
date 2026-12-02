"""W13 F3: explainable credibility score 0-100 (spec AI-RESEARCH-MODULE §F3).

Six weighted components (defaults 25/25/15/10/10/15):
- citation_impact 25: OpenAlex FWCI when present, else citation percentile
  vs age fallback.
- venue 25: OpenAlex source metrics (2yr_mean_citedness, h_index, is_in_doaj);
  DOAJ boost; predatory signs penalized (reuses credibility.predatory_flags).
- doc_type_peer_review 15: article/review > conference > preprint/other.
- author_institution 10: heuristic — sane author count + metadata present.
- recency 10: user recency_preference (recent|older|neutral, default neutral).
- integrity 15: DOI present, abstract present, no expression of concern.

HARD RULE: is_retracted -> score 0, badge "Retracted", hidden=True.

Old credibility.score_paper stays untouched; adapters at the boundary.
"""
from __future__ import annotations

from datetime import date

from .credibility import QUESTIONABLE_TITLE_TOKENS
from .models import CredibilityResultV2, Paper, ScoreBreakdownComponent

DEFAULT_WEIGHTS: dict[str, int] = {
    "citation_impact": 25,
    "venue": 25,
    "doc_type": 15,
    "author": 10,
    "recency": 10,
    "integrity": 15,
}

_WEIGHT_ALIASES = {
    "citation_impact": "citation_impact",
    "venue": "venue",
    "doc_type": "doc_type",
    "doc_type_peer_review": "doc_type",
    "author": "author",
    "author_institution": "author",
    "recency": "recency",
    "integrity": "integrity",
}


def normalize_weights(weights: dict[str, int] | None) -> dict[str, int]:
    """Validate + rescale user weights to sum 100. Unknown/negative -> ValueError.

    Empty/None -> defaults. All-zero -> defaults (degenerate, no signal).
    """
    if not weights:
        return dict(DEFAULT_WEIGHTS)
    norm: dict[str, int] = {}
    for k, v in weights.items():
        key = _WEIGHT_ALIASES.get(str(k).strip().lower())
        if key is None:
            raise ValueError(f"unknown weight component: {k}")
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            raise ValueError(f"weight for {k} must be a number")
        if v < 0:
            raise ValueError(f"weight for {k} must be >= 0")
        norm[key] = norm.get(key, 0) + v
    total = sum(norm.values())
    if total == 0:
        return dict(DEFAULT_WEIGHTS)
    if set(norm) != set(DEFAULT_WEIGHTS):
        # fill missing with 0, then rescale
        norm = {k: norm.get(k, 0) for k in DEFAULT_WEIGHTS}
    if total == 100 and all(isinstance(v, int) for v in norm.values()):
        return norm
    scaled = {k: v * 100 / total for k, v in norm.items()}
    # largest-remainder rounding so components sum to exactly 100
    floored = {k: int(v) for k, v in scaled.items()}
    remainder = 100 - sum(floored.values())
    order = sorted(scaled, key=lambda k: scaled[k] - floored[k], reverse=True)
    for k in order[:remainder]:
        floored[k] += 1
    return floored


def tier_of(score: int) -> str:
    if score >= 75:
        return "High"
    if score >= 50:
        return "Medium"
    return "Low"


def _current_year() -> int:
    return date.today().year


def _clamp(points: float) -> int:
    return max(0, min(100, round(points)))


def _citation_impact(p: Paper) -> tuple[int, list[str]]:
    reasons: list[str] = []
    if p.fwci is not None:
        # FWCI ~1 = field average. 3+ = very highly cited.
        if p.fwci >= 3:
            pts = 100
        elif p.fwci >= 1.5:
            pts = 80
        elif p.fwci >= 0.75:
            pts = 55
        else:
            pts = 25
        reasons.append(f"FWCI {p.fwci:.2f} (field average = 1.0).")
        return pts, reasons
    # fallback: citation percentile vs paper age
    year = p.year or _current_year()
    age = max(_current_year() - year, 1)
    cites_per_year = (p.citation_count or 0) / age
    if cites_per_year >= 40:
        pts, band = 100, "high"
    elif cites_per_year >= 10:
        pts, band = 70, "medium"
    elif cites_per_year >= 2:
        pts, band = 45, "low-mid"
    else:
        pts, band = 15, "low"
    reasons.append(
        f"Citations {p.citation_count or 0} over ~{age} year(s) "
        f"(~{cites_per_year:.1f}/year) -> band '{band}' (FWCI unavailable)."
    )
    return pts, reasons


def _venue(p: Paper) -> tuple[int, list[str]]:
    pts = 0.0
    reasons: list[str] = []
    if p.venue_citedness is not None:
        if p.venue_citedness >= 3:
            pts += 35
            reasons.append(f"Venue 2yr mean citedness {p.venue_citedness:.1f} (high).")
        elif p.venue_citedness >= 1:
            pts += 20
            reasons.append(f"Venue 2yr mean citedness {p.venue_citedness:.1f} (average+).")
        else:
            reasons.append(f"Venue 2yr mean citedness {p.venue_citedness:.1f} (low).")
    if p.venue_h_index is not None:
        if p.venue_h_index >= 100:
            pts += 30
            reasons.append(f"Venue h-index {p.venue_h_index} (top-tier).")
        elif p.venue_h_index >= 40:
            pts += 20
            reasons.append(f"Venue h-index {p.venue_h_index} (strong).")
        elif p.venue_h_index >= 10:
            pts += 10
            reasons.append(f"Venue h-index {p.venue_h_index} (moderate).")
        else:
            reasons.append(f"Venue h-index {p.venue_h_index} (low).")
    if p.is_doaj:
        pts += 20
        reasons.append("Venue indexed in DOAJ (legitimate OA journal).")
    if p.journal and p.publisher:
        pts += 15
        reasons.append(f"Journal and publisher identified: {p.journal} / {p.publisher}.")
    # predatory signs (subset of old credibility.predatory_flags)
    title = (p.journal or "").lower()
    if any(tok in title for tok in QUESTIONABLE_TITLE_TOKENS) and not p.publisher:
        pts -= 30
        reasons.append("Generic journal name with no publisher — predatory-journal sign.")
    if not p.journal:
        pts -= 15
        reasons.append("Journal name missing — venue quality unknown.")
    if not reasons:
        reasons.append("No venue metrics available.")
    return _clamp(pts), reasons


_DOC_TYPE_POINTS = {
    "article": 100, "review": 100,
    "conference": 60, "proceedings-article": 60,
    "preprint": 30, "book-chapter": 50, "other": 30,
}


def _doc_type(p: Paper) -> tuple[int, list[str]]:
    dt = (p.doc_type or "").strip().lower()
    pts = _DOC_TYPE_POINTS.get(dt)
    if pts is None:
        # heuristik: conference-ish words
        if any(w in (p.journal or "").lower() for w in ("conference", "proceedings", "symposium")):
            dt, pts = "conference", 60
        else:
            dt, pts = "unknown", 40
    reason = {
        100: f"Document type '{dt}' — peer-reviewed journal article/review.",
        60: f"Document type '{dt}' — conference paper, review varies by venue.",
        50: f"Document type '{dt}' — book chapter, editorial review varies.",
        40: f"Document type '{dt}' — not verifiable as peer-reviewed.",
        30: f"Document type '{dt}' — preprint/other, not peer-reviewed.",
    }[pts]
    return pts, [reason]


def _author_institution(p: Paper) -> tuple[int, list[str]]:
    n = len(p.authors or [])
    pts = 0.0
    reasons: list[str] = []
    if 1 <= n <= 10:
        pts += 50
        reasons.append(f"{n} author(s) — plausible team size.")
    elif n > 10:
        pts += 25
        reasons.append(f"{n} authors — very large consortium (authorship diluted).")
    else:
        reasons.append("No author list available.")
    # ponytail: institusi tak tersedia di metadata sumber saat ini; proxy =
    # afiliasi terdeteksi via journal+publisher lengkap. Upgrade saat
    # authorships.institutions diparse dari OpenAlex.
    if p.journal and p.publisher and n >= 1:
        pts += 30
        reasons.append("Institutional signals present via indexed venue/publisher.")
    if n and any(a.strip() for a in p.authors):
        pts += 20
        reasons.append("Author names resolvable.")
    return _clamp(pts), reasons


def _recency(p: Paper, pref: str) -> tuple[int, list[str]]:
    pref = (pref or "neutral").strip().lower()
    if pref not in ("recent", "older", "neutral"):
        pref = "neutral"
    year = p.year
    if year is None:
        return 50, [f"Publication year unknown (preference '{pref}')."]
    age = max(_current_year() - year, 0)
    reasons = [f"Published {year} ({age} year(s) old), preference '{pref}'."]
    if pref == "neutral":
        if age <= 2:
            return 80, reasons
        if age <= 5:
            return 65, reasons
        if age <= 10:
            return 50, reasons
        return 35, reasons
    if pref == "recent":
        if age <= 2:
            return 100, reasons
        if age <= 5:
            return 70, reasons
        if age <= 10:
            return 35, reasons
        return 10, reasons
    # pref == "older": paper klasik dihargai
    if age >= 15:
        return 100, reasons
    if age >= 10:
        return 85, reasons
    if age >= 5:
        return 65, reasons
    return 30, reasons


def _integrity(p: Paper) -> tuple[int, list[str]]:
    pts = 0.0
    reasons: list[str] = []
    if p.doi:
        pts += 40
        reasons.append(f"DOI registered: {p.doi}.")
    else:
        reasons.append("No DOI — hard to verify or cite.")
    if p.has_abstract:
        pts += 30
        reasons.append("Abstract available for verification.")
    else:
        reasons.append("No abstract — content not verifiable from metadata.")
    if p.expression_of_concern:
        pts -= 30
        reasons.append("Expression of concern recorded for this record.")
    else:
        pts += 30
        reasons.append("No expression of concern.")
    return _clamp(pts), reasons


_COMPONENTS = {
    "citation_impact": _citation_impact,
    "venue": _venue,
    "doc_type": _doc_type,
    "author": _author_institution,
    "integrity": _integrity,
}


def score_paper_v2(
    paper: Paper,
    weights: dict[str, int] | None = None,
    recency_preference: str = "neutral",
) -> CredibilityResultV2:
    """Explainable 0-100 score. Custom weights are NOT persisted by callers."""
    w = normalize_weights(weights)
    breakdown: list[ScoreBreakdownComponent] = []

    # HARD RULE: retracted -> 0, badge, hidden
    if paper.is_retracted:
        comp_pts: dict[str, int] = {k: 0 for k in DEFAULT_WEIGHTS}
        comp_reasons: dict[str, list[str]] = {
            k: ["Retracted — all components zeroed."] for k in DEFAULT_WEIGHTS
        }
    else:
        comp_pts = {}
        comp_reasons = {}
        for name in DEFAULT_WEIGHTS:
            if name == "recency":
                pts, rs = _recency(paper, recency_preference)
            else:
                pts, rs = _COMPONENTS[name](paper)
            comp_pts[name] = pts
            comp_reasons[name] = rs

    total = 0
    for name in DEFAULT_WEIGHTS:
        pts = comp_pts[name]
        breakdown.append(ScoreBreakdownComponent(
            name=name, weight=w[name], points=pts, reasons=comp_reasons[name],
        ))
        total += pts * w[name]

    score = round(total / 100)
    score = max(0, min(100, score))
    badges: list[str] = []
    if paper.is_retracted:
        badges.append("Retracted")
        score = 0
    return CredibilityResultV2(
        score=score,
        tier=tier_of(score),
        badges=badges,
        hidden=paper.is_retracted,
        breakdown=breakdown,
        weights=w,
    )
