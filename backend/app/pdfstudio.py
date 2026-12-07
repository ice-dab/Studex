"""Wave 4 M-B: PDF Studio toolkit + workspace file routes.

Merge/split/compress/convert via PyMuPDF; PDF->docx via python-docx;
images->PDF via PyMuPDF. Every operation registers the output as a
workspace file (source=generated) plus a PdfToolJob audit row.
"""
from __future__ import annotations

import html
import logging
import os
import re
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urljoin

import fitz
import httpx
from docx import Document
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session as OrmSession

from .db import Document as DocumentRow, PdfToolJob, SessionLocal, TopicJournal, User, WorkspaceFile, WorkspacePaper
from .deps import current_user
from .models import (
    CleanupResponse,
    CompressRequest,
    CompressResponse,
    ConvertRequest,
    ConvertResponse,
    FileOut,
    FilesListResponse,
    MergeRequest,
    SavePaperRequest,
    SavePaperResponse,
    SplitRequest,
    ToolFileResponse,
    UploadResponse,
)
from . import workspace as ws

router = APIRouter(prefix="/api", tags=["wave4"])

PDF_MIME = "application/pdf"
MAX_PAPER_BYTES = 15 * 1024 * 1024
PAPER_TIMEOUT = httpx.Timeout(20.0, connect=5.0)
MAX_REDIRECTS = 3

# OOM fix (RUN_ID=0a262d8c): raster endpoints (convert images, compress
# standard/strong) render every page to a pixmap. A scanned 100+ page PDF
# held ~1.5GB of raster buffers in the API process (OOM-kill on t4g.small).
# Cap the page count so RSS stays bounded regardless of content.
PDF_MAX_PAGES = 120


def _render_page_shrink(doc: "fitz.Document") -> None:
    """Drop MuPDF's per-document cache of decompressed images after each page
    render — without this, every rendered page's bitmap stays in RSS for the
    life of the document (measured: +150MB per 10 scan pages)."""
    try:
        fitz.TOOLS.store_shrink(100)
    except Exception:
        pass


def _check_public_https(url: str) -> str:
    """SA-04 + M8b-3 F3: https, semua IP publik, port 443. Returns host."""
    from .ssrf_pin import check_public_https

    try:
        return check_public_https(url)
    except ValueError as e:
        msg = str(e)
        if "resolve" in msg:
            raise HTTPException(status_code=400, detail="Paper URL host does not resolve") from None
        if "port" in msg:
            raise HTTPException(status_code=400, detail="Paper URL port must be 443") from None
        raise HTTPException(status_code=400, detail="Paper URL must be a public https URL") from None


def _fetch_paper_pdf(url: str) -> bytes:
    """Fetch with SSRF guard: https+public IP, same-host redirects only, size cap, timeout.

    M8b-3 F1: DNS rebinding TOCTOU ditutup — IP hasil resolve guard DIPIN
    di URL request (Host header + SNI asli via request_kwargs), httpx tidak
    resolve ulang hostname.
    """
    from .ssrf_pin import pin_url, request_kwargs, resolve_pinned_ip

    host = _check_public_https(url)
    with httpx.Client(timeout=PAPER_TIMEOUT, follow_redirects=False) as client:
        for _ in range(MAX_REDIRECTS + 1):
            ip = resolve_pinned_ip(url)
            with client.stream("GET", pin_url(url, ip),
                               **request_kwargs(host)) as r:
                if r.is_redirect:
                    nxt = urljoin(url, r.headers.get("location", ""))
                    if _check_public_https(nxt) != host:
                        raise HTTPException(status_code=400, detail="Redirect to another host refused")
                    url = nxt
                    continue
                r.raise_for_status()
                if int(r.headers.get("content-length") or 0) > MAX_PAPER_BYTES:
                    raise HTTPException(status_code=413, detail="Paper PDF exceeds 15MB")
                buf = bytearray()
                for chunk in r.iter_bytes():
                    buf += chunk
                    if len(buf) > MAX_PAPER_BYTES:
                        raise HTTPException(status_code=413, detail="Paper PDF exceeds 15MB")
                ctype = r.headers.get("content-type", "").lower()
                if "pdf" not in ctype and not buf[:5] == b"%PDF-":
                    raise ValueError("not a pdf")
                return bytes(buf)
    raise ValueError("too many redirects")


