"""M3 (RUN_ID=889e5a0c) — single source of truth for upload allow-lists.

Satu-satunya definisi ext -> kind/endpoint/kategori di BE (E-14).
`workspace.ALLOWED_EXTS`/`EXT_TO_KIND` dan `media.MEDIA_EXTS` derive dari sini.
xlsx = document + research_ask (openpyxl, M3); pptx = document + research_ask.
Media (png/jpg/jpeg/mp3/wav/m4a/mp4) hanya workspace/transcriber, bukan
research ask. Konverter menerima input pdf/txt/md/docx/image (pdfstudio.py).
"""
from __future__ import annotations

MAX_MB = 25

# ext -> internal kind (workspace file row kind). Hanya "md" dipetakan ke
# kind "txt" (kompatibilitas ekstraktor lama); kind lain = nama ext sendiri.
EXT_TO_KIND: dict[str, str] = {
    "pdf": "pdf", "docx": "docx", "txt": "txt", "md": "txt", "pptx": "pptx",
    "xlsx": "xlsx",
    "png": "image", "jpg": "image", "jpeg": "image",
    "mp3": "media", "wav": "media", "m4a": "media", "mp4": "media",
}

DOCUMENT_EXTS = ("pdf", "md", "txt", "docx", "pptx", "xlsx")
IMAGE_EXTS = ("png", "jpg", "jpeg")
AUDIO_EXTS = ("mp3", "wav", "m4a")
VIDEO_EXTS = ("mp4",)
MEDIA_EXTS = AUDIO_EXTS + VIDEO_EXTS

# Kategori yang boleh dipakai untuk research ask (doc_chunks/ask kind check).
RESEARCH_ASK_EXTS = ("pdf", "md", "txt", "docx", "pptx", "xlsx")
# Input yang diterima File Converter (pdfstudio /pdf/convert).
CONVERTER_EXTS = ("pdf", "md", "txt", "docx")

ALLOWED_EXTS = frozenset(EXT_TO_KIND)

# Max upload bytes per kategori (semua 25 MB — MAX_FILE_BYTES workspace.py).
MAX_FILE_BYTES = MAX_MB * 1024 * 1024


def endpoint_body() -> dict:
    """Body GET /api/filetypes (E-12) — daftar ext + max_mb, tanpa rahasia."""
    return {
        "document": list(DOCUMENT_EXTS),
        "image": list(IMAGE_EXTS),
        "audio": list(AUDIO_EXTS),
        "video": list(VIDEO_EXTS),
        "research_ask": list(RESEARCH_ASK_EXTS),
        "converter": list(CONVERTER_EXTS),
        "max_mb": MAX_MB,
    }
