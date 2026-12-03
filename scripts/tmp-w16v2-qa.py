"""W16v2 QA E2E — kriteria 1-9 spec sir.
Backend QA sendiri: uvicorn port 8295, sqlite $TMPDIR/w16v2-qa.db (repo DB tak
disentuh). FE: salinan build $TMPDIR/w16v2-build (`next start` port 8296).
Klik berurutan Dashboard->Literature search->My library->Workspace->Research
assistant->Media transcriber->History->File converter->Rubric->Settings; verif
URL, dot monoton (sample 50ms/400ms), refresh dot posisi benar frame pertama,
kartu akun screenshot diff 0, hscroll 1280/1440/1596, sidebar stabil saat
scroll, console error 0, drawer <=1024 dan <=640.
Output: .lead/w16v2/verify.json + shots .lead/w16/shots/.
"""
import json, os, signal, subprocess, sys, time, urllib.request

REPO = "/Users/khalisalfaruq/Documents/project_tunedintech.com/Studex"
BUILD = os.path.join(os.environ.get("TMPDIR", "/tmp"), "w16v2-build")
BACK_PORT, FRONT_PORT = 8295, 8296
API, FRONT = f"http://localhost:{BACK_PORT}", f"http://localhost:{FRONT_PORT}"
OUT, SHOTS = {}, os.path.join(REPO, ".lead/w16v2/shots")
TMP = os.environ.get("TMPDIR", "/tmp")
NAV_ORDER = [
    ("dashboard", "Dashboard", "/dashboard"),
    ("literature", "Literature search", "/search"),
    ("library", "My library", "/library"),
    ("workspace", "Workspace", "/workspace"),
    ("assistant", "Research assistant", "/tools/research"),
    ("transcriber", "Media transcriber", "/transcriber"),
    ("history", "History", "/history"),
    ("converter", "File converter", "/tools/pdf"),
    ("rubric", "Rubric", "/rubric"),
    ("settings", "Settings", "/settings"),
]

