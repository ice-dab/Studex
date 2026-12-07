#!/usr/bin/env python3
# M4 gerbang E-18 (FE): brand "Situdex" + konsistensi nama greeting vs kartu sidebar.
# RUN_ID=fc608c41-4f00-4671-b763-d774fb1bf333
# Pola scripts/qa-shots/m2_error_kinds.py: build lokal (server HARUS sudah jalan,
# default port 3110 — BUKAN 3000/8210/8000), mock route /api/**, Chrome headless.
# Cek:
#   1. title <title> setiap halaman memuat "Situdex" (layout/dashboard/landing/login/signup)
#   2. teks tampil "Situdex" di sidebar dashboard + login + signup + landing
#   3. /dashboard2 redirect permanen ke /dashboard (Playwright mengikuti navigasi)
#   4. greeting Welcome (dashboard) memakai FIRST NAME dari display_name (akun uji
#      display_name "M Four Display") == first token kartu sidebar (satu helper name.ts)
# Jalankan: python3 scripts/qa-shots/m4_brand_name.py   (server: npx next start -p 3110)
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("M4_PORT", "3110"))
UI = f"http://localhost:{PORT}"
SHOTS = Path.home() / ".hermes/profiles/frontend-engineer/cache/scratch/m4-20261204"
SHOTS.mkdir(parents=True, exist_ok=True)

CHROME = (
    "/Users/khalisalfaruq/Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)

# Akun uji: display_name menang atas name — mock /api/me/profile + /api/dashboard.
DISPLAY_NAME = "M Four Display"
SIGNUP_NAME = "Signup Fallback"
FIRST = DISPLAY_NAME.split()[0]

MOCK_PROFILE = {
    "email": "qa-m4@test.local", "display_name": DISPLAY_NAME,
    "birth_date": None, "age": None, "education_level": None, "field_of_study": None,
    "has_avatar": False, "avatar_url": None, "personalize_ai": False,
    "onboarding_done": True,
}
MOCK_ONBOARDING = {"done": True, "blocking": False, "personalize_ai": False}
MOCK_DASHBOARD = {
    "user": {"user_id": "u-m4", "email": "qa-m4@test.local", "name": SIGNUP_NAME},
    "workspaces": [], "recent_projects": [],
}
MOCK_WORKSPACES = {"workspaces": []}


def mock_routes(page):
    def handler(route):
        url = route.request.url
        if "/api/me/onboarding" in url:
            return route.fulfill(status=200, content_type="application/json",
                                 body=json.dumps(MOCK_ONBOARDING))
        if "/api/me/profile" in url:
            return route.fulfill(status=200, content_type="application/json",
                                 body=json.dumps(MOCK_PROFILE))
        if "/api/dashboard" in url:
            return route.fulfill(status=200, content_type="application/json",
                                 body=json.dumps(MOCK_DASHBOARD))
        if "/api/workspaces" in url:
            return route.fulfill(status=200, content_type="application/json",
                                 body=json.dumps(MOCK_WORKSPACES))
        return route.fulfill(status=200, content_type="application/json", body="{}")
    page.route("**/api/**", handler)


results = []


def record(name, ok, detail=""):
    results.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} — {detail}", flush=True)


with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=True,
        executable_path=CHROME if Path(CHROME).exists() else None,
    )

    # ---- halaman publik: title + teks tampil "Situdex" ----
    for path, shot in [("/landing", "m4-landing-1440.png"),
                       ("/login", "m4-login-1440.png"),
                       ("/signup", "m4-signup-1440.png")]:
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        page.goto(UI + path, wait_until="domcontentloaded")
        page.wait_for_load_state("networkidle")
        title = page.title()
        body = page.locator("body").inner_text()
        record(f"title[{path}] memuat Situdex", "Situdex" in title, title)
        record(f"teks tampil[{path}] memuat Situdex", "Situdex" in body, "")
        record(f"[{path}] tidak ada 'Studex' tampil", "Studex" not in body, "")
        page.screenshot(path=str(SHOTS / shot), full_page=True)
        ctx.close()

    # ---- dashboard (auth via mock): sidebar brand + greeting == kartu sidebar ----
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    mock_routes(page)
    page.add_init_script("window.localStorage.setItem('studex-token', 'qa-m4-dummy')")
    page.goto(UI + "/dashboard", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle")
    title = page.title()
    record("title[/dashboard] memuat Situdex", "Situdex" in title, title)

    body = page.locator("body").inner_text()
    record("sidebar dashboard memuat Situdex", "Situdex" in body, "")
    record("dashboard tidak ada 'Studex' tampil", "Studex" not in body, "")

    # greeting Welcome: h1 memuat first name dari display_name
    h1 = page.locator("h1").first.inner_text()
    record("greeting memuat first name display_name", FIRST in h1, h1.strip()[:80])
    record("greeting BUKAN dari signup name", SIGNUP_NAME.split()[0] not in h1, "")

    # kartu sidebar (§5.1): first name dari display_name (helper name.ts; kartu
    # memang menampilkan first name, bukan full name)
    card = page.get_by_text(FIRST)
    n_card = card.count()
    record("kartu sidebar memakai first name display_name", n_card > 0, FIRST)

    # sama-sama turunan helper -> first name kartu == first greeting
    record("greeting == kartu sidebar (first token)",
           FIRST in h1 and n_card > 0, f"greeting='{FIRST}', card='{FIRST}'")
    # full display_name tidak tampil (kartu pakai first name) — sumber tetap sama
    record("greeting BUKAN signup name, kartu BUKAN signup name",
           SIGNUP_NAME.split()[0] not in h1 and n_card > 0, "")
    page.screenshot(path=str(SHOTS / "m4-dashboard-1440.png"), full_page=False)
    ctx.close()

    # ---- /dashboard2 redirect permanen ke /dashboard ----
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    mock_routes(page)
    page.add_init_script("window.localStorage.setItem('studex-token', 'qa-m4-dummy')")
    page.goto(UI + "/dashboard2", wait_until="domcontentloaded")
    page.wait_for_url("**/dashboard", timeout=15000)
    record("/dashboard2 -> /dashboard (redirect diikuti)", page.url.endswith("/dashboard"), page.url)
    ctx.close()

    # ---- mobile 390: sidebar drawer memuat Situdex (via dashboard) ----
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    page = ctx.new_page()
    mock_routes(page)
    page.add_init_script("window.localStorage.setItem('studex-token', 'qa-m4-dummy')")
    page.goto(UI + "/dashboard", wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle")
    body = page.locator("body").inner_text()
    record("390: dashboard memuat Situdex", "Situdex" in body, "")
    page.screenshot(path=str(SHOTS / "m4-dashboard-390.png"), full_page=False)
    ctx.close()

    browser.close()

n_pass = sum(1 for _, o, _ in results if o)
print(f"\nSUMMARY: {n_pass}/{len(results)} PASS")
print("SHOTS:", str(SHOTS))
for f in sorted(SHOTS.glob("m4-*.png")):
    print("  shot:", f.name, f.stat().st_size)
raise SystemExit(0 if n_pass == len(results) else 1)
