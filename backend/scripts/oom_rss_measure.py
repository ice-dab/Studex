"""Ukur peak RSS (ru_maxrss) endpoint raster PDF dgn file yg sama.
Run (cwd=backend): ../.venv/bin/python scripts/oom_rss_measure.py <pdf> <images|compress>
Buat PDF uji: ../.venv/bin/python scripts/oom_rss_measure.py --make <out.pdf> [pages]
"""
import os
import resource
import sys
import tempfile


def make(out: str, pages: int) -> None:
    import fitz
    import numpy as np
    doc = fitz.open()
    for i in range(pages):
        lo = np.random.default_rng(i).integers(0, 255, (275, 200, 3), dtype="uint8")
        arr = np.repeat(np.repeat(lo, 8, 0), 8, 1)  # 2200x1600 RGB blocky: JPEG kecil, raster besar
        pm = fitz.Pixmap(fitz.csRGB, 1600, 2200, arr.tobytes(), False)
        p = doc.new_page(width=595, height=842)
        p.insert_image(p.rect, stream=pm.tobytes("jpeg", jpg_quality=70))
    doc.save(out, deflate=True)
    print(out, os.path.getsize(out), "bytes", pages, "pages")


def measure(pdf: str, mode: str) -> None:
    d = tempfile.mkdtemp()
    os.environ.update(DATABASE_URL=f"sqlite:///{d}/t.db", STUDX_WORKSPACE_DIR=f"{d}/ws",
                      STUDX_CLEANUP_DISABLED="1", ILMU_MODEL="x")
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    from fastapi.testclient import TestClient
    import app.main as m
    with TestClient(m.app) as c:
        t = c.post("/api/auth/signup", json={"email": "m@e.com", "password": "password123", "name": "m"}).json()["token"]
        h = {"Authorization": f"Bearer {t}"}
        fid = c.post("/api/files/upload", files={"file": ("s.pdf", open(pdf, "rb").read(), "application/pdf")},
                     headers=h).json()["file_id"]
        mb = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6  # macOS: bytes
        base = mb()
        if mode == "images":
            r = c.post("/api/pdf/convert", json={"file_id": fid, "target": "images"}, headers=h)
        else:
            r = c.post("/api/pdf/compress", json={"file_id": fid, "level": "standard"}, headers=h)
        print(r.text[:150] if r.status_code != 200 else "", f"mode={mode} status={r.status_code} base_MB={base:.0f} peak_MB={mb():.0f} delta_MB={mb()-base:.0f}")


if __name__ == "__main__":
    if sys.argv[1] == "--make":
        make(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 100)
    else:
        measure(sys.argv[1], sys.argv[2])
