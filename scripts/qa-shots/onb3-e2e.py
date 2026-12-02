import time, uuid
from playwright.sync_api import sync_playwright

CHROME = ("/Users/khalisalfaruq/Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/"
          "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")
UI = "http://localhost:3113"
EMAIL = f"qa_onb3_{uuid.uuid4().hex[:8]}@test.local"
PW = "Passw0rd!123"
BACKEND = "http://127.0.0.1:8210"
PASS = []

def ok(name, cond, detail=""):
    PASS.append(cond)
    print(f"[{'PASS' if cond else 'FAIL'}] {name} — {detail}", flush=True)

def attach_proxy(page):
    def handler(route):
        req = route.request
        if req.method == "OPTIONS":
            route.fulfill(status=204, headers={
                "access-control-allow-origin": UI,
                "access-control-allow-methods": "GET, POST, DELETE, OPTIONS",
                "access-control-allow-headers": "authorization, content-type",
            })
            return
        new = req.url
        for old in ("http://localhost:8000", "http://127.0.0.1:8000"):
            new = new.replace(old, BACKEND)
        if new == req.url:
            route.continue_()
            return
        resp = route.fetch(url=new)
        headers = {k: v for k, v in resp.headers.items()
                   if k.lower() not in ("content-encoding", "content-length", "transfer-encoding")}
        headers["access-control-allow-origin"] = UI
        route.fulfill(status=resp.status, headers=headers, body=resp.body())
    page.route("**/api/**", handler)

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME, headless=True)
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.set_default_timeout(20000)
    attach_proxy(page)

    # ===== 1. signup UI =====
    page.goto(f"{UI}/signup")
    page.wait_for_selector(".ax-form")
    page.fill("#ax-signup-name", "QA Onb3")
    page.fill("#ax-signup-email", EMAIL)
    page.wait_for_timeout(300)  # hindari race hydration dev-server: onChange harus terpicu
    page.type("#ax-signup-pw", PW, delay=20)
    page.wait_for_function("() => !document.getElementById('ax-signup-confirm').disabled")
    page.fill("#ax-signup-confirm", PW)
    page.check(".ax-terms input[type=checkbox]")
    page.click("button.ax-submit-green")
    page.wait_for_url("**/onboarding**", timeout=20000)
    tok = page.evaluate("localStorage.getItem('studex-token')")
    ok("signup UI -> /onboarding", bool(tok), f"url={page.url} token_len={len(tok or '')}")

    # ===== 2. step 0: field/department =====
    body = page.inner_text("body")
    ok("step 0: topic text absent", "Research topic" not in body, "topic step removed")
    next_btn = page.get_by_role("button", name="Next")
    ok("step 0: Next disabled saat field kosong", next_btn.is_disabled(), "canNext=false")
    page.get_by_placeholder("e.g. Computer Science").fill("Computer Science")
    page.get_by_placeholder("e.g. Faculty of Engineering").fill("Faculty of Science")
    page.screenshot(path=".lead/wave5/shots/onb3-step0.png")
    next_btn.click()

    # ===== 3. step 1: level =====
    body = page.inner_text("body")
    ok("step 1 = level step", "Undergraduate" in body and "Research topic" not in body, "level radio present")
    page.get_by_text("Undergraduate", exact=True).click()
    page.get_by_placeholder("e.g. Year 2").fill("Year 2")
    page.screenshot(path=".lead/wave5/shots/onb3-step1.png")
    page.get_by_role("button", name="Next").click()

    # ===== 4. step 2: language = final =====
    body = page.inner_text("body")
    segs = page.locator("section > div[aria-hidden] > div").count()
    ok("step 2 = lang step (final)", page.get_by_role("button", name="Finish").count() == 1, "finish button visible")
    ok("progress bar 3 segmen", segs == 3, f"segs={segs}")
    page.screenshot(path=".lead/wave5/shots/onb3-step2.png")
    page.get_by_text("English", exact=True).click()
    page.get_by_role("button", name="Finish").click()
    page.wait_for_url("**/dashboard**", timeout=20000)
    ok("onboarding 3 step -> /dashboard", page.url.endswith("/dashboard"), f"url={page.url}")
    page.screenshot(path=".lead/wave5/shots/onb3-dashboard.png")
    browser.close()

print(f"\n{sum(PASS)}/{len(PASS)} PASS" + ("" if all(PASS) else " — ADA FAIL"))
raise SystemExit(0 if all(PASS) else 1)
