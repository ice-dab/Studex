"""Deterministic credibility rubric (PRD F02).

Signals:
1. Citation count bands relative to paper age.
2. Retraction status.
3. Predatory journal checklist (DOI presence, journal/publisher present,
   questionable-journal signs in title).
4. Metadata completeness.

No AI judging — AI only summarizes (out of scope for this stub).
"""
from __future__ import annotations

from datetime import date

from .models import CredibilityResult, Paper

QUESTIONABLE_TITLE_TOKENS = (
    "international journal of",
    "global journal of",
    "american journal of",
)


def _current_year() -> int:
    return date.today().year


def citation_band(paper: Paper) -> tuple[str, str]:
    """Band citations relative to age (PRD F02 #1)."""
    year = paper.year or _current_year()
    age = max(_current_year() - year, 1)
    cites_per_year = paper.citation_count / age
    if cites_per_year >= 40:
        band = "high"
    elif cites_per_year >= 10:
        band = "medium"
    else:
        band = "low"
    reason = (
        f"Citations: {paper.citation_count} over ~{age} year(s) "
        f"(~{cites_per_year:.1f}/year) -> band '{band}'."
    )
    return band, reason


def predatory_flags(paper: Paper) -> list[str]:
    """Publicly checkable indicators (PRD F02 #3). Not an AI detector."""
    flags: list[str] = []
    title = (paper.journal or "").lower() or (paper.title or "").lower()
    if not paper.doi:
        flags.append("No DOI present.")
    if not paper.journal:
        flags.append("Journal name missing.")
    if not paper.publisher:
        flags.append("Publisher name missing.")
    if any(tok in title for tok in QUESTIONABLE_TITLE_TOKENS) and not paper.publisher:
        flags.append("Generic journal name with no publisher — questionable-journal sign.")
    return flags


def metadata_complete(paper: Paper) -> tuple[bool, str]:
    """PRD F02 #4: journal/author/DOI metadata complete or not."""
    missing = []
    if not paper.doi:
        missing.append("DOI")
    if not paper.journal:
        missing.append("journal")
    if not paper.authors:
        missing.append("authors")
    if paper.year is None:
        missing.append("year")
    ok = not missing
    reason = (
        "Metadata complete (DOI, journal, authors, year)."
        if ok
        else f"Metadata incomplete: missing {', '.join(missing)}."
    )
    return ok, reason


def score_paper(paper: Paper) -> CredibilityResult:
    band, cite_reason = citation_band(paper)
    flags = predatory_flags(paper)
    complete, meta_reason = metadata_complete(paper)

    score = 100
    reasons: list[str] = [cite_reason]

    # M8b B4: tier mengikuti skor (High>=75, Medium 50-74, Low<50) via
    # scoring.tier_of — SATU sumber kebenaran, dites di test_m8b_*.
    from .scoring import tier_of  # local import: scoring imports credibility

    # Retraction: hard warning (PRD: retracted paper gets a clear warning).
    if paper.is_retracted:
        score -= 50
        reasons.append("RETRACTED — do not cite without checking the retraction notice.")

    # Citation band.
    if band == "low":
        score -= 15
        reasons.append("Low citation band for its age.")
    elif band == "medium":
        score -= 5
    else:
        reasons.append("High citation band for its age.")

    # Predatory checklist: each flag is a signal, capped.
    for flag in flags:
        score -= 8
        reasons.append(f"Predatory checklist: {flag}")
    if not flags:
        reasons.append("Predatory checklist: no warning signs (DOI, journal, publisher present).")

    # Metadata completeness.
    if not complete:
        score -= 10
    reasons.append(meta_reason)

    score = max(0, min(100, score))

    if paper.is_retracted:
        verdict = "Avoid: retracted paper."
    elif score >= 75:
        verdict = "Likely credible."
    elif score >= 50:
        verdict = "Mixed signals — verify before citing."
    else:
        verdict = "Weak source — high caution."

    narrative = f"{verdict} Rubric score {score}/100 ({len(flags)} predatory flag(s))."

    return CredibilityResult(
        score=score,
        citation_band=band,
        retracted=paper.is_retracted,
        predatory_flags=flags,
        metadata_complete=complete,
        reasons=reasons,
        narrative=narrative,
        tier=tier_of(score),
    )
