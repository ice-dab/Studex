"""Hardening memori endpoint raster PDF (RUN_ID=19865565).

Pemicu OOM prod 2026-12-03 18:10Z/18:32Z = POST /api/media/transcribe (sudah
diperbaiki a474367 + 75ef876). Ini hardening terpisah: /api/pdf/convert
target=images dan /api/pdf/compress standard/strong me-render semua halaman;
tanpa store_shrink + batas halaman, puncak RSS tumbuh linear dgn jumlah hal.

Ukur di PROSES TERPISAH (ru_maxrss bersih) lewat scripts/oom_rss_measure.py.
Ukuran nyata (100 hal / 40 hal, scan JPEG 1600x2200): images 289MB -> 42MB,
compress 580MB -> 315MB.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys

import fitz
import pytest

os.environ.setdefault("ILMU_MODEL", "il/ilmu-glm-5.3")

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "scripts", "oom_rss_measure.py")


@pytest.fixture()
def client(make_client):
    return make_client()  # conftest: reload minimal, tidak mencemari test lain


def signup(client) -> dict:
    r = client.post("/api/auth/signup", json={"email": "oomfix@example.com", "password": "password123", "name": "OOM"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def blank_pdf(pages: int) -> bytes:
    doc = fitz.open()
    for _ in range(pages):
        doc.new_page(width=200, height=200)
    data = doc.tobytes()
    doc.close()
    return data


def upload(client, h, data: bytes) -> str:
    r = client.post("/api/files/upload", files={"file": ("x.pdf", data, "application/pdf")}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["file_id"]


def _peak_delta_mb(tmp_path, pages: int, mode: str) -> int:
    pdf = str(tmp_path / "scan.pdf")
    subprocess.run([sys.executable, SCRIPT, "--make", pdf, str(pages)], check=True, capture_output=True)
    out = subprocess.run([sys.executable, SCRIPT, pdf, mode], check=True, capture_output=True, text=True).stdout
    return int(re.search(r"delta_MB=(\d+)", out).group(1))


@pytest.mark.slow  # membuat PDF 100 hal + ukur RSS proses terpisah (~15s)
def test_convert_images_rss_bounded(tmp_path):
    d = _peak_delta_mb(tmp_path, 100, "images")  # sebelum fix ~289MB, sesudah ~42MB
    assert d < 120, f"convert images peak RSS delta {d} MB — unbounded"


@pytest.mark.slow  # PDF 40 hal + ukur RSS proses terpisah (~8s)
def test_compress_standard_rss_bounded(tmp_path):
    d = _peak_delta_mb(tmp_path, 40, "compress")  # sebelum ~580MB, sesudah ~315MB
    assert d < 450, f"compress standard peak RSS delta {d} MB — unbounded"


def test_convert_images_page_cap(client, monkeypatch):
    h = signup(client)
    import app.pdfstudio as pdf_mod
    monkeypatch.setattr(pdf_mod, "PDF_MAX_PAGES", 3)
    fid = upload(client, h, blank_pdf(5))
    res = client.post("/api/pdf/convert", json={"file_id": fid, "target": "images"}, headers=h)
    assert res.status_code == 413, res.text
    assert "too many pages" in res.json()["detail"].lower()


def test_compress_page_cap(client, monkeypatch):
    h = signup(client)
    import app.pdfstudio as pdf_mod
    monkeypatch.setattr(pdf_mod, "PDF_MAX_PAGES", 3)
    fid = upload(client, h, blank_pdf(5))
    res = client.post("/api/pdf/compress", json={"file_id": fid, "level": "standard"}, headers=h)
    assert res.status_code == 413, res.text


def test_page_cap_is_120():
    import app.pdfstudio as pdf_mod
    assert pdf_mod.PDF_MAX_PAGES == 120
