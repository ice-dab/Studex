"""Wave 4 workspace file storage helper.

Layout: STUDX_WORKSPACE_DIR (default <repo>/backend/workspace)/<user_id>/<uuid hex>.<ext>
Files are stored with server-generated names; the original (sanitized) display
name is kept in the workspace_files row only. Client-provided paths are never
used — only the extension is taken from the (already allowlisted) filename.
"""
from __future__ import annotations

import os
import re
import uuid
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy.orm import Session as OrmSession

from .db import WorkspaceFile

MAX_FILE_BYTES = 25 * 1024 * 1024

ALLOWED_EXTS = {"pdf", "docx", "txt", "md", "png", "jpg", "jpeg", "mp3", "wav", "m4a", "mp4", "pptx"}
EXT_TO_KIND = {
    "pdf": "pdf", "docx": "docx", "txt": "txt", "md": "txt", "pptx": "pptx",
    "png": "image", "jpg": "image", "jpeg": "image",
    "mp3": "media", "wav": "media", "m4a": "media", "mp4": "media",
}
KIND_EXT = {"pdf": "pdf", "docx": "docx", "txt": "txt", "image": "png", "media": "mp3"}


def workspace_root() -> Path:
    default = Path(__file__).resolve().parent.parent / "workspace"
    return Path(os.environ.get("STUDX_WORKSPACE_DIR", str(default)))


def sanitize_name(filename: str) -> str:
    """Strip path components and unsafe chars; keep a display-safe basename."""
    name = os.path.basename(filename or "")
    name = name.replace("\\", "/")
    name = os.path.basename(name)
    name = re.sub(r"[^A-Za-z0-9._ -]", "_", name).strip("._ ") or "file"
    return name[:200]


def ext_of(filename: str) -> str:
    return os.path.basename(filename or "").rsplit(".", 1)[-1].lower() if "." in (filename or "") else ""


def validate_ext(filename: str) -> str:
    ext = ext_of(filename)
    if ext not in ALLOWED_EXTS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: .{ext or '(none)'}")
    return ext


def user_dir(user_id: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{32}", user_id):
        raise HTTPException(status_code=400, detail="Bad user id")
    d = workspace_root() / user_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_bytes(user_id: str, data: bytes, ext: str, name: str = "", kind: str | None = None,
               source: str = "upload", paper_id: str | None = None,
               db: OrmSession | None = None) -> WorkspaceFile:
    """Write bytes to disk under a uuid filename and register the WorkspaceFile row."""
    if len(data) > MAX_FILE_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 25MB limit")
    if ext not in ALLOWED_EXTS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: .{ext}")
    fid = uuid.uuid4().hex
    path = user_dir(user_id) / f"{fid}.{ext}"
    path.write_bytes(data)
    row = WorkspaceFile(
        id=fid, user_id=user_id, name=sanitize_name(name) or f"file.{ext}",
        kind=kind or EXT_TO_KIND.get(ext, "txt"), size_bytes=len(data),
        storage_path=str(path), source=source, paper_id=paper_id,
    )
    if db is not None:
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


def _validate_upload_magic(ext: str, handle) -> None:
    """appsec F1 T-2: .pdf uploads must start with the %PDF- magic bytes.

    Reads only the first 5 bytes, then rewinds the stream so the caller can
    read it again. docx skip: magic check is a 2-byte local-header zip sniff —
    not worth the coupling for the same threat (corrupt input still 400s in
    convert via _open_pdf_safe).
    """
    if ext != "pdf" or not hasattr(handle, "file"):
        return
    pos = handle.file.tell()
    head = handle.file.read(5)
    handle.file.seek(pos)
    if head != b"%PDF-":
        raise HTTPException(status_code=400, detail="Invalid or corrupted PDF")


def save_file_handle(user_id: str, handle, ext: str, name: str = "", kind: str | None = None,
                     source: str = "upload", db: OrmSession | None = None) -> tuple[WorkspaceFile, int]:
    """Stream an UploadFile to disk (avoids buffering 25MB fully in RAM where possible)."""
    from fastapi import UploadFile

    _validate_upload_magic(ext, handle)
    fid = uuid.uuid4().hex
    path = user_dir(user_id) / f"{fid}.{ext}"
    size = 0
    with open(path, "wb") as out:
        while True:
            chunk = handle.file.read(1024 * 1024) if hasattr(handle, "file") else handle.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > MAX_FILE_BYTES:
                out.close()
                path.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail="File exceeds 25MB limit")
            out.write(chunk)
    row = WorkspaceFile(
        id=fid, user_id=user_id, name=sanitize_name(name) or f"file.{ext}",
        kind=kind or EXT_TO_KIND.get(ext, "txt"), size_bytes=size,
        storage_path=str(path), source=source, paper_id=None,
    )
    if db is not None:
        db.add(row)
        db.commit()
        db.refresh(row)
    return row, size


def owned_file(db: OrmSession, user_id: str, file_id: str) -> WorkspaceFile:
    row = db.get(WorkspaceFile, file_id)
    if row is None or row.user_id != user_id:
        raise HTTPException(status_code=404, detail="File not found")
    return row


def download_url(file_id: str) -> str:
    return f"/api/files/download/{file_id}"
