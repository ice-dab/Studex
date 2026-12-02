# RUN_ID=2241c320-c984-4a76-b131-1e50964fba31
"""W9F2 QA E2E: sliding dot indicator + checklist §12 + screenshots.

Menjalankan backend uvicorn di port 8231 (DB sqlite terpisah via DATABASE_URL),
seeding user+workspace+project lewat API, lalu frontend `next start` di port 3031
dengan NEXT_PUBLIC_API_BASE_URL=http://localhost:8231.
Playwright (sync, chromium):
  1. login -> /dashboard, tunggu data (H1 "Welcome back")
  2. sliding dot: rect dot aktif (Dashboard); klik "File converter" ->
     rect berpindah (delta y != 0); klik opsi dropdown Research ("History")
     -> rect berpindah ke baris dropdown. reduced-motion: transition none.
  3. checklist §12: urutan opsi dropdown, tanpa "PDF Studio", maks 3 ws, maks 5
     recent tanpa "View all" di recent, tanpa box-shadow, EN/BM toggle, dll.
  4. screenshots 1280 / 768 / 390 -> shots/w9f2-*.png
"""
import json
import os
import signal
import subprocess
import sys
import time
import urllib.request

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FRONT_PORT = 3031
BACK_PORT = 8231
OUT = {}

def wait_http(url: str, timeout: float = 60.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            urllib.request.urlopen(url, timeout=2).read(1)
            return True
        except Exception:
            time.sleep(0.5)
    return False

def api(path: str, method="GET", body=None, token=None):
    req = urllib.request.Request(
        f"http://localhost:{BACK_PORT}{path}",
        data=json.dumps(body).encode() if body is not None else None,
        method=method,
    )
    if body is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())

from playwright.sync_api import sync_playwright