def _db() -> OrmSession:
    return SessionLocal()


def _save(user: User, data: bytes, ext: str, name: str, kind: str | None = None,
          paper_id: str | None = None) -> WorkspaceFile:
    db = _db()
    try:
        return ws.save_bytes(user.id, data, ext, name=name, kind=kind,
                             source="generated", paper_id=paper_id, db=db)
    finally:
        db.close()


log = logging.getLogger("studex.pdfstudio")


def _job(user: User, operation: str, input_ids: list[str], output_id: str | None,
         params: dict | None) -> None:
    db = _db()
    try:
        db.add(PdfToolJob(user_id=user.id, operation=operation, input_file_ids=input_ids,
                          output_file_id=output_id, params=params, status="done"))
        db.commit()
    finally:
        db.close()


def _open_pdf_safe(path: str) -> "fitz.Document":
    """Open a stored PDF; 400 (not 500) on corrupted/mismatched content.

    appsec F1 T-1: every fitz.open on user-supplied PDF bytes must go through
    this guard so a corrupt file fails as 400, never as an unhandled 500.
    QA-021: encrypted/password-protected PDF -> 400 juga (sebelumnya 500).
    """
    try:
        doc = fitz.open(path)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid or corrupted PDF")
    if doc.needs_pass:  # QA-021: password-protected
        doc.close()
        raise HTTPException(status_code=400, detail="PDF is password protected")
    return doc


def _open_owned_pdf(user: User, file_id: str) -> tuple[WorkspaceFile, "fitz.Document"]:
    db = _db()
    try:
        row = ws.owned_file(db, user.id, file_id)
        path = row.storage_path
        kind = row.kind
    finally:
        db.close()
    if kind != "pdf":
        raise HTTPException(status_code=400, detail="Not a PDF file")
    return row, _open_pdf_safe(path)


# ---- workspace files ----


@router.get("/files", response_model=FilesListResponse)
@router.get("/library", response_model=FilesListResponse)  # W15 alias: Library page = GET /api/files
def list_files(user: User = Depends(current_user),
               workspace_id: str | None = Query(default=None, min_length=1, max_length=64),
               ) -> FilesListResponse:
    """No workspace_id: all user files (unchanged). With workspace_id: only
    files linked via workspace_papers to that owned workspace (else 404)."""
    db = _db()
    try:
        q = select(WorkspaceFile).where(WorkspaceFile.user_id == user.id)
        if workspace_id is not None:
            from .library import owned_ws, workspace_file_ids
            owned_ws(db, user.id, workspace_id)
            q = q.where(WorkspaceFile.id.in_(workspace_file_ids(user.id, workspace_id)))
        rows = db.scalars(q.order_by(WorkspaceFile.created_at.desc())).all()
        return FilesListResponse(files=[
            FileOut(id=r.id, name=r.name, kind=r.kind, size_bytes=r.size_bytes,
                    source=r.source, paper_id=r.paper_id,
                    created_at=r.created_at.isoformat() if r.created_at else None)
            for r in rows
        ])
    finally:
        db.close()


@router.post("/files/upload", status_code=201, response_model=UploadResponse)
def upload(file: UploadFile = File(...), user: User = Depends(current_user)) -> UploadResponse:
    ext = ws.validate_ext(file.filename or "")
    db = _db()
    try:
        row, _ = ws.save_file_handle(user.id, file, ext, name=file.filename or "",
                                     source="upload", db=db)
        return UploadResponse(file_id=row.id, kind=row.kind)
    finally:
        db.close()


@router.get("/files/download/{file_id}")
def download(file_id: str, user: User = Depends(current_user)) -> FileResponse:
    db = _db()
    try:
        row = ws.owned_file(db, user.id, file_id)
        path, name = row.storage_path, row.name
    finally:
        db.close()
    if not path or not __import__("os").path.exists(path):
        raise HTTPException(status_code=404, detail="File missing on disk")
    return FileResponse(path, filename=name)


