"""W19: export rendering — markdown -> DOCX (python-docx) / PDF (PyMuPDF).

Renders in memory from DB content. Files are written to tmp ONLY during
render (fitz needs a path), then the bytes go into artifacts.content
(LargeBinary) — W19 state never lives on the local filesystem.
"""
from __future__ import annotations

import re
import tempfile
import os


def render_docx(markdown: str) -> bytes:
    from docx import Document

    doc = Document()
    for line in markdown.split("\n"):
        s = line.rstrip()
        if not s.strip():
            continue
        if s.startswith("# "):
            doc.add_heading(s[2:].strip(), level=1)
        elif s.startswith("## "):
            doc.add_heading(s[3:].strip(), level=2)
        elif s.startswith("### "):
            doc.add_heading(s[4:].strip(), level=3)
        else:
            doc.add_paragraph(_md_inline(s))
    import io

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _md_inline(s: str) -> str:
    # ponytail: bold/italic markdown kept as plain text; add a real run-level
    # renderer if users paste rich markdown.
    return s


def render_pdf(markdown: str) -> bytes:
    import fitz

    doc = fitz.open()
    page = doc.new_page()
    y = 72.0
    for line in markdown.split("\n"):
        s = line.rstrip()
        if not s.strip():
            y += 8
            continue
        if s.startswith("# "):
            size, bold, text = 18, True, s[2:].strip()
        elif s.startswith("## "):
            size, bold, text = 14, True, s[3:].strip()
        elif s.startswith("### "):
            size, bold, text = 12, True, s[4:].strip()
        else:
            size, bold, text = 10, False, _strip_md(s)
        font = "helv" if bold else "helv"
        # wrap at ~80 chars
        chunks = [text[i:i + 80] for i in range(0, len(text), 80)] or [""]
        for chunk in chunks:
            if y > 780:
                page = doc.new_page()
                y = 72.0
            page.insert_text((72, y), chunk, fontname=font, fontsize=size)
            y += size + 6
    import io

    buf = io.BytesIO(doc.tobytes())
    doc.close()
    return buf.getvalue()


def _strip_md(s: str) -> str:
    return re.sub(r"[*_`]", "", s)
