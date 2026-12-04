# M1 — E-22: verifikasi semua request API dari build produksi lokal hanya menuju api.situdex.space.
# RUN_ID=fd8a41a4-550d-4865-aa38-a2d85efdbf0a
# Build produksi lokal (npm run build && npm start, PORT=3100, NEXT_PUBLIC_API_BASE_URL TIDAK diset).
# Jalankan: /usr/local/bin/python3 scripts/qa-shots/m1_network_hosts.py
# Skrip TIDAK menjalankan build/server sendiri; asumsikan server sudah jalan di PORT (default 3100).
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("M1_PORT", "3100"))
UI = f"http://localhost:{PORT}"
EXPECTED_HOST = "api.situdex.space"
SHOTS = Path(os.environ.get("TMPDIR", "/tmp")) / "m1-20261204"
SHOTS.mkdir(parents=True, exist_ok=True)

CHROME = (
    "/Users/khalisalfaruq/Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)

# Halaman yang memicu request API (health, files, profile, dashboard, converter, research).
PAGES = [
    ("/", 0),
    ("/dashboard", 1200),
    ("/library", 1200),
    ("/tools/pdf", 1200),
    ("/tools/research", 1200),
]

hosts = set()
violations = []
api_requests = 0
console_errors = []

with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=True,
        executable_path=CHROME if Path(CHROME).exists() else None,
    )
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()

    page.on(
        "request",
        lambda req: (
            hosts.add(__import__("urllib.parse", fromlist=["urlparse"]).urlparse(req.url).hostname),
            globals().__setitem__("api_requests", globals()["api_requests"] + 1)
            if "api.situdex.space" in req.url
            else None,
        ),
    )
    page.on(
        "console",
        lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
    )

    for path, wait_ms in PAGES:
        page.goto(UI + path, wait_until="networkidle", timeout=30000)
        page.wait_for_timeout(wait_ms)
        shot = SHOTS / f"m1{path.replace('/', '-') or '-root'}.png"
        page.screenshot(path=str(shot))
        print(f"[PAGE] {path} -> {shot}")

    browser.close()

# Host yang dianggap "API host": bukan origin UI dan bukan aset statis Next.
ui_host = f"localhost"
asset_pattern = re.compile(r"^/_next/|^/favicon")
external_hosts = sorted(h for h in hosts if h and h not in (ui_host, "127.0.0.1"))

print("\n=== M1 network hosts (unik) ===")
print(f"UI origin host: {ui_host}:{PORT}")
for h in external_hosts:
    print(f"  {h}")
print(f"\nRequest ke {EXPECTED_HOST}: {api_requests}")

ok = external_hosts == [EXPECTED_HOST]
print(f"\nCSP violations di console: {len([e for e in console_errors if 'Content Security Policy' in e])}")
print("RESULT:", "PASS" if ok else "FAIL", f"(host API unik = {external_hosts})")
sys.exit(0 if ok else 1)
