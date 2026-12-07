# RUN_ID=s1-20261206-owl W4 FE: buzzer chat saja — poll indicator tiap 200ms
import json, time
from playwright.sync_api import sync_playwright

EV = "/Users/khalisalfaruq/qa-workspace/situdex/evidence/s1-20261206"
BASE = "http://localhost:3101"; API = "http://localhost:8022"
EMAIL = "qa-s1w4fe@example.test"; PW = "QaS1w4fe-Pass-2026!"

with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    r = pg.request.post(f"{API}/api/auth/login", data={"email": EMAIL, "password": PW})
    tok = (r.json() or {}).get("token")
    H = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}

    def route_ask(route):
        print("ASK-INTERCEPT:", route.request.url[:110], flush=True)
        time.sleep(8)
        route.fulfill(status=200, content_type="application/json", body=json.dumps({
            "answer": "fallback chat", "citations": [], "intent": "chat",
            "session_id": "s1w4fe-sess", "sources_link": None}))
    ctx.route("**/ask**", route_ask)

    pg.goto(f"{BASE}/login", wait_until="networkidle")
    pg.fill("input[type='email']", EMAIL); pg.fill("input[type='password']", PW)
    pg.click("button[type='submit']"); pg.wait_for_timeout(2500)
    pg.evaluate("() => localStorage.setItem('studex-token', %s)" % json.dumps(tok))
    ws = pg.request.get(f"{API}/api/workspaces", headers=H).json()
    wid = ws["workspaces"][0]["id"]
    pr = pg.request.get(f"{API}/api/workspaces/{wid}/projects", headers=H).json()
    pid = [p for p in pr["projects"] if "QA S1W4FE" in p["name"]][0]["id"]

    pg.goto(f"{BASE}/workspace/{wid}/project/{pid}", wait_until="networkidle")
    pg.wait_for_timeout(2500)
    ta = pg.locator("textarea").first
    ta.fill("pengaruh media sosial terhadap prestasi belajar mahasiswa")
    print("TA-VALUE:", repr(ta.input_value()))
    ta.press("Enter")
    # stage="stTranslatingSearch" -> label T[stage]; stage ada => ladder OFF.
    # Poll TIDAK bergantung data-testid: cari teks label di body tiap 200ms.
    seen = ""
    reqs = []
    pg.on("request", lambda r: reqs.append(r.url[:120]))
    for i in range(40):
        pg.wait_for_timeout(200)
        body = pg.locator("body").inner_text()
        if "Translating & searching" in body or "Menerjemahkan & mencari" in body:
            seen = "Translating & searching"
            print(f"t+{(i+1)*200}ms TRANSLATING-FOUND", flush=True)
            pg.screenshot(path=f"{EV}/s1w4fe-chat-1280-translating.png")
            print("SCREENSHOT-OK", flush=True)
            break
        if "Composing the answer" in body:
            print(f"t+{(i+1)*200}ms COMPOSING (stage salah)", flush=True)
    print("SEEN:", repr(seen))
    print("REQS:", reqs[:6])
    pg.screenshot(path=f"{EV}/s1w4fe-chat-1280-debug.png")
    print("BODY:", pg.locator("body").inner_text()[:600].replace("\n", " | "))
    b.close()