@router.post("/files/save-paper", status_code=201, response_model=SavePaperResponse)
def save_paper(req: SavePaperRequest, user: User = Depends(current_user)) -> SavePaperResponse:
    db = _db()
    try:
        paper = db.get(TopicJournal, req.paper_id)
        if paper is None or paper.topic is None or paper.topic.user_id != user.id:
            raise HTTPException(status_code=404, detail="Paper not found")
        url = paper.source_url or ""
        if url.lower().endswith(".pdf") or "://arxiv.org/pdf/" in url:
            data = None
            fetch_failed: Exception | None = None
            try:
                data = _fetch_paper_pdf(url)
            except (httpx.HTTPError, ValueError) as e:
                # QA-001: catch HTTP/network/content error only, log the real
                # reason; a TypeError (kwargs/contract bug) must propagate.
                fetch_failed = e
                log.warning("save-paper PDF fetch gagal paper_id=%s url=%r: %s: %s",
                            req.paper_id, url[:120], type(e).__name__, e)
            if data:
                row = ws.save_bytes(user.id, data, "pdf", name=f"{paper.title[:80]}.pdf",
                                    source="search_saved", paper_id=paper.id, db=db)
                return SavePaperResponse(file_id=row.id, kind="pdf", note=None)
            if fetch_failed is not None:
                # QA-013: paper PUNYA direct PDF link, tapi fetch-nya gagal —
                # note jujur sesuai alasan (bukan 'no direct PDF link').
                reason = (f"HTTP {fetch_failed.response.status_code}"
                          if isinstance(fetch_failed, httpx.HTTPStatusError)
                          else type(fetch_failed).__name__)
                stub_note = (
                    f"PDF download failed ({reason}) — the direct PDF link "
                    "exists but could not be fetched. "
                    "Saved metadata stub as .txt (best-effort)."
                )
            else:
                stub_note = None
        else:
            stub_note = None
        if stub_note is None:
            stub_note = ("No direct PDF link available — "
                         "saved metadata stub as .txt (best-effort).")
        # no usable direct PDF link -> metadata stub (PRD: best-effort)
        stub = (
            f"Title: {paper.title}\n"
            f"Authors: {', '.join(paper.authors or []) or 'Unknown'}\n"
            f"Year: {paper.year or 'n.d.'}\n"
            f"DOI: {paper.doi or 'none'}\n"
            f"Source URL: {paper.source_url or 'none'}\n"
            f"PRISMA stage: {paper.prisma_stage}\n"
        )
        row = ws.save_bytes(user.id, stub.encode(), "txt", name=f"{paper.title[:80]}.txt",
                            source="search_saved", paper_id=paper.id, db=db)
        return SavePaperResponse(
            file_id=row.id, kind="txt",
            note=stub_note,
        )
    finally:
        db.close()


# ---- pdf toolkit ----


@router.post("/pdf/merge", response_model=ToolFileResponse)
def pdf_merge(req: MergeRequest, user: User = Depends(current_user)) -> ToolFileResponse:
    if len(set(req.file_ids)) != len(req.file_ids):
        raise HTTPException(status_code=400, detail="Duplicate file ids")
    out = fitz.open()
    names: list[str] = []
    try:
        for fid in req.file_ids:
            _, doc = _open_owned_pdf(user, fid)
            names.append(_.name)
            out.insert_pdf(doc)
            doc.close()
        data = out.tobytes(deflate=True)
    finally:
        out.close()
    row = _save(user, data, "pdf", "merged.pdf")
    _job(user, "merge", req.file_ids, row.id, None)
    return ToolFileResponse(file_id=row.id, download_url=ws.download_url(row.id))


PAGE_RANGE_RE = re.compile(r"^\s*(\d+)\s*(?:-\s*(\d+))?\s*$")


