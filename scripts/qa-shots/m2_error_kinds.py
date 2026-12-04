# M2 — FE: mapping error kinds ask + badge "not document-grounded" (mock route Playwright).
# RUN_ID=2300eb8a-e4d4-4ce7-8df2-98a8c39b3c08
# Pola scripts/qa-shots/m1_network_hosts.py (Chrome headless chromium-1234, build lokal).
# Server diasumsikan sudah jalan di PORT (default 3100, `npm run build && npm start`).
# 4 kind diuji lewat mock page.route pada /api/workspaces/*/projects/*/ask:
#   1. validation   : 422 {"detail":"question too short"}
#   2. timeout      : 504 {"detail":"upstream timeout"}
#   3. llm_unavailable: 200 mode=general grounded=false degraded_reason=llm_unavailable
#   4. no_documents : 200 mode=general grounded=false degraded_reason=null + search_results
# Assert: 4 teks error unik muncul + badge "Not document-grounded" terlihat.
# Screenshot 390 + 1440 -> ~/.hermes/cache/scratch/m2-20261204/
# Jalankan: python3 scripts/qa-shots/m2_error_kinds.py
import json
import os
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("M2_PORT", "3100"))
UI = f"http://localhost:{PORT}"
SHOTS = Path.home() / ".hermes/cache/scratch/m2-20261204"
SHOTS.mkdir(parents=True, exist_ok=True)

CHROME = (
    "/Users/khalisalfaruq/Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)

WID = "ws-m2fe"
PID = "pr-m2fe"
ASK_URL_PAT = "**/api/workspaces/*/projects/*/ask"

# Teks unik per kind (harus identik dengan src/i18n/index.tsx EN).
UNIQUE = {
    "validation": "ERR-VAL",
    "timeout": "ERR-TMO",
    "llm_unavailable": "ERR-LLM",
    "no_documents": "ERR-NODOC",
}

# Halaman data pendukung: profile/onboarding/dashboard + project detail + sessions.
MOCK_PROFILE = {
    "email": "qa-m2fe@test.local", "display_name": "QA M2 FE", "birth_date": "1990-01-01",
    "age": 36, "education_level": "undergraduate", "field_of_study": "Biology",
    "has_avatar": False, "avatar_url": None, "personalize_ai": False, "onboarding_done": True,
}
MOCK_ONBOARDING = {"done": True, "blocking": False, "personalize_ai": False}
MOCK_DASHBOARD = {
    "user": {"user_id": "u-m2fe", "email": "qa-m2fe@test.local", "name": "QA M2 FE"},
    "workspaces": [], "recent_projects": [],
}
MOCK_PROJECT = {
    "project": {
        "id": PID, "name": "M2 FE QA Project", "created_at": "2026-12-04T00:00:00Z",
        "document_count": 0, "ask_session_count": 0,
    },
    "documents": [],
}

ANSWER_GENERAL = ("Photosynthesis converts light energy into chemical energy. "
                  "This answer is general knowledge, not from your documents.")

SEARCH_RESULTS = [
    {"title": "Light reactions in photosynthesis", "doi": "10.1000/m2fe-1",
     "url": "https://example.org/m2fe-1"},
    {"title": "Calvin cycle enzymes", "doi": "10.1000/m2fe-2",
     "url": "https://example.org/m2fe-2"},
]


def ok_body(kind):
    return {
        "session_id": "sess-m2fe-" + kind,
        "answer": ANSWER_GENERAL,
        "mode": "general",
        "citations": [],
        "grounded": False,
        "degraded_reason": None if kind == "no_documents" else "llm_unavailable",
        "search_results": SEARCH_RESULTS if kind == "no_documents" else [],
    }


results = []


def record(name, ok, detail=""):
    results.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} — {detail}", flush=True)


