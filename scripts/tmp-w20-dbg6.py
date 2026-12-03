# W20 debug 6: FE LoginRequest password 401 — cek payload login dari browser.
# Hipotesis: AuthPanel memanggil postLogin dengan email benar; 401 = password salah.
# Mungkin: signup password == confirm OK, tapi login form mengirim email+password berbeda?
# Dump request body.
import uuid
from playwright.sync_api import sync_playwright

FE = "http://127.0.0.1:3119"
EMAIL = f"w20dbg-{uuid.uuid4().hex[:6]}@example.com"
PW = "password1234"

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    page = ctx.new_page()

    def log_req(req):
        if "api/auth" in req.url and req.method == "POST":
            print("REQ", req.method, req.url, "| body:", req.post_data)

    page.on("request", log_req)
    page.on("response", lambda r: print("RESP", r.status, r.url[:120]) if "api/" in r.url else None)

    page.goto(f"{FE}/signup")
    page.wait_for_selector("#ax-signup-email", timeout=15000)
    page.fill("#ax-signup-name", "Dbg Six")
    page.fill("#ax-signup-email", EMAIL)
    page.fill("#ax-signup-pw", PW)
    page.fill("#ax-signup-confirm", PW)
    page.check("input[type=checkbox]")
    page.click("button[type=submit]")
    page.wait_for_timeout(4000)
    print("URL:", page.url)
    b.close()
