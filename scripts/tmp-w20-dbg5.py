# W20 debug 5: login via UI, tunggu lebih lama, log respons /api/dashboard di browser
import uuid
from playwright.sync_api import sync_playwright

FE = "http://127.0.0.1:3119"
BE = "http://127.0.0.1:8299"
EMAIL = f"w20dbg-{uuid.uuid4().hex[:6]}@example.com"
PW = "password1234"

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    page = ctx.new_page()
    page.on("console", lambda m: print("CONSOLE-ERR:", m.text[:300]) if m.type == "error" else None)
    page.on("response", lambda r: print("RESP", r.status, r.url[:140]) if ("api/" in r.url) else None)
    page.goto(f"{FE}/login")
    page.fill("#ax-login-id", EMAIL)
    page.fill("#ax-login-pw", PW)
    page.click("button[type=submit]")
    page.wait_for_url("**/dashboard**", timeout=25000)
    for i in range(10):
        page.wait_for_timeout(1000)
        if "Welcome back" in page.inner_text("body"):
            print(f"WELCOME after {i+1}s")
            break
    else:
        print("NO WELCOME after 10s")
        page.screenshot(path="/tmp/w20dbg5.png")
    b.close()