def main():
    env = os.environ.copy()
    db = os.path.join(REPO, "scripts", "tmp-w9f2-qa.db")
    if os.path.exists(db):
        os.unlink(db)
    benv = env.copy()
    benv.update({
        "DATABASE_URL": f"sqlite:///{db}",
        "STUDX_WORKSPACE_DIR": os.path.join(REPO, "scripts", "tmp-w9f2-ws"),
        "STUDX_CLEANUP_DISABLED": "1",
    })
    backend = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(BACK_PORT)],
        cwd=os.path.join(REPO, "backend"), env=benv,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    try:
        assert wait_http(f"http://localhost:{BACK_PORT}/docs"), "backend tidak naik"
        # seed
        tok = api("/api/auth/signup", "POST", {
            "email": "w9f2@example.com", "password": "password123", "name": "Rani Kusuma",
        })["token"]
        ws = api("/api/workspaces", "POST", {"name": "Social Computing thesis"}, tok)["id"]
        w2 = api("/api/workspaces", "POST", {"name": "Chapter 2 review"}, tok)["id"]
        api(f"/api/workspaces/{ws}", "PATCH", {"type": "Thesis"}, tok)
        api(f"/api/workspaces/{w2}", "PATCH", {"type": "Coursework"}, tok)
        for i in range(6):
            api(f"/api/workspaces/{ws}/projects", "POST", {"name": f"Project {i}"}, tok)
        dash = api("/api/dashboard", token=tok)
        print("seed dash keys:", list(dash), "ws:", len(dash["workspaces"]), "recent:", len(dash["recent_projects"]))

        fenv = env.copy()
        fenv["NEXT_PUBLIC_API_BASE_URL"] = f"http://localhost:{BACK_PORT}"
        fenv["PORT"] = str(FRONT_PORT)
        # dist sudah dibangun dengan var default; JS klien baca var runtime? Tidak —
        # NEXT_PUBLIC di-inline saat build. Karena itu build ulang perlu... cek dulu:
        # (skrip ini dijalankan setelah build dengan var yg sama via next dev-free start)
        front = subprocess.Popen(
            ["npx", "next", "start", "-p", str(FRONT_PORT)],
            cwd=REPO, env=fenv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        try:
            assert wait_http(f"http://localhost:{FRONT_PORT}/dashboard"), "frontend tidak naik"
            run_playwright(tok)
        finally:
            front.send_signal(signal.SIGTERM); front.wait(timeout=15)
    finally:
        backend.send_signal(signal.SIGTERM); backend.wait(timeout=15)
    print("RESULT_JSON:", json.dumps(OUT, indent=1))

def rect(page, sel):
    return page.locator(sel).bounding_box()

def run_playwright(token: str):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        # ---- normal motion ----
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.goto(f"http://localhost:{FRONT_PORT}/login")
        page.evaluate("t => localStorage.setItem('studex-token', t)", token)
        page.goto(f"http://localhost:{FRONT_PORT}/dashboard")
        page.wait_for_selector("h1:has-text('Welcome back')", timeout=15000)
        time.sleep(0.6)  # fonts + reveal

        dot = page.locator("[data-testid='nav-dot']")
        assert dot.count() == 1, f"dot count {dot.count()}"
        r0 = rect(page, "[data-testid='nav-dot']")
        # dot harus sejajar item Dashboard aktif
        d_rect = page.locator("nav [data-nav-key='dashboard']").bounding_box()
        assert abs(d_rect["y"] + d_rect["height"]/2 - (r0["y"] + r0["height"]/2)) < 2, \
            f"dot tidak di Dashboard: {r0} vs {d_rect}"
        OUT["dot_on_dashboard"] = True
        OUT["dot_transition"] = page.evaluate(
            "getComputedStyle(document.querySelector(\"[data-testid='nav-dot']\")).transition")
        assert "250ms" in OUT["dot_transition"] or "transform" in OUT["dot_transition"], OUT["dot_transition"]

        # klik File converter -> dot berpindah
        page.click("nav [data-nav-key='converter']")
        page.wait_for_timeout(500)  # > durasi 250ms
        r1 = rect(page, "[data-testid='nav-dot']")
        OUT["dot_move_converter_dy"] = round(r1["y"] - r0["y"], 1)
        assert abs(OUT["dot_move_converter_dy"]) > 10, OUT
        conv = page.locator("nav [data-nav-key='converter']").bounding_box()
        assert abs(conv["y"] + conv["height"]/2 - (r1["y"] + r1["height"]/2)) < 2

        # kembali ke Dashboard via logo, lalu klik opsi dropdown History -> dot ke baris dropdown
        page.click("nav [data-nav-key='dashboard']")
        page.wait_for_timeout(400)
        page.click("text=History")
        page.wait_for_timeout(800)  # navigasi route + remount sidebar
        r2 = rect(page, "[data-testid='nav-dot']")
        hist = page.locator("[data-nav-key='history']").bounding_box()
        OUT["dot_on_dropdown_history"] = abs(hist["y"] + hist["height"]/2 - (r2["y"] + r2["height"]/2)) < 2
        assert OUT["dot_on_dropdown_history"], (r2, hist)

        # dropdown urutan persis
        opts = page.eval_on_selector_all("nav ul a, nav ul button span[data-nav-key]",
            "els => els.map(e => e.textContent.trim())")
        opts = [o for o in opts if o]
        OUT["dropdown_options"] = opts
        assert opts == ["New research", "Literature search", "My library", "Workspace",
                        "Research assistant", "History"], opts

        # tanpa PDF Studio
        OUT["no_pdf_studio"] = "PDF Studio" not in page.content()
        assert OUT["no_pdf_studio"]

        # workspaces maks 3 (user punya 2) — cek jumlah kartu <=3 & grid 3 kolom
        cards = page.locator("section:has(h2:text('Your workspaces')) ul > li")
        OUT["ws_cards"] = cards.count()
        assert 0 < OUT["ws_cards"] <= 3
        # recent research rows <=5, kolom, tanpa View all
        page.click("nav [data-nav-key='dashboard']")
        page.wait_for_selector("h1:has-text('Welcome back')", timeout=15000)
        time.sleep(0.5)
        rows = page.locator("section:has(h2:text('Recent research')) ul > li")
        OUT["recent_rows"] = rows.count()
        assert 0 < OUT["recent_rows"] <= 5
        recent_sec = page.locator("section:has(h2:text('Recent research'))").inner_text()
        assert "View all" not in recent_sec, recent_sec
        OUT["recent_no_viewall"] = True
        # stat strip tidak ada
        OUT["no_stat_strip"] = page.locator("h1 >> xpath=following-sibling::*[1]").first.evaluate(
            "e => e.tagName") != "SECTION" or "statistics" not in page.content().lower()
        # font families ter-load
        fonts = page.evaluate("""async () => {
          await document.fonts.ready;
          const s = (c, fam) => getComputedStyle(document.querySelector(c)).fontFamily.includes(fam);
          return { serif: s('h1','Newsreader'), mono: s('.w9-eyebrow, [class*=font-mono]','JetBrains') };
        }""")
        OUT["fonts"] = fonts
        # EN/BM toggle
        page.click("div[role='group'][aria-label='Language'] button:has-text('bm')")
        page.wait_for_timeout(200)
        OUT["bm_h1"] = page.locator("h1").inner_text()
        assert "Selamat kembali" in OUT["bm_h1"], OUT["bm_h1"]
        OUT["html_lang"] = page.evaluate("document.documentElement.lang")
        page.click("div[role='group'][aria-label='Language'] button:has-text('en')")

        # tanpa shadow di kartu/konten utama
        OUT["no_shadow"] = page.evaluate("""() => {
          const bad = [];
          document.querySelectorAll('main *, aside *').forEach(e => {
            const cs = getComputedStyle(e);
            if (cs.boxShadow && cs.boxShadow !== 'none') bad.push(e.className);
          });
          return bad.length === 0;
        }""")
        assert OUT["no_shadow"]

        # sidebar sticky
        OUT["sidebar_sticky"] = page.evaluate(
            "() => getComputedStyle(document.querySelector('aside > div')).position")
        assert "sticky" in OUT["sidebar_sticky"]

        page.screenshot(path="shots/w9f2-1280.png", full_page=True)

        # ---- 768 ----
        page.set_viewport_size({"width": 768, "height": 1024})
        time.sleep(0.4)
        page.screenshot(path="shots/w9f2-768.png", full_page=True)
        # 390 (drawer juga dicek: buka menu, dot tetap ada & aktif)
        page.set_viewport_size({"width": 390, "height": 844})
        time.sleep(0.4)
        page.screenshot(path="shots/w9f2-390.png", full_page=True)
        page.click("button[aria-label='Open menu']")
        page.wait_for_timeout(300)
        d = page.locator("[data-testid='nav-dot']").bounding_box()
        dd = page.locator("div[role='dialog'] [data-nav-key='dashboard']").bounding_box()
        OUT["drawer_dot_active"] = abs(dd["y"] + dd["height"]/2 - (d["y"] + d["height"]/2)) < 2
        assert OUT["drawer_dot_active"], (d, dd)
        page.screenshot(path="shots/w9f2-390-drawer.png")
        ctx.close()

        # ---- reduced motion ----
        ctx2 = browser.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
        pg2 = ctx2.new_page()
        pg2.goto(f"http://localhost:{FRONT_PORT}/login")
        pg2.evaluate("t => localStorage.setItem('studex-token', t)", token)
        pg2.goto(f"http://localhost:{FRONT_PORT}/dashboard")
        pg2.wait_for_selector("h1:has-text('Welcome back')", timeout=15000)
        time.sleep(0.5)
        t = pg2.evaluate("getComputedStyle(document.querySelector(\"[data-testid='nav-dot']\")).transition")
        OUT["reduced_motion_dot_transition"] = t
        assert t == "none", t
        sk = pg2.evaluate("getComputedStyle(document.querySelector('.w9-skeleton')).animationName")
        OUT["reduced_motion_skeleton"] = sk
        pg2.screenshot(path="shots/w9f2-1280-reduced.png", full_page=True)
        ctx2.close()
        browser.close()

if __name__ == "__main__":
    main()