def parse_pages(spec: str, page_count: int) -> list[int]:
    """Parse '1-3,7' -> [0,1,2,6] (0-based). 400 on bad/out-of-range."""
    pages: list[int] = []
    for part in spec.split(","):
        m = PAGE_RANGE_RE.match(part)
        if not m:
            raise HTTPException(status_code=400, detail=f"Bad page range: {part!r}")
        lo, hi = int(m.group(1)), int(m.group(2) or m.group(1))
        if hi < lo or lo < 1 or hi > page_count:
            raise HTTPException(
                status_code=400,
                detail=f"Page range {part.strip()} out of bounds (document has {page_count} pages)",
            )
        pages.extend(range(lo - 1, hi))
    if not pages:
        raise HTTPException(status_code=400, detail="No pages selected")
    return pages


@router.post("/pdf/split", response_model=ToolFileResponse)
def pdf_split(req: SplitRequest, user: User = Depends(current_user)) -> ToolFileResponse:
    _, doc = _open_owned_pdf(user, req.file_id)
    try:
        pages = parse_pages(req.pages, doc.page_count)  # 0-based, sorted asc
        out = fitz.open()
        for p in pages:
            single = fitz.open()
            single.insert_pdf(doc, from_page=p, to_page=p)
            out.insert_pdf(single)
            single.close()
        data = out.tobytes(deflate=True)
        out.close()
    finally:
        doc.close()
    out_row = _save(user, data, "pdf", "split.pdf")
    _job(user, "split", [req.file_id], out_row.id, {"pages": req.pages})
    return ToolFileResponse(file_id=out_row.id, download_url=ws.download_url(out_row.id))


@router.post("/pdf/compress", response_model=CompressResponse)
def pdf_compress(req: CompressRequest, user: User = Depends(current_user)) -> CompressResponse:
    row, doc = _open_owned_pdf(user, req.file_id)
    before = row.size_bytes
    if doc.page_count > PDF_MAX_PAGES:
        n = doc.page_count
        doc.close()
        raise HTTPException(
            status_code=413,
            detail=f"PDF has too many pages ({n}); limit is {PDF_MAX_PAGES}",
        )
    try:
        if req.level == "light":
            # no image downsample — structural rewrite/cleanup only
            data = doc.tobytes(deflate=True, garbage=3, clean=True)
        else:
            # raster pages to rebuild images at reduced resolution:
            # standard = 2x downsample, strong = 1.5x + grayscale
            zoom = {  # render zoom relative to 3x default raster (2x/3 ~ 67% size)
                "standard": 2.0,
                "strong": 1.5,
            }[req.level]
            out = fitz.open()
            for page in doc:
                pix = page.get_pixmap(
                    matrix=fitz.Matrix(zoom, zoom),
                    colorspace=fitz.csGRAY if req.level == "strong" else fitz.csRGB,
                )
                p = out.new_page(width=page.rect.width, height=page.rect.height)
                p.insert_image(page.rect, stream=pix.tobytes("png"))
                del pix, p
                _render_page_shrink(doc)
            data = out.tobytes(deflate=True, garbage=3)
            out.close()
    finally:
        doc.close()
    # QA-044: kompresi tidak boleh memperbesar file (standard raster
    # menghasilkan 22x lebih besar untuk PDF teks kecil). Bila output >=
    # input, kembalikan bytes asli — 'compress' tidak pernah regresif.
    if len(data) >= before:
        with open(row.storage_path, "rb") as f:
            data = f.read()
    out_row = _save(user, data, "pdf", f"compressed-{req.level}.pdf")
    _job(user, "compress", [req.file_id], out_row.id, {"level": req.level})
    return CompressResponse(
        file_id=out_row.id, download_url=ws.download_url(out_row.id),
        before_bytes=before, after_bytes=out_row.size_bytes,
    )


def _output_name(src: WorkspaceFile, suffix: str, ext: str) -> str:
    """M8b B5: nama file output = nama asli + sufiks, file asli tak tersentuh.
    mis. 'report.pdf' -> 'report-converted.txt' (bukan 'converted.txt')."""
    stem = (src.name or "file").rsplit(".", 1)[0] or "file"
    return f"{stem}-{suffix}.{ext}"


