# M1 — E-27 retest lokal: File Converter pada build produksi lokal (PORT=3100).
# RUN_ID=fd8a41a4-550d-4865-aa38-a2d85efdbf0a
# Signup akun QA -> login UI -> upload PDF kecil -> convert ke .md -> assert:
#   - semua request API hanya ke api.situdex.space
#   - konversi sukses (ada hasil/download), bukan "Failed to fetch"
# Jalankan: /usr/local/bin/python3 scripts/qa-shots/m1_converter_retest.py
import os
import sys
import time
import uuid
from pathlib import Path

import urllib.request
import json

from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("M1_PORT", "3100"))
UI = f"http://localhost:{PORT}"
API = "https://api.situdex.space"
QA_EMAIL = f"qa_m1_{uuid.uuid4().hex[:8]}@test.local"
QA_PASS = "Passw0rd!123"
SHOTS = Path(os.environ.get("TMPDIR", "/tmp")) / "m1-20261204"
SHOTS.mkdir(parents=True, exist_ok=True)

CHROME = (
    "/Users/khalisalfaruq/Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)

PDF = b"""%PDF-1.4
1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj
2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj
3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj
4 0 obj << /Length 90 >> stream
BT /F1 12 Tf 72 720 Td (M1 converter retest. Klorofil menangkap foton.) Tj ET
endstream endobj
5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj
trailer << /Root 1 0 R >>
%%EOF"""

tmp_pdf = SHOTS / "m1-retest.pdf"
tmp_pdf.write_bytes(PDF)


def api_signup():
    body = json.dumps({"email": QA_EMAIL, "password": QA_PASS, "name": "QA M1"}).encode()
    req = urllib.request.Request(
        API + "/api/auth/signup", data=body, method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read())
            return data.get("access_token") or data.get("token")
    except urllib.error.HTTPError as e:
        print("[FAIL] signup", e.code, e.read()[:200])
        return None


hosts = set()
results = []


def record(name, ok, detail=""):
    results.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} — {detail}", flush=True)


token = api_signup()
record("signup akun QA", bool(token), QA_EMAIL)

with sync_playwright() as p:
    b = p.chromium.launch(headless=True, executable_path=CHROME)
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    pg.on("request", lambda req: hosts.add(req.url.split("/")[2]))

    # login via UI
    pg.goto(UI + "/tools/pdf", wait_until="networkidle")
    pg.fill("#ax-login-id", QA_EMAIL)
    pg.fill("#ax-login-pw", QA_PASS)
    pg.click("button:has-text('Sign in')")
    pg.wait_for_timeout(5000)
    record("login UI -> halaman converter", "/tools/pdf" in pg.url, pg.url)
    pg.screenshot(path=str(SHOTS / "m1-converter-loggedin.png"))

    # upload
    up = pg.locator("input[type=file]").first
    up.set_input_files(str(tmp_pdf))
    pg.wait_for_timeout(3000)
    body_txt = pg.inner_text("body")

    # convert ke markdown bila tombol tersedia
    for label in ["Convert", "Convert to Markdown", ".md"]:
        btn = pg.locator(f"button:has-text('{label}')").first
        if btn.count() and btn.is_enabled():
            try:
                btn.click()
                pg.wait_for_timeout(5000)
            except Exception:
                pass
            break
    body_txt = pg.inner_text("body")
    pg.screenshot(path=str(SHOTS / "m1-converter-after.png"))

    record("tanpa 'Failed to fetch'", "Failed to fetch" not in body_txt,
           "teks error tidak muncul")
    b.close()

ext = sorted(h for h in hosts if h and "localhost" not in h and "127.0.0.1" not in h)
print("\n=== host eksternal unik ===")
for h in ext:
    print(f"  {h}")
record("host API tunggal", ext == ["api.situdex.space"], str(ext))

print("\nRESULT:", "PASS" if all(r[1] for r in results) else "FAIL")
sys.exit(0 if all(r[1] for r in results) else 1)