def run_kind(p, kind, status, body, viewport, shot_name):
    """Satu pass: mock route -> buka project page -> ask -> assert teks unik + badge."""
    browser = p.chromium.launch(
        headless=True,
        executable_path=CHROME if Path(CHROME).exists() else None,
    )
    ctx = browser.new_context(viewport=viewport)
    page = ctx.new_page()

    # Guard auth FE cek localStorage "studex-token" — set dummy sebelum load.
    page.add_init_script("window.localStorage.setItem('studex-token', 'qa-m2fe-dummy')")

    state = {"ask_done": False}

    def handler(route):
        url = route.request.url
        if "/api/me/onboarding" in url:
            route.fulfill(status=200, content_type="application/json",
                          body=json.dumps(MOCK_ONBOARDING))
            return
        if "/api/me/profile" in url:
            route.fulfill(status=200, content_type="application/json",
                          body=json.dumps(MOCK_PROFILE))
            return
        if "/api/dashboard" in url:
            route.fulfill(status=200, content_type="application/json",
                          body=json.dumps(MOCK_DASHBOARD))
            return
        if "/ask/sessions" in url:
            route.fulfill(status=200, content_type="application/json",
                          body=json.dumps({"sessions": []}))
            return
        if "/projects/" in url and url.rstrip("/").endswith(PID):
            route.fulfill(status=200, content_type="application/json",
                          body=json.dumps(MOCK_PROJECT))
            return
        if "/api/workspaces" in url and route.request.method == "POST":
            # POST ask
            route.fulfill(status=status, content_type="application/json",
                          body=json.dumps(body))
            state["ask_done"] = True
            return
        # workspaces list / lainnya
        route.fulfill(status=200, content_type="application/json",
                      body=json.dumps({"workspaces": []}))

    page.route("**/api/**", handler)

    page.goto(f"{UI}/workspace/{WID}/project/{PID}", wait_until="domcontentloaded")
    page.wait_for_selector("#ws-ask-question", timeout=30000)
    page.fill("#ws-ask-question", "What is photosynthesis?")
    page.get_by_role("button", name="Ask").click()

    expect_txt = UNIQUE[kind]
    page.wait_for_selector(f"text={expect_txt}", timeout=30000)
    body_txt = page.locator("main").inner_text()

    found = expect_txt in body_txt
    badge = page.locator("text=Not document-grounded")
    badge_visible = badge.count() > 0 and badge.first.is_visible()
    sources = "10.1000/m2fe-1" in body_txt

    page.screenshot(path=str(SHOTS / shot_name), full_page=True)
    browser.close()
    return found, badge_visible, sources


with sync_playwright() as p:
    # ---- 4 kind: error text unik + badge ----
    cases = [
        ("validation", 422, {"detail": "question too short"}),
        ("timeout", 504, {"detail": "upstream timeout"}),
        ("llm_unavailable", 200, ok_body("llm_unavailable")),
        ("no_documents", 200, ok_body("no_documents")),
    ]
    texts_seen = set()
    for kind, status, body in cases:
        found, badge, sources = run_kind(
            p, kind, status, body,
            viewport={"width": 1440, "height": 900},
            shot_name=f"m2-{kind}-1440.png",
        )
        texts_seen.add(UNIQUE[kind] if found else f"MISSING:{kind}")
        if kind in ("llm_unavailable", "no_documents"):
            record(f"{kind}: teks unik muncul", found, UNIQUE[kind])
            record(f"{kind}: badge 'Not document-grounded' terlihat", badge, "")
        else:
            record(f"{kind}: teks unik muncul", found, UNIQUE[kind])
        if kind == "no_documents":
            record("no_documents: daftar sumber (doi) tampil di bawah jawaban", sources, "10.1000/m2fe-1")

    # 4 teks BERBEDA (kode unik) muncul di 4 pass terpisah
    unique_codes = {UNIQUE[k] for k in UNIQUE}
    record("4 string error unik (kode berbeda)", texts_seen == unique_codes, str(sorted(texts_seen)))

    # ---- mobile 390: badge terlihat pada no_documents ----
    found, badge, sources = run_kind(
        p, "no_documents", 200, ok_body("no_documents"),
        viewport={"width": 390, "height": 844},
        shot_name="m2-no_documents-390.png",
    )
    record("390: no_documents + badge + label terlihat", found and badge, "")

n_pass = sum(1 for _, o, _ in results if o)
print(f"\nSUMMARY: {n_pass}/{len(results)} PASS")
print("SHOTS:", str(SHOTS))
for f in sorted(SHOTS.glob("m2-*.png")):
    print("  shot:", f.name, f.stat().st_size)
sys.exit(0 if n_pass == len(results) else 1)
