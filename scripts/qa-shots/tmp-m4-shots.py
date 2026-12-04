#!/usr/bin/env python3
# M4: screenshot tools/pdf 390/768/1440 (shell lama vs shell baru).
# RUN_ID=fc608c41-4f00-4671-b763-d774fb1bf333
# Server HARUS jalan di PORT (default 3110). Mock /api/** + token dummy.
# Output: ~/.hermes/profiles/frontend-engineer/cache/scratch/m4-shell-{before,after}-{w}.png
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("M4_PORT", "3110"))
UI = f"http://localhost:{PORT}"
OUT = Path.home() / ".hermes/profiles/frontend-engineer/cache/scratch"
PREFIX = os.environ.get("M4_PREFIX", "after")

CHROME = (
    "/Users/khalisalfaruq/Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)

MOCK_PROFILE = {
    "email": "qa-m4@test.local", "display_name": "M Four Display",
    "birth_date": None, "age": None, "education_level": None, "field_of_study": None,
    "has_avatar": False, "avatar_url": None, "personalize_ai": False,
    "onboarding_done": True,
}
MOCK_DASHBOARD = {
    "user": {"user_id": "u-m4", "email": "qa-m4@test.local", "name": "Signup Fallback"},
    "workspaces": [], "recent_projects": [],
}


def mock_routes(page):
    def handler(route):
        url = route.request.url
        if "/api/me/profile" in url or "/api/me/onboarding" in url:
            body = MOCK_PROFILE if "/profile" in url else {"done": True, "blocking": False, "personalize_ai": False}
            return route.fulfill(status=200, content_type="application/json", body=json.dumps(body))
        if "/api/dashboard" in url:
            return route.fulfill(status=200, content_type="application/json", body=json.dumps(MOCK_DASHBOARD))
        if "/api/filetypes" in url:
            return route.fulfill(status=200, content_type="application/json",
                                 body=json.dumps({"converter": [".pdf", ".docx"], "research_ask": [".pdf"]}))
        return route.fulfill(status=200, content_type="application/json", body="{}")
    page.route("**/api/**", handler)


with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=True, executable_path=CHROME if Path(CHROME).exists() else None)
    for w, h in [(390, 844), (768, 900), (1440, 900)]:
        ctx = browser.new_context(viewport={"width": w, "height": h})
        page = ctx.new_page()
        mock_routes(page)
        page.add_init_script("window.localStorage.setItem('studex-token', 'qa-m4-dummy')")
        page.goto(UI + "/tools/pdf", wait_until="domcontentloaded")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(800)
        page.screenshot(path=str(OUT / f"m4-shell-{PREFIX}-{w}.png"), full_page=True)
        print(f"shot {PREFIX} {w}: ok")
        ctx.close()
    browser.close()
print("OUT:", str(OUT))
