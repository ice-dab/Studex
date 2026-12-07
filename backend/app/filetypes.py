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


# M8 (RUN_ID=71672d6c): target metadata untuk pop-up konversi/transkripsi.
# Deskripsi EN+BM — kontrak: {ext,label,description,description_bm}.
CONVERT_TARGETS: list[dict] = [
    {"ext": "pdf", "label": "PDF",
     "description": "Print-ready document, keeps layout.",
     "description_bm": "Dokumen sedia cetak, susun atur kekal."},
    {"ext": "txt", "label": "Plain text",
     "description": "Simple universal text, opens anywhere.",
     "description_bm": "Teks ringkas universal, boleh dibuka di mana-mana."},
    {"ext": "md", "label": "Markdown",
     "description": "Lightweight formatted text for notes and docs.",
     "description_bm": "Teks berformat ringan untuk nota dan dokumen."},
    {"ext": "docx", "label": "Word",
     "description": "Editable document for assignments and drafts.",
     "description_bm": "Dokumen boleh sunting untuk tugasan dan draf."},
    {"ext": "html", "label": "Web page",
     "description": "Page viewable in any web browser.",
     "description_bm": "Halaman boleh dibuka dalam pelayar web."},
    {"ext": "images", "label": "Images (PNG)",
     "description": "Each page becomes a PNG picture.",
     "description_bm": "Setiap halaman menjadi gambar PNG."},
]

TRANSCRIBE_TARGETS: list[dict] = [
    {"ext": "txt", "label": "Plain text",
     "description": "Transcript as simple searchable text.",
     "description_bm": "Transkrip sebagai teks ringkas boleh cari."},
    {"ext": "docx", "label": "Word",
     "description": "Formatted transcript with summary and quotes.",
     "description_bm": "Transkrip berformat dengan ringkasan dan petikan."},
]

_CONVERSION_INPUTS = frozenset(CONVERTER_EXTS) | frozenset(IMAGE_EXTS)
_TRANSCRIBE_INPUTS = frozenset(MEDIA_EXTS)


def targets_body(kind: str, ext: str) -> dict:
    """M8: GET /api/convert|transcribe/targets?ext=<now> body.

    Jenis sama dengan input DIBLOKIR (tidak dikembalikan, bukan hanya ditandai).
    ext invalid -> ValueError (422 di route).
    """
    ext = ext.strip().lower().lstrip(".")
    pool = _CONVERSION_INPUTS if kind == "convert" else _TRANSCRIBE_INPUTS
    if ext not in pool:
        raise ValueError(f"unsupported ext: {ext}")
    # images = target khusus input pdf; input image tidak menawarkan 'images'
    base = CONVERT_TARGETS if kind == "convert" else TRANSCRIBE_TARGETS
    blocked = {"md"} if ext in ("md", "txt") else set()
    if kind == "convert":
        if ext == "pdf":
            blocked.add("images")
        if ext in IMAGE_EXTS:
            blocked.update(t for t in ("md", "txt", "html", "images"))
    if ext == "txt":
        blocked.add("txt")
    out = [dict(t) for t in base if t["ext"] != ext and t["ext"] not in blocked]
    return {"source_ext": ext, "targets": out}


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
