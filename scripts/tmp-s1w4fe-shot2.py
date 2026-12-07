# RUN_ID=s1-20261206-owl W4 FE: bukti chat/export saja (akun sudah ada)
import json, time
from playwright.sync_api import sync_playwright

EV = "/Users/khalisalfaruq/qa-workspace/situdex/evidence/s1-20261206"
BASE = "http://localhost:3101"; API = "http://localhost:8022"
EMAIL = "qa-s1w4fe@example.test"; PW = "QaS1w4fe-Pass-2026!"
out = {}

with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    r = pg.request.post(f"{API}/api/auth/login", data={"email": EMAIL, "password": PW})
    tok = (r.json() or {}).get("token"); print("login:", r.status, "token:", bool(tok))
    H = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}
    ro = pg.request.post(f"{API}/api/me/onboarding", headers=H, data={"skipped": [], "answers": {}})
    print("onboarding-skip:", ro.status)

    captured = {}
    def route_export(route):
        u = route.request.url; captured["url"] = u
        if "format=pdf" in u:
            route.fulfill(status=501, content_type="application/json",
                          body=json.dumps({"detail": "PDF export not implemented yet"}))
        else:
            route.fulfill(status=200, content_type="application/json",
                          body=json.dumps({"filename": "paper.md", "content": "# x\n"}))
    ctx.route("**/api/export**", route_export)

    def route_ask(route):
        time.sleep(6)
        route.fulfill(status=200, content_type="application/json", body=json.dumps({
            "answer": "fallback chat", "citations": [], "intent": "chat",
            "session_id": "s1w4fe-sess", "sources_link": None}))
    ctx.route("**/ask**", route_ask)

    pg.goto(f"{BASE}/login", wait_until="networkidle")
    pg.fill("input[type='email']", EMAIL)
    pg.fill("input[type='password']", PW)
    pg.click("button[type='submit']")
    pg.wait_for_timeout(2500)
    pg.evaluate("() => localStorage.setItem('studex-token', %s)" % json.dumps(tok))
    ws = pg.request.get(f"{API}/api/workspaces", headers=H).json()
    wid = ws["workspaces"][0]["id"]
    pr = pg.request.get(f"{API}/api/workspaces/{wid}/projects", headers=H).json()
    pid = [p for p in pr["projects"] if "QA S1W4FE" in p["name"]][0]["id"]
    print("ids:", wid[:8], pid[:8])

    pg.goto(f"{BASE}/workspace/{wid}/project/{pid}", wait_until="networkidle")
    pg.wait_for_timeout(2500)
    quiz = pg.locator("[data-testid='quiz']")
    print("quiz-visible:", quiz.count() and quiz.first.is_visible())
    pg.screenshot(path=f"{EV}/s1w4fe-chat-1280-pre.png")
    ta = pg.locator("textarea").first
    ta.fill("pengaruh media sosial terhadap prestasi belajar mahasiswa")
    ta.press("Enter")
    pg.wait_for_timeout(1200)
    ind = pg.locator("[data-testid='thinking-indicator']")
    out["chat_indicator"] = ind.first.inner_text() if ind.count() else "(tidak ditemukan)"
    print("CHAT-INDICATOR:", repr(out["chat_indicator"]))
    pg.screenshot(path=f"{EV}/s1w4fe-chat-1280-translating.png")
    pg.wait_for_timeout(6000)
    ctx.unroute("**/ask**")

    # detail: export md params + pdf 501 (credibility intercept seperti run-1)
    PAPER = {"id": "s1w4fe-paper-1", "title": "Social media use and academic performance",
             "authors": ["A. Rahman", "S. Dewi"], "year": 2024, "citation_count": 128,
             "is_retracted": False, "doi": "10.1234/s1w4fe.2024",
             "source_url": "https://doi.org/10.1234/s1w4fe.2024",
             "credibility": {"score": 85, "citation_band": "high", "retracted": False, "predatory_flags": [],
                             "metadata_complete": True, "reasons": [], "narrative": "seed", "tier": "High"}}
    pg.evaluate("() => localStorage.setItem('studex-paper-s1w4fe-paper-1', %s)" % json.dumps(json.dumps(PAPER)))
    V2 = {"score": 85, "tier": "High", "badges": [], "hidden": False,
          "breakdown": [{"name": "citation_impact", "weight": 25, "points": 88, "reasons": []},
                        {"name": "venue", "weight": 25, "points": 80, "reasons": []},
                        {"name": "integrity", "weight": 15, "points": 100, "reasons": []}],
          "weights": {}}
    CRED = {"score": 85, "citation_band": "high", "retracted": False, "predatory_flags": [],
            "metadata_complete": True, "reasons": [], "narrative": "Likely credible.", "tier": "High", "score_v2": V2}
    ctx.route("**/api/credibility", lambda rt: rt.fulfill(status=200, content_type="application/json", body=json.dumps(CRED)))
    pg.goto(f"{BASE}/search/s1w4fe-paper-1", wait_until="networkidle")
    pg.wait_for_timeout(2000)
    pg.get_by_text("Export Markdown").first.click()
    pg.wait_for_timeout(1500)
    out["export_md_url"] = captured.get("url"); print("EXPORT-MD-URL:", captured.get("url"))
    pg.get_by_text("Export PDF").first.click()
    pg.wait_for_timeout(1500)
    en = pg.locator("[data-testid='export-notice']")
    out["export_pdf_notice"] = en.first.inner_text() if en.count() else "(tidak ada)"
    print("EXPORT-PDF-NOTICE:", repr(out["export_pdf_notice"]))
    pg.screenshot(path=f"{EV}/s1w4fe-detail-1280-exportpdf.png")
    b.close()
print(json.dumps(out, ensure_ascii=False))