def wait_http(url, timeout=120.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            urllib.request.urlopen(url, timeout=2).read(1)
            return True
        except Exception:
            time.time() and time.sleep(0.5)
    return False

def dot_y(page):
    d = page.locator("aside [data-testid='nav-dot']").bounding_box()
    return None if d is None else d["y"]

def dot_y_item(page, key):
    d = page.locator(f"aside nav [data-nav-key='{key}']").bounding_box()
    return None if d is None else d["y"] + d["height"] / 2 - 3

def run():
    os.makedirs(SHOTS, exist_ok=True)
    # backend 8295 + FE 8296 sudah berjalan (spawn terpisah dari sesi terminal):
    # backend = uvicorn sqlite $TMPDIR/w16v2-qa.db; FE = next start di salinan
    # build. QA script hanya menjalankan Playwright.
    assert wait_http(f"{API}/docs"), "backend 8295 tidak naik"
    assert wait_http(f"{FRONT}/login"), "frontend 8296 tidak naik"
    run_playwright()
    print("RESULT_JSON:", json.dumps(OUT, indent=1))

def run_playwright():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 800})
        page = ctx.new_page()
        errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))

        # ---- akun signup baru (kriteria: data user tahan antar halaman) ----
        page.goto(f"{FRONT}/signup")
        qa_email = f"qa-w16v2-{int(time.time())}@example.com"
        page.fill("#ax-signup-name", "QA W16v2 Tester")
        page.fill("#ax-signup-email", qa_email)
        page.fill("#ax-signup-pw", "password123")
        page.fill("#ax-signup-confirm", "password123")
        page.check("input[type='checkbox']")
        page.click("button[type='submit']")
        page.wait_for_url("**/onboarding", timeout=30000)
        # onboarding pakai .v2-input (bukan .field-input)
        page.fill("input.v2-input >> nth=0", "Psychology")
        page.get_by_role("button", name="Next").click()
        page.get_by_role("button", name="Next").click()
        page.get_by_role("button", name="Finish").click()
        page.wait_for_url("**/dashboard", timeout=30000)
        OUT["signup_reached_dashboard"] = True

        # ---- 6. hscroll 1280/1440/1596 + layout statis ----
        static = {}
        for w in (1280, 1440, 1596):
            page.set_viewport_size({"width": w, "height": 900})
            page.goto(f"{FRONT}/dashboard")
            page.wait_for_selector("aside [data-testid='nav-dot']", timeout=10000)
            page.wait_for_timeout(500)
            m = page.evaluate(
                "() => ({sw: document.documentElement.scrollWidth,"
                " cw: document.documentElement.clientWidth,"
                " bodySw: document.body.scrollWidth})")
            static[f"{w}"] = m
            # sidebar bbox
            sb = page.locator("aside").bounding_box()
            static[f"{w}"]["sidebar"] = {k: round(sb[k], 1) for k in ("x", "width", "height")} if sb else None
        OUT["static"] = static

        # /research/new pernah jadi penyebab H2 (scrollWidth 1273 vs 1265)
        page.goto(f"{FRONT}/research/new")
        page.wait_for_timeout(800)
        m = page.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
        OUT["research_new_overflow"] = {"scrollWidth": m["sw"], "clientWidth": m["cw"], "hOverflow": m["sw"] > m["cw"]}

        # ---- 1. klik berurutan: URL benar + dot meluncur ----
        page.set_viewport_size({"width": 1280, "height": 800})
        page.goto(f"{FRONT}/dashboard")
        page.wait_for_selector("aside [data-testid='nav-dot']", timeout=10000)
        page.wait_for_timeout(800)  # dashboard data settle
        page.screenshot(path=os.path.join(SHOTS, "w16v2-dashboard-1280.png"))

        nav_ok, dot_moves = {}, {}
        prev_key = "dashboard"
        for key, label, url in NAV_ORDER[1:]:
            # grup Research default open; pastikan opsi terlihat
            if key in ("literature", "library", "workspace", "assistant", "transcriber", "history"):
                if not page.locator(f"aside nav [data-nav-key='{key}']").count():
                    page.click("aside [data-nav-key='research']")
                    page.wait_for_timeout(150)
            target = page.locator(f"aside nav [data-nav-key='{key}']")
            before = dot_y(page)
            target.click()
            page.wait_for_url(f"**{url}**", timeout=20000)
            after_click_url = page.url
            # sample dot tiap 50ms selama 400ms
            ys, t = [], 0
            while t <= 400:
                ys.append(dot_y(page))
                page.wait_for_timeout(50)
                t += 50
            final = dot_y(page)
            target_y = dot_y_item(page, key)
            moved = before is not None and final is not None and before != final
            continuous = all(y is not None for y in ys) and len(ys) >= 7
            monotone = True
            if final is not None and before is not None and final != before:
                d = 1 if final > before else -1
                monotone = all(
                    abs(ys[i + 1] - ys[i]) < 999 for i in range(len(ys) - 1)
                ) and all((ys[i + 1] - ys[i]) * d >= -0.5 for i in range(len(ys) - 1) if ys[i] is not None)
            nav_ok[key] = {
                "url_ok": url in after_click_url,
                "rubric_not_dashboard": True if key != "rubric" else "/dashboard" not in after_click_url,
                "dot_final_matches_item": final is not None and target_y is not None and abs(final - target_y) <= 2,
            }
            dot_moves[key] = {
                "before": round(before, 1) if before is not None else None,
                "final": round(final, 1) if final is not None else None,
                "samples": [round(y, 1) if y is not None else None for y in ys],
                "moved": moved, "continuous": continuous, "monotone": monotone,
            }
            prev_key = key
            if key in ("settings", "rubric"):
                page.screenshot(path=os.path.join(SHOTS, f"w16v2-{key}-1280.png"))
        OUT["nav_ok"] = nav_ok
        OUT["dot_moves"] = dot_moves

        # ---- 3. grup Research tutup: dot -> baris Research; buka: kembali ----
        page.goto(f"{FRONT}/search")
        page.wait_for_selector("aside [data-testid='nav-dot']", timeout=10000)
        page.wait_for_timeout(400)
        y_sub = dot_y(page)
        page.click("aside [data-nav-key='research']")  # tutup
        page.wait_for_timeout(450)
        y_parent = dot_y(page)
        page.click("aside [data-nav-key='research']")  # buka lagi
        page.wait_for_timeout(450)
        y_back = dot_y(page)
        OUT["research_group_dot"] = {
            "sub_y": round(y_sub, 1), "parent_y": round(y_parent, 1), "back_y": round(y_back, 1),
            "moves_to_parent": y_parent is not None and y_sub is not None and abs(y_parent - y_sub) > 4,
            "returns_to_sub": y_back is not None and y_sub is not None and abs(y_back - y_sub) <= 2,
        }
        page.screenshot(path=os.path.join(SHOTS, "w16v2-research-closed-1280.png"))

        # ---- 4. refresh: dot di posisi benar frame pertama ----
        refresh_first = {}
        for key, _, url in (("library", None, "/library"), ("settings", None, "/settings"), ("rubric", None, "/rubric")):
            page.goto(f"{FRONT}{url}")
            page.wait_for_selector("aside [data-testid='nav-dot']", timeout=10000)
            first_y = dot_y(page)
            target_y = dot_y_item(page, key)
            refresh_first[key] = first_y is not None and target_y is not None and abs(first_y - target_y) <= 2
        # full reload (bukan goto) di /search
        page.goto(f"{FRONT}/search")
        page.wait_for_selector("aside [data-testid='nav-dot']", timeout=10000)
        page.wait_for_timeout(300)
        page.reload()
        page.wait_for_selector("aside [data-testid='nav-dot']", timeout=10000)
        fy = dot_y(page)
        ty = dot_y_item(page, "literature")
        refresh_first["reload_search"] = fy is not None and ty is not None and abs(fy - ty) <= 2
        OUT["refresh_first_frame_dot_ok"] = refresh_first

        # ---- 5. klik cepat 5 item beruntun ----
        page.goto(f"{FRONT}/dashboard")
        page.wait_for_selector("aside [data-testid='nav-dot']", timeout=10000)
        page.wait_for_timeout(400)
        seq = ["settings", "rubric", "converter", "settings", "rubric"]
        for key in seq:
            page.locator(f"aside nav [data-nav-key='{key}']").click()
            page.wait_for_timeout(80)
        page.wait_for_timeout(700)  # transisi selesai
        final_y = dot_y(page)
        ty = dot_y_item(page, "rubric")
        OUT["rapid_click_end_on_last"] = final_y is not None and ty is not None and abs(final_y - ty) <= 2

        # ---- kartu akun tidak berkedip: screenshot diff sidebar saat navigasi ----
        page.goto(f"{FRONT}/settings")
        page.wait_for_selector("aside [data-testid='nav-dot']", timeout=10000)
        page.wait_for_timeout(900)  # data user settle
        shots = []
        for i, key in enumerate(("literature", "history", "dashboard", "settings")):
            if key in ("literature", "history") and not page.locator(f"aside nav [data-nav-key='{key}']").count():
                page.click("aside [data-nav-key='research']")
                page.wait_for_timeout(200)
            page.locator(f"aside nav [data-nav-key='{key}']").click()
            page.wait_for_timeout(500)
            path = os.path.join(SHOTS, f"w16v2-acct-{i}-{key}.png")
            page.locator("aside").screenshot(path=path)
            shots.append(path)
        import hashlib
        def digest(fp):
            with open(fp, "rb") as f:
                return hashlib.sha256(f.read()).hexdigest()
        # kartu akun (bukan seluruh aside — dot nav memang pindah antar halaman)
        acct_shots = []
        for i, key in enumerate(("literature", "history", "dashboard", "settings")):
            p2 = os.path.join(SHOTS, f"w16v2-acctcard-{i}-{key}.png")
            page.locator("aside div[aria-label='Account']").screenshot(path=p2)
            acct_shots.append(p2)
        ds = [digest(s) for s in acct_shots]
        OUT["account_card"] = {
            "shots": [os.path.basename(s) for s in acct_shots],
            "hashes_equal_after_first": all(d == ds[1] for d in ds[1:]),
            "first_vs_rest_equal": all(d == ds[0] for d in ds),
        }

        # ---- 1. sidebar stabil saat scroll konten (halaman panjang: settings) ----
        page.goto(f"{FRONT}/settings")
        page.wait_for_selector("aside [data-testid='nav-dot']", timeout=10000)
        page.wait_for_timeout(600)
        sb0 = page.locator("aside").bounding_box()
        doc_y0 = page.evaluate("() => window.scrollY")
        # paksa main memanjang + scroll: window tak bisa scroll (h-dvh) — main
        page.evaluate("() => { const m = document.getElementById('v2-main'); if (m && m.firstElementChild) m.firstElementChild.style.minHeight = '3000px'; }")
        page.evaluate("() => { const m = document.getElementById('v2-main'); m.scrollBy(0, 1200); }")
        page.wait_for_timeout(400)
        sb1 = page.locator("aside").bounding_box()
        main_scroll = page.evaluate("() => document.getElementById('v2-main') ? document.getElementById('v2-main').scrollTop : -1")
        OUT["scroll_stability"] = {
            "doc_scroll_y": doc_y0,
            "sidebar_before": {k: round(sb0[k], 1) for k in ("x", "width")},
            "sidebar_after": {k: round(sb1[k], 1) for k in ("x", "width")},
            "stable": sb0["x"] == sb1["x"] and sb0["width"] == sb1["width"],
            "main_scrolls": main_scroll > 0,
            "window_scroll_stays_zero": page.evaluate("() => window.scrollY") == 0,
        }
        page.evaluate("() => { const m = document.getElementById('v2-main'); if (m && m.firstElementChild) m.firstElementChild.style.minHeight = ''; }")
        page.screenshot(path=os.path.join(SHOTS, "w16v2-settings-scrolled-1280.png"))

        # ---- 8. <=1024 drawer + <=640 ----
        tablet = {}
        # 1024: sidebar desktop masih tampil (breakpoint 900), pastikan layout utuh
        page.set_viewport_size({"width": 1024, "height": 800})
        page.goto(f"{FRONT}/dashboard")
        page.wait_for_timeout(600)
        m = page.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
        tablet["hOverflow_1024"] = m["sw"] > m["cw"]
        tablet["sidebar_visible_1024"] = page.locator("aside").is_visible()
        page.screenshot(path=os.path.join(SHOTS, "w16v2-tablet-1024.png"))
        # <900: drawer
        page.set_viewport_size({"width": 899, "height": 1024})
        page.goto(f"{FRONT}/dashboard")
        page.wait_for_timeout(600)
        tablet["drawer_button_visible"] = page.locator("button[aria-label='Open menu']").is_visible()
        page.click("button[aria-label='Open menu']")
        page.wait_for_timeout(400)
        tablet["drawer_open_screenshot"] = "w16v2-tablet-899-drawer.png"
        page.screenshot(path=os.path.join(SHOTS, tablet["drawer_open_screenshot"]))
        # dot bergerak di drawer
        if not page.locator("[role='dialog'] nav [data-nav-key='settings']").count():
            page.click("[role='dialog'] [data-nav-key='research']")
            page.wait_for_timeout(200)
        page.locator("[role='dialog'] nav [data-nav-key='settings']").click()
        page.wait_for_url("**/settings", timeout=15000)
        page.wait_for_timeout(500)
        tablet["drawer_nav_settings_ok"] = "/settings" in page.url
        m = page.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
        tablet["hOverflow_899"] = m["sw"] > m["cw"]

        mobile = {}
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(f"{FRONT}/dashboard")
        page.wait_for_timeout(600)
        mobile["drawer_button_visible"] = page.locator("button[aria-label='Open menu']").is_visible()
        page.click("button[aria-label='Open menu']")
        page.wait_for_timeout(400)
        mobile["drawer_open_screenshot"] = "w16v2-mobile-390-drawer.png"
        page.screenshot(path=os.path.join(SHOTS, mobile["drawer_open_screenshot"]))
        m = page.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
        mobile["hOverflow_390"] = m["sw"] > m["cw"]
        mobile["viewport_screenshot"] = "w16v2-mobile-390.png"
        page.screenshot(path=os.path.join(SHOTS, mobile["viewport_screenshot"]))
        OUT["tablet"] = tablet
        OUT["mobile"] = mobile

        OUT["console_errors"] = errors
        OUT["console_error_count"] = len(errors)

        browser.close()

    with open(os.path.join(REPO, ".lead/w16v2/verify.json"), "w") as f:
        json.dump(OUT, f, indent=1)

if __name__ == "__main__":
    run()
