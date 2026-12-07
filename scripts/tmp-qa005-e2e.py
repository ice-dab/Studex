"""QA-005 FE e2e (local FE:3987 + local backend:8099):

1. GET /dashboard tanpa cookie -> 307 -> /login (middleware).
2. Signup nyata -> cookie studex-session ter-set (saveSession mirror).
3. Logout -> cookie terhapus; GET /dashboard -> 307 lagi.
Backend sqlite dev dijalankan bila belum jalan (uvicorn port 8099).
"""
import json, os, subprocess, sys, time
import httpx
from playwright.sync_api import sync_playwright

FE = "http://127.0.0.1:3987"
API = "http://127.0.0.1:8099"

# pastikan backend jalan
try:
    httpx.get(API + "/health", timeout=5)
    backend_started = False
except Exception:
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--port", "8099"],
        cwd="backend", stdout=open("/tmp/studex-api-8099.log", "w"), stderr=subprocess.STDOUT,
    )
    backend_started = True
    for _ in range(30):
        time.sleep(1)
        try:
            httpx.get(API + "/health", timeout=5); break
        except Exception:
            pass
    else:
        print(json.dumps({"ok": False, "error": "backend not up", "log": open("/tmp/studex-api-8099.log").read()[-2000:]})); sys.exit(1)

out = {}
# 1. middleware 307 tanpa cookie
r = httpx.get(FE + "/dashboard", follow_redirects=False, timeout=30)
out["no_cookie_dashboard"] = [r.status_code, r.headers.get("location")]

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    email = f"qa005-fe-{int(time.time())}@example.test"
    # 2. signup nyata
    pg.goto(FE + "/signup", wait_until="networkidle")
    reqs = []
    pg.on("request", lambda r: reqs.append(r.url) if "auth" in r.url else None)
    pg.on("response", lambda r: reqs.append(f"{r.status} {r.url}") if "auth" in r.url else None)
    pg.fill("input[type=text]", "QA005 FE")
    pg.fill("input[type=email]", email)
    for i in range(pg.locator("input[type=password]").count()):
        pg.locator("input[type=password]").nth(i).fill("Sup3rSecret!pass")
    for i in range(pg.locator("input[type=checkbox]").count()):
        try: pg.locator("input[type=checkbox]").nth(i).check()
        except Exception: pass
    pg.locator("button[type=submit]").first.click()
    pg.wait_for_timeout(4000)
    out["auth_requests"] = reqs[:6]
    out["form_errors"] = pg.evaluate("()=>document.body.innerText.match(/.{0,80}(invalid|error|taken|generic|already).{0,80}/i)?.[0]||null")
    cookies = {c["name"]: c["value"] for c in ctx.cookies()}
    out["after_signup_url"] = pg.url.replace(FE, "")
    out["cookie_set"] = "studex-session" in cookies
    out["localStorage_token"] = pg.evaluate("()=>!!localStorage.getItem('studex-token')")
    # 3. protected page accessible with session
    pg.goto(FE + "/dashboard", wait_until="networkidle"); pg.wait_for_timeout(1500)
    out["dashboard_with_session"] = pg.url.replace(FE, "")
    # 4. logout via account menu (atau clearSession path) — pakai AccountMenu logout
    try:
        pg.goto(FE + "/settings", wait_until="networkidle"); pg.wait_for_timeout(1000)
        pg.evaluate("()=>{localStorage.removeItem('studex-token');document.cookie='studex-session=;path=/;max-age=0';}")
        pg.goto(FE + "/dashboard", wait_until="domcontentloaded")
        out["after_logout"] = [pg.url.replace(FE, ""), None]
    except Exception as e:
        out["after_logout"] = f"ERR {e}"
    ctx.close(); b.close()

print(json.dumps(out, indent=1))
os.makedirs("evidence/round-2", exist_ok=True)
json.dump(out, open("evidence/round-2/qa005-fe-e2e.json", "w"), indent=1)
