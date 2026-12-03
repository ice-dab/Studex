# W20 debug 3: cek HTTP saat login manual (token valid) → dashboard
import uuid, json, urllib.request
from playwright.sync_api import sync_playwright

FE = "http://127.0.0.1:3119"
BE = "http://127.0.0.1:8299"
EMAIL = f"w20dbg-{uuid.uuid4().hex[:6]}@example.com"
PW = "password1234"

# signup via API supaya cepat
req = urllib.request.Request(f"{BE}/api/auth/signup", data=json.dumps({"email": EMAIL, "password": PW}).encode(), headers={"Content-Type": "application/json"})
tok = json.load(urllib.request.urlopen(req))["token"]

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    page = ctx.new_page()
    page.on("console", lambda m: print("CONSOLE-ERR:", m.text[:300]) if m.type == "error" else None)
    page.on("response", lambda r: print("HTTP>=400:", r.status, r.url[:140]) if r.status >= 400 else None)
    page.goto(f"{FE}/login")
    page.fill("#ax-login-id", EMAIL)
    page.fill("#ax-login-pw", PW)
    page.click("button[type=submit]")
    page.wait_for_url("**/dashboard**", timeout=25000)
    page.wait_for_timeout(6000)
    print("URL:", page.url)
    print("HAS WELCOME:", "Welcome back" in page.inner_text("body"))
    print("BODY:", page.inner_text("body")[:400].replace("\n", " | "))
    b.close()
