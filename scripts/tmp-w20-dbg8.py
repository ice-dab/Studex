# W20 debug 8: login via UI /login dengan email dbg6 — dump body request login.
from playwright.sync_api import sync_playwright

FE = "http://127.0.0.1:3119"
EMAIL = "w20dbg-43637b@example.com"
PW = "password1234"

with sync_playwright() as pw:
    b = pw.chromium.launch()
    page = b.new_context(viewport={"width": 1280, "height": 900}).new_page()
    page.on("request", lambda req: print("REQ", req.method, req.url, "| body:", req.post_data) if "api/auth" in req.url and req.method == "POST" else None)
    page.on("response", lambda r: print("RESP", r.status, r.url[:110]) if "api/" in r.url else None)
    page.on("console", lambda m: print("CONSOLE-ERR:", m.text[:200]) if m.type == "error" else None)
    page.goto(f"{FE}/login")
    page.fill("#ax-login-id", EMAIL)
    page.fill("#ax-login-pw", PW)
    page.click("button[type=submit]")
    page.wait_for_timeout(5000)
    print("URL:", page.url)
    b.close()
