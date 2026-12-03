# W20 debug 2: alur onboarding → dashboard; log error + URL tiap langkah
import uuid
from playwright.sync_api import sync_playwright

FE = "http://127.0.0.1:3119"
EMAIL = f"w20dbg-{uuid.uuid4().hex[:6]}@example.com"
PW = "password1234"

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    page = ctx.new_page()
    page.on("console", lambda m: print("CONSOLE-ERR:", m.text[:200]) if m.type == "error" else None)
    page.on("response", lambda r: print("HTTP>=400:", r.status, r.url[:120]) if r.status >= 400 else None)
    page.goto(f"{FE}/signup")
    page.wait_for_selector("#ax-signup-email", timeout=15000)
    page.fill("#ax-signup-name", "Dbg Tester")
    page.fill("#ax-signup-email", EMAIL)
    page.fill("#ax-signup-pw", PW)
    page.fill("#ax-signup-confirm", PW)
    page.check("input[type=checkbox]")
    page.click("button[type=submit]")
    page.wait_for_url("**/onboarding", timeout=25000)
    page.fill(".v2-input", "Economics")
    page.click("button.v2-btn:has-text('Next')")
    page.wait_for_timeout(500)
    print("after next1:", page.url, "|", page.locator("button.v2-btn:has-text('Next')").count())
    page.click("button.v2-btn:has-text('Next')")
    page.wait_for_timeout(500)
    print("after next2:", page.url)
    page.click("button.v2-btn:has-text('Finish')")
    page.wait_for_timeout(5000)
    print("after finish:", page.url)
    print("BODY:", page.inner_text("body")[:500].replace("\n", " | "))
    page.screenshot(path="/tmp/w20dbg-2.png")
    b.close()