def _save_new(user: User, src: WorkspaceFile, data: bytes, ext: str,
              suffix: str, kind: str | None = None,
              name_ext: str | None = None) -> WorkspaceFile:
    """Simpan output konversi sebagai file BARU (B5): nama ber-sufiks dari
    nama asli; file asli tidak pernah ditimpa. name_ext = ekstensi pada nama
    (md/html) bila beda dari ekstensi storage."""
    return _save(user, data, ext, _output_name(src, suffix, name_ext or ext), kind=kind)


@router.post("/pdf/convert", response_model=ConvertResponse)
def pdf_convert(req: ConvertRequest, user: User = Depends(current_user)) -> ConvertResponse:
    db = _db()
    try:
        src = ws.owned_file(db, user.id, req.file_id)
    finally:
        db.close()

    if req.target == "pdf":
        # md/txt/docx -> PDF (F1 round-trip); images -> PDF (M-B)
        if src.kind == "image":
            # audit T5: with-open (fd leak) + 400 on corrupted/0-byte image
            try:
                img = fitz.open(src.storage_path)
                pdf = fitz.open()
                page = pdf.new_page(width=img[0].rect.width, height=img[0].rect.height)
                with open(src.storage_path, "rb") as f:
                    page.insert_image(page.rect, stream=f.read())
                img.close()
                data = pdf.tobytes(deflate=True)
                pdf.close()
            except Exception:
                raise HTTPException(status_code=400, detail="Invalid or corrupted image file")
        elif src.kind in ("txt", "docx"):
            data = _markdown_to_pdf(_read_text(src))
        else:
            raise HTTPException(
                status_code=400,
                detail="pdf target requires an image or txt/docx (markdown) input file",
            )
        out_row = _save_new(user, src, data, "pdf", "converted")  # B5: file baru
        _job(user, "convert", [req.file_id], out_row.id, {"target": "pdf"})
        return ConvertResponse(target="pdf", file_id=out_row.id,
                               download_url=ws.download_url(out_row.id))

    if src.kind != "pdf":
        raise HTTPException(status_code=400, detail="Source must be a PDF")
    doc = _open_pdf_safe(src.storage_path)
    try:
        # QA-042: PDF hasil scan (image-only) tidak punya text layer.
        # Konversi txt/md lama menghasilkan file kosong + 200 OK tanpa OCR.
        # Deteksi: tidak ada page dengan karakter yang bisa diekstrak ->
        # 422 dengan pesan jelas (jalur OCR eksplisit belum tersedia).
        if req.target in ("txt", "md", "html", "docx"):
            if not any(page.get_text().strip() for page in doc):
                raise HTTPException(
                    status_code=422,
                    detail=("This PDF has no extractable text (likely a scanned "
                            "document). OCR is not supported yet — upload a "
                            "text-based PDF or paste the text manually."))
        if req.target == "txt":
            text = "\n\n".join(page.get_text() for page in doc)
            out_row = _save_new(user, src, text.encode(), "txt", "converted")  # B5
            _job(user, "convert", [req.file_id], out_row.id, {"target": "txt"})
            return ConvertResponse(target="txt", file_id=out_row.id,
                                   download_url=ws.download_url(out_row.id))

        if req.target == "md":
            parts: list[str] = []
            for i, page in enumerate(doc, 1):
                parts.append(f"## Page {i}\n")
                parts.append(page.get_text())
            text = "\n\n---\n\n".join(parts)
            out_row = _save_new(user, src, text.encode(), "txt", "converted",
                                kind="txt", name_ext="md")  # B5
            _job(user, "convert", [req.file_id], out_row.id, {"target": "md"})
            return ConvertResponse(target="md", file_id=out_row.id,
                                   download_url=ws.download_url(out_row.id))

        if req.target == "html":
            sections = []
            for i, page in enumerate(doc, 1):
                lines = "".join(
                    f"<p>{html.escape(line)}</p>\n"
                    for line in page.get_text().splitlines() if line.strip()
                )
                sections.append(f"<section>\n<h2>Page {i}</h2>\n{lines}</section>\n")
            page_html = (
                "<!DOCTYPE html>\n"
                '<html lang="en">\n<head>\n<meta charset="utf-8">\n'
                f"<title>{html.escape(src.name or 'document')}</title>\n</head>\n<body>\n"
                + "\n".join(sections) +
                "\n</body>\n</html>\n"
            )
            out_row = _save_new(user, src, page_html.encode(), "txt", "converted",
                                kind="txt", name_ext="html")  # B5
            _job(user, "convert", [req.file_id], out_row.id, {"target": "html"})
            return ConvertResponse(target="html", file_id=out_row.id,
                                   download_url=ws.download_url(out_row.id))

        if req.target == "docx":
            d = Document()
            for i, page in enumerate(doc, 1):
                d.add_heading(f"Page {i}", level=2)
                for para in page.get_text().splitlines():
                    if para.strip():
                        d.add_paragraph(para)
            import io

            buf = io.BytesIO()
            d.save(buf)
            out_row = _save_new(user, src, buf.getvalue(), "docx", "converted")  # B5
            _job(user, "convert", [req.file_id], out_row.id, {"target": "docx"})
            return ConvertResponse(target="docx", file_id=out_row.id,
                                   download_url=ws.download_url(out_row.id))

        if req.target == "images":
            if doc.page_count > PDF_MAX_PAGES:
                raise HTTPException(
                    status_code=413,
                    detail=f"PDF has too many pages ({doc.page_count}); limit is {PDF_MAX_PAGES}",
                )
            ids: list[str] = []
            for i, page in enumerate(doc, 1):
                png = page.get_pixmap(dpi=100).tobytes("png")
                _render_page_shrink(doc)
                r = _save_new(user, src, png, "png", f"page-{i}")  # B5: nama-1.png
                ids.append(r.id)
            _job(user, "convert", [req.file_id], ids[0] if ids else None, {"target": "images"})
            return ConvertResponse(target="images", file_ids=ids)
    finally:
        doc.close()
    raise HTTPException(status_code=400, detail="Bad target")


