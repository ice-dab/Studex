"""Wave 4 M-B: PDF Studio toolkit + workspace file routes.

Merge/split/compress/convert via PyMuPDF; PDF->docx via python-docx;
images->PDF via PyMuPDF. Every operation registers the output as a
workspace file (source=generated) plus a PdfToolJob audit row.
"""
from __future__ import annotations

import re
from typing import Any

import fitz
import httpx
from docx import Document
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session as OrmSession

from .db import PdfToolJob, SessionLocal, TopicJournal, User, WorkspaceFile
from .deps import current_user
from .models import (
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
MAX_PAPER_BYTES = 25 * 1024 * 1024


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


def _job(user: User, operation: str, input_ids: list[str], output_id: str | None,
         params: dict | None) -> None:
    db = _db()
    try:
        db.add(PdfToolJob(user_id=user.id, operation=operation, input_file_ids=input_ids,
                          output_file_id=output_id, params=params, status="done"))
        db.commit()
    finally:
        db.close()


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
    try:
        doc = fitz.open(path)
    except Exception:
        raise HTTPException(status_code=400, detail="Cannot open PDF")
    return row, doc


# ---- workspace files ----


@router.get("/files", response_model=FilesListResponse)
def list_files(user: User = Depends(current_user)) -> FilesListResponse:
    db = _db()
    try:
        rows = db.scalars(
            select(WorkspaceFile).where(WorkspaceFile.user_id == user.id)
            .order_by(WorkspaceFile.created_at.desc())
        ).all()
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
            try:
                with httpx.Client(timeout=30, follow_redirects=True) as client:
                    r = client.get(url)
                    r.raise_for_status()
                ctype = r.headers.get("content-type", "").lower()
                if len(r.content) > MAX_PAPER_BYTES:
                    raise HTTPException(status_code=413, detail="Paper PDF exceeds 25MB")
                if "pdf" not in ctype and not r.content[:5] == b"%PDF-":
                    raise ValueError("not a pdf")
                data = r.content
            except HTTPException:
                raise
            except Exception:
                data = None
            if data:
                row = ws.save_bytes(user.id, data, "pdf", name=f"{paper.title[:80]}.pdf",
                                    source="search_saved", paper_id=paper.id, db=db)
                return SavePaperResponse(file_id=row.id, kind="pdf", note=None)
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
            note="No direct PDF link available — saved metadata stub as .txt (best-effort).",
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
            data = out.tobytes(deflate=True, garbage=3)
            out.close()
    finally:
        doc.close()
    out_row = _save(user, data, "pdf", f"compressed-{req.level}.pdf")
    _job(user, "compress", [req.file_id], out_row.id, {"level": req.level})
    return CompressResponse(
        file_id=out_row.id, download_url=ws.download_url(out_row.id),
        before_bytes=before, after_bytes=out_row.size_bytes,
    )


@router.post("/pdf/convert", response_model=ConvertResponse)
def pdf_convert(req: ConvertRequest, user: User = Depends(current_user)) -> ConvertResponse:
    db = _db()
    try:
        src = ws.owned_file(db, user.id, req.file_id)
    finally:
        db.close()

    if req.target == "pdf":
        # images -> PDF (M-B): single PDF from one or more workspace image files
        # input must be an image; sibling images in the same workspace are NOT
        # auto-merged — the caller uploads/converts one image per file, this
        # endpoint handles one image file -> one PDF. ponytail: multi-image
        # merge = upload images then call this per image + /api/pdf/merge.
        if src.kind != "image":
            raise HTTPException(status_code=400, detail="images->PDF requires an image input file")
        img = fitz.open(src.storage_path)
        pdf = fitz.open()
        page = pdf.new_page(width=img[0].rect.width, height=img[0].rect.height)
        page.insert_image(page.rect, stream=open(src.storage_path, "rb").read())
        img.close()
        data = pdf.tobytes(deflate=True)
        pdf.close()
        out_row = _save(user, data, "pdf", "converted.pdf")
        _job(user, "convert", [req.file_id], out_row.id, {"target": "pdf"})
        return ConvertResponse(target="pdf", file_id=out_row.id,
                               download_url=ws.download_url(out_row.id))

    if src.kind != "pdf":
        raise HTTPException(status_code=400, detail="Source must be a PDF")
    doc = fitz.open(src.storage_path)
    try:
        if req.target == "txt":
            text = "\n\n".join(page.get_text() for page in doc)
            out_row = _save(user, text.encode(), "txt", "converted.txt")
            _job(user, "convert", [req.file_id], out_row.id, {"target": "txt"})
            return ConvertResponse(target="txt", file_id=out_row.id,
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
            out_row = _save(user, buf.getvalue(), "docx", "converted.docx")
            _job(user, "convert", [req.file_id], out_row.id, {"target": "docx"})
            return ConvertResponse(target="docx", file_id=out_row.id,
                                   download_url=ws.download_url(out_row.id))

        if req.target == "images":
            ids: list[str] = []
            for i, page in enumerate(doc, 1):
                png = page.get_pixmap(dpi=100).tobytes("png")
                r = _save(user, png, "png", f"page-{i}.png")
                ids.append(r.id)
            _job(user, "convert", [req.file_id], ids[0] if ids else None, {"target": "images"})
            return ConvertResponse(target="images", file_ids=ids)
    finally:
        doc.close()
    raise HTTPException(status_code=400, detail="Bad target")
