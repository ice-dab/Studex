# RUN_ID=6f9b461d-997c-44df-8a7b-65de302db5ed
"""M8b poin 14: format sitasi APA/MLA/IEEE/BibTeX — fungsi murni.

Sumber data: ProjectSource row (title, authors, year, journal, doi, source_url).
"""
from __future__ import annotations

from typing import Any


def _surname(name: str) -> str:
    toks = [t for t in (name or "").split() if t]
    return toks[-1] if toks else name or ""


def _initials(name: str) -> str:
    toks = [t for t in (name or "").split() if t]
    return " ".join(f"{t[0]}." for t in toks)


def _apa_authors(authors: list[str]) -> str:
    if not authors:
        return ""
    first = f"{_surname(authors[0])}, {_initials(authors[0])}".strip()
    if len(authors) == 1:
        return first
    if len(authors) == 2:
        return f"{first}, & {_surname(authors[1])}, {_initials(authors[1])}".strip()
    rest = ", ".join(f"{_surname(a)}, {_initials(a)}" for a in authors[1:-1])
    last = f"{_surname(authors[-1])}, {_initials(authors[-1])}".strip()
    return f"{first}, {rest}, & {last}".replace(", ,", ", ")


def _year(s: Any) -> str:
    return str(s.year) if getattr(s, "year", None) else "n.d."


def _title(s: Any) -> str:
    return (getattr(s, "title", "") or "").rstrip(".")


def format_apa(s: Any) -> str:
    out = f"{_apa_authors(getattr(s, 'authors', None) or [])} ({_year(s)}). {_title(s)}."
    if getattr(s, "journal", None):
        out += f" {s.journal}."
    if getattr(s, "doi", None):
        out += f" https://doi.org/{s.doi}"
    return out.strip()


def format_mla(s: Any) -> str:
    authors = getattr(s, "authors", None) or []
    a = f"{_surname(authors[0])}, {_initials(authors[0])}." if authors else ""
    out = f"{a} \"{_title(s)}.\" "
    out += f"{s.journal}, " if getattr(s, "journal", None) else ""
    out += _year(s)
    if getattr(s, "doi", None):
        out += f", doi: {s.doi}"
    return out.strip()


def format_ieee(s: Any) -> str:
    authors = getattr(s, "authors", None) or []
    if not authors:
        a = "Unknown"
    elif len(authors) == 1:
        a = f"{_initials(authors[0])} {_surname(authors[0])}".strip()
    else:
        a = ", ".join(f"{_initials(x)} {_surname(x)}".strip() for x in authors[:-1])
        a += f", and {_initials(authors[-1])} {_surname(authors[-1])}".strip()
    out = f"{a}, \"{_title(s)},\" "
    out += f"{s.journal}, " if getattr(s, "journal", None) else ""
    out += _year(s) + "."
    if getattr(s, "doi", None):
        out += f" doi: {s.doi}."
    return out.strip()


def _bibtex_key(s: Any) -> str:
    authors = getattr(s, "authors", None) or [""]
    yr = getattr(s, "year", None) or "nd"
    first_word = next((w for w in (_title(s) or "untitled").split() if w.isalpha()), "untitled")
    return f"{_surname(authors[0])}{yr}{first_word.lower()}"


def format_bibtex(s: Any) -> str:
    fields = [
        ("author", " and ".join(getattr(s, "authors", None) or [])),
        ("title", _title(s)),
        ("year", str(getattr(s, "year", None) or "")),
        ("journal", getattr(s, "journal", None) or ""),
        ("doi", getattr(s, "doi", None) or ""),
        ("url", getattr(s, "source_url", None) or ""),
    ]
    lines = [f"@article{{{_bibtex_key(s)},"]
    for k, v in fields:
        if v:
            lines.append(f"  {k} = {{{v}}},")
    lines.append("}")
    return "\n".join(lines)


FORMATS = {"apa": format_apa, "mla": format_mla, "ieee": format_ieee,
           "bibtex": format_bibtex}


def format_all(s: Any) -> dict[str, str]:
    return {name: fn(s) for name, fn in FORMATS.items()}