# ---- F1: markdown -> pdf + ephemeral cleanup ----


def _read_text(src: WorkspaceFile) -> str:
    """Read text from a workspace txt or docx file.

    audit T6: with-open (fd leak) + 400 on corrupted docx instead of a 500.
    """
    if src.kind == "txt":
        with open(src.storage_path, "rb") as f:
            return f.read().decode("utf-8", errors="replace")
    try:
        d = Document(src.storage_path)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid or corrupted docx file")
    return "\n".join(p.text for p in d.paragraphs)


MD_LINE_RE = re.compile(r"^(#{1,3})\s+(.*)$")
MD_BULLET_RE = re.compile(r"^[-*]\s+(.*)$")


def _markdown_to_pdf(md_text: str) -> bytes:
    """Mini markdown renderer -> PDF bytes via PyMuPDF.

    ponytail: supports #/##/### headings, bullet lists, paragraphs, blank-line
    separation and page breaks on <hr> (---) only. Add tables/code/inline
    styling by swapping in fitz Story API when the acceptance grows.

    audit T2: word-wrap + text flow across pages — every line is wrapped by
    measured width and flows to the next page, so no text is ever silently
    dropped (insert_textbox with a fixed box height truncated long lines).
    """
    doc = fitz.open()
    y = 0.0
    page = None
    margin_x, margin_top, margin_bottom = 45.0, 60.0, 60.0
    styles = {
        1: ("hebo", 22),
        2: ("hebo", 17),
        3: ("hebo", 14),
        0: ("helv", 11),
    }

    def new_page() -> None:
        nonlocal page, y
        page = doc.new_page()  # A4 default
        y = margin_top

    def ensure_room(line_h: float) -> None:
        if page is None or y + line_h > page.rect.height - margin_bottom:
            new_page()

    new_page()

    for line in md_text.splitlines():
        if line.strip() in ("---", "***"):
            new_page()
            continue
        m = MD_LINE_RE.match(line)
        if m:
            level, text = len(m.group(1)), m.group(2)
        elif MD_BULLET_RE.match(line):
            level, text = 0, "\u2022 " + MD_BULLET_RE.match(line).group(1)
        elif line.strip():
            level, text = 0, line
        else:
            continue  # blank
        font, size = styles[level]
        width = page.rect.width - 2 * margin_x
        line_h = size * 1.5
        box_h = size * 2.0  # insert_textbox needs >= ~size*1.8 or it writes nothing
        # word-wrap by measured width; single unbreakable words are kept
        words = text.split()
        chunks: list[str] = []
        cur = ""
        for w in words:
            cand = f"{cur} {w}".strip()
            if fitz.get_text_length(cand, fontname=font, fontsize=size) <= width or not cur:
                cur = cand
            else:
                chunks.append(cur)
                cur = w
        if cur:
            chunks.append(cur)
        for chunk in chunks:
            ensure_room(line_h)
            rc = page.insert_textbox(
                fitz.Rect(margin_x, y, margin_x + width, y + box_h),
                chunk, fontname=font, fontsize=size, align=0,
            )
            if rc < 0:  # should not happen (chunk measured to fit); page-break retry
                new_page()
                page.insert_textbox(
                    fitz.Rect(margin_x, y, margin_x + width, y + box_h),
                    chunk, fontname=font, fontsize=size, align=0,
                )
            y += line_h
        y += 6  # paragraph gap

    data = doc.tobytes(deflate=True)
    doc.close()
    return data


