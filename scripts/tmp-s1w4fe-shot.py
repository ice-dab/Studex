# RUN_ID=s1-20261206-owl W4 FE screenshot script
# Chat status buzzer (route-intercept /ask lambat) + detail breakdown
import json, time
from playwright.sync_api import sync_playwright

EV = "/Users/khalisalfaruq/qa-workspace/situdex/evidence/s1-20261206"
BASE = "http://localhost:3101"
API = "http://localhost:8022"
EMAIL = "qa-s1w4fe@example.test"
PW = "QaS1w4fe-Pass-2026!"

out = {"steps": []}
def log(s):
    out["steps"].append(s); print(s, flush=True)

with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()

    # --- akun QA baru via API BE (scratch DB) ---
    r = pg.request.post(f"{API}/api/auth/signup", data={"email": EMAIL, "password": PW, "name": "QA S1W4FE"})
    log(f"signup:{r.status}")
    if r.status not in (200, 201, 400):
        r = pg.request.post(f"{API}/api/auth/login", data={"email": EMAIL, "password": PW})
        log(f"login-fallback:{r.status}")
    tok = (r.json() or {}).get("token") if r.status in (200, 201) else None
    if not tok:
        r = pg.request.post(f"{API}/api/auth/login", data={"email": EMAIL, "password": PW})
        tok = (r.json() or {}).get("token")
        log(f"login:{r.status} token={'ya' if tok else 'tidak'}")
    out["token"] = bool(tok)

    H = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}
    ws = pg.request.post(f"{API}/api/workspaces", headers=H, data={"name": "QA S1W4FE Workspace"})
    wid = (ws.json() or {}).get("id"); log(f"workspace:{ws.status} {wid}")
    pr = pg.request.post(f"{API}/api/workspaces/{wid}/projects", headers=H, data={"name": "QA S1W4FE Project"})
    pid = (pr.json() or {}).get("id"); log(f"project:{pr.status} {pid}")

    # --- seed paper ke localStorage (detail breakdown tanpa BE search) ---
    PAPER = {
        "id": "s1w4fe-paper-1", "title": "Social media use and academic performance in university students",
        "authors": ["A. Rahman", "S. Dewi"], "year": 2024, "citation_count": 128,
        "is_retracted": False, "doi": "10.1234/s1w4fe.2024", "source_url": "https://doi.org/10.1234/s1w4fe.2024",
        "credibility": {"score": 85, "citation_band": "high", "retracted": False, "predatory_flags": [],
                        "metadata_complete": True, "reasons": [], "narrative": "seed", "tier": "High"},
    }

    # intercept credibility -> score_v2 persis kontrak BE (main.py:459)
    V2 = {"score": 85, "tier": "High", "badges": [], "hidden": False,
          "breakdown": [
              {"name": "citation_impact", "weight": 25, "points": 88, "reasons": ["128 citations"]},
              {"name": "venue", "weight": 25, "points": 80, "reasons": ["indexed"]},
              {"name": "doc_type", "weight": 15, "points": 90, "reasons": ["journal article"]},
              {"name": "author", "weight": 10, "points": 70, "reasons": ["affiliation present"]},
              {"name": "recency", "weight": 10, "points": 82, "reasons": ["2024"]},
              {"name": "integrity", "weight": 15, "points": 100, "reasons": ["no flags"]},
          ], "weights": {"citation_impact": 25, "venue": 25, "doc_type": 15, "author": 10, "recency": 10, "integrity": 15}}
    CRED = {"score": 85, "citation_band": "high", "retracted": False, "predatory_flags": [],
            "metadata_complete": True, "reasons": [], "narrative": "Likely credible. Rubric score 85/100 from BE score_paper.", "tier": "High", "score_v2": V2}

    def route_cred(route):
        route.fulfill(status=200, content_type="application/json", body=json.dumps(CRED))
    ctx.route("**/api/credibility", route_cred)

    captured = {}
    def route_export(route):
        u = route.request.url
        captured["url"] = u
        if "format=pdf" in u:
            route.fulfill(status=501, content_type="application/json", body=json.dumps({"detail": "PDF export not implemented yet"}))
        else:
            route.fulfill(status=200, content_type="application/json",
                          body=json.dumps({"filename": "paper.md", "content": "# paper\n"}))
    ctx.route("**/api/export**", route_export)

    # --- login UI (token + lang en agar label ms terlihat? lang situs ms via localStorage) ---
    pg.goto(f"{BASE}/login", wait_until="networkidle")
    pg.fill("input[type='email']", EMAIL)
    pg.fill("input[type='password']", PW)
    pg.click("button[type='submit']")
    pg.wait_for_timeout(2500)
    log(f"after-login url={pg.url}")
    pg.evaluate("(t) => { localStorage.setItem('studex-token', t); localStorage.setItem('studex-paper-s1w4fe-paper-1', %s); }" % json.dumps(json.dumps(PAPER)), tok)

    # --- CHAT: intercept /ask lambat 6s agar buzzer tertangkap saat busy ---
    # onboarding quiz BE (done=false akun baru) menutupi layar -> skip via API
    if tok:
        pg.request.post(f"{API}/api/me/onboarding", headers=H, data={"skipped": True, "answers": {}})
    def route_ask(route):
        time.sleep(6)
        route.fulfill(status=200, content_type="application/json", body=json.dumps({
            "answer": "fallback chat", "citations": [], "intent": "chat",
            "session_id": "s1w4fe-sess", "sources_link": None}))
    ctx.route("**/ask**", route_ask)

    pg.goto(f"{BASE}/workspace/{wid}/project/{pid}", wait_until="networkidle")
    pg.wait_for_timeout(1500)
    ta = pg.locator("textarea").first
    ta.fill("pengaruh media sosial terhadap prestasi belajar mahasiswa")
    ta.press("Enter")
    pg.wait_for_timeout(1200)
    ind = pg.locator("[data-testid='thinking-indicator']")
    txt = ind.inner_text() if ind.count() else "(tidak ditemukan)"
    log(f"CHAT-INDICATOR: {txt!r}")
    out["chat_indicator"] = txt
    pg.screenshot(path=f"{EV}/s1w4fe-chat-1280-translating.png")
    pg.wait_for_timeout(6000)
    log(f"chat-after url={pg.url}")

    # --- DETAIL breakdown ---
    ctx.unroute("**/ask**")
    pg.goto(f"{BASE}/search/s1w4fe-paper-1", wait_until="networkidle")
    pg.wait_for_timeout(2000)
    bd = pg.locator("[data-testid='cred-breakdown']")
    out["breakdown_count"] = bd.count()
    if bd.count():
        log("BREAKDOWN: " + bd.first.inner_text().replace("\n", " | ")[:400])
    else:
        log("BREAKDOWN: TIDAK TAMPIL")
    pg.screenshot(path=f"{EV}/s1w4fe-detail-1280-breakdown.png")

    # --- EXPORT md (params paper) + pdf 501 jujur ---
    pg.get_by_text("Export Markdown").first.click()
    pg.wait_for_timeout(1500)
    log(f"EXPORT-MD-URL: {captured.get('url')}")
    out["export_md_url"] = captured.get("url")
    pg.get_by_text("Export PDF").first.click()
    pg.wait_for_timeout(1500)
    en = pg.locator("[data-testid='export-notice']")
    notice = en.first.inner_text() if en.count() else "(tidak ada)"
    log(f"EXPORT-PDF-NOTICE: {notice!r}")
    out["export_pdf_notice"] = notice
    pg.screenshot(path=f"{EV}/s1w4fe-detail-1280-exportpdf.png")
    b.close()

print(json.dumps(out, indent=1, ensure_ascii=False))
