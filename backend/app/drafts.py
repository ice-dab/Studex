"""F08: paper draft scaffold + IEEE/APA reference formatters (pure functions)."""
from __future__ import annotations

import re
from typing import Any

from .db import CitationStat, PaperDraft, PrismaStage, TopicJournal

SECTION_KEYS = ["abstract", "introduction", "related_work", "methodology", "results", "discussion", "references"]


def format_ieee(j: TopicJournal, n: int) -> str:
    authors = ", ".join(j.authors or []) or "Unknown"
    parts = [f"[{n}] {authors}, \"{j.title}\""]
    if j.journal:
        parts.append(f", {j.journal}")
    if j.year:
        parts.append(f", {j.year}")
    if j.doi:
        parts.append(f". doi: {j.doi}")
    return "".join(parts) + "."


def format_apa(j: TopicJournal, n: int) -> str:
    authors = ", ".join(j.authors or []) or "Unknown"
    year = f"({j.year})" if j.year else "(n.d.)"
    tail = []
    if j.journal:
        tail.append(j.journal)
    if j.doi:
        tail.append(f"https://doi.org/{j.doi}")
    out = f"[{n}] {authors} {year}. {j.title}."
    if tail:
        out += " " + ". ".join(tail) + "."
    return out


def format_reference(j: TopicJournal, n: int, style: str = "ieee") -> str:
    return format_apa(j, n) if style == "apa" else format_ieee(j, n)


def _n_counts(stage: dict[str, dict[str, Any]]) -> dict[str, int]:
    return {s: v["count"] for s, v in stage.items()}


def build_scaffold(
    journals: list[TopicJournal],
    prisma: dict[str, dict[str, Any]],
    citation_stats: dict[str, int] | None,
    topic: str,
    style: str = "ieee",
) -> dict[str, Any]:
    """Deterministic 7-section scaffold. Methodology embeds real PRISMA counts;
    results embed citation stats; references formatted from stored metadata.
    [n] markers index journals (credibility-passed set only)."""
    n = _n_counts(prisma)
    hist = citation_stats or {}
    total_years = len(hist)
    peak = max(hist, key=lambda y: hist[y]) if hist else None

    refs = "\n".join(format_reference(j, i + 1, style) for i, j in enumerate(journals))

    related = []
    for i, j in enumerate(journals, 1):
        related.append(f"[{i}] ({j.year or 'n.d.'}) {j.title} reports {j.citation_count} citations"
                       + (f" in {j.journal}" if j.journal else "") + ".")
    related_text = "\n".join(related) if related else "No credibility-passed sources available."

    sections = {
        "abstract": (
            f"Background: {topic}. We screened {n.get('identified', 0)} records, "
            f"removed {n.get('duplicates_removed', 0)} duplicates, and included "
            f"{n.get('included', 0)} credible studies. "
            "This draft summarizes the credibility-filtered evidence base."
        ),
        "introduction": (
            f"This study addresses {topic}. A guided retrieval pipeline collected "
            f"candidate literature and filtered it through a deterministic credibility rubric, "
            f"yielding {n.get('included', 0)} included studies of "
            f"{n.get('screened', 0)} screened records."
        ),
        "related_work": related_text,
        "methodology": (
            "This review follows a PRISMA-style flow. "
            f"Records identified: {n.get('identified', 0)}. "
            f"Duplicates removed: {n.get('duplicates_removed', 0)}. "
            f"Records screened: {n.get('screened', 0)}. "
            f"Records excluded at screening (relevance/retraction): "
            f"{n.get('identified', 0) - n.get('screened', 0)}. "
            f"Records assessed for eligibility (credibility threshold): "
            f"{n.get('screened', 0) - n.get('eligible', 0) - n.get('included', 0)} excluded. "
            f"Studies included: {n.get('included', 0)}."
        ),
        "results": (
            f"Citation analysis spans {total_years} publication year(s)."
            + (f" Peak year: {peak} ({hist[peak]} papers)." if peak else "")
            + " Papers per year: " + (", ".join(f"{y}: {c}" for y, c in hist.items()) or "no data") + "."
        ),
        "discussion": (
            "The credibility-filtered set discussed here cites only the included studies "
            f"({n.get('included', 0)} of {n.get('identified', 0)} identified records). "
            "Each claim in the final draft should be anchored to one of the references below "
            "via its [n] marker; unanchored claims must be verified before submission."
        ),
        "references": refs or "No references — credibility-passed set is empty.",
    }
    return {"sections": sections, "citations": [j.id for j in journals]}


def draft_from_row(draft: PaperDraft, journals: list[TopicJournal]) -> dict[str, Any]:
    return {
        "id": draft.id,
        "topic_id": draft.topic_id,
        "style": draft.style,
        "sections": draft.sections,
        "citations": draft.citations,
        "created_at": draft.created_at.isoformat() if draft.created_at else None,
        "updated_at": draft.updated_at.isoformat() if draft.updated_at else None,
    }