EPHEMERAL_SOURCES = ("upload", "generated")  # search_saved = user's saved papers, never auto-deleted


def cleanup_expired_files(ttl_hours: float | None = None, user_id: str | None = None) -> int:
    """Delete ephemeral workspace files older than ttl (all users, or one user).

    audit T3: only source in EPHEMERAL_SOURCES is deleted — search_saved
    (papers saved by the user) must survive the TTL reaper. Returns count.
    """
    ttl = ttl_hours if ttl_hours is not None else file_ttl_hours()
    cutoff = datetime.now(timezone.utc) - timedelta(hours=ttl)
    db = _db()
    try:
        linked = select(DocumentRow.file_id).where(DocumentRow.file_id.isnot(None))
        q = select(WorkspaceFile).where(
            WorkspaceFile.created_at < cutoff,
            WorkspaceFile.source.in_(EPHEMERAL_SOURCES),
            WorkspaceFile.id.not_in(linked),  # wave7: project files are permanent
            WorkspaceFile.id.not_in(select(WorkspacePaper.file_id)),  # W15: workspace papers too
        )
        if user_id is not None:
            q = q.where(WorkspaceFile.user_id == user_id)
        rows = db.scalars(q).all()
        for row in rows:
            try:
                os.unlink(row.storage_path)
            except OSError:
                pass  # already gone on disk; row still removed
            db.delete(row)
        db.commit()
        return len(rows)
    finally:
        db.close()


def file_ttl_hours() -> float:
    try:
        return max(0.0, float(os.environ.get("STUDX_FILE_TTL_HOURS", "24")))
    except ValueError:
        return 24.0


@router.post("/files/cleanup", response_model=CleanupResponse)
def files_cleanup(
    ttl_hours: float | None = Query(default=None, ge=0),
    user: User = Depends(current_user),
) -> CleanupResponse:
    """Manual ephemeral cleanup: delete workspace files older than TTL.

    audit T1: ttl_hours is clamped to >= file_ttl_hours() so ttl_hours=0
    can no longer mass-delete the user's own fresh files outside the
    default TTL contract. Still scoped to the calling user only.
    """
    default_ttl = file_ttl_hours()
    ttl = max(ttl_hours, default_ttl) if ttl_hours is not None else default_ttl
    deleted = cleanup_expired_files(ttl, user_id=user.id)
    return CleanupResponse(deleted=deleted, ttl_hours=ttl)
