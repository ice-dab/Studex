from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch()
    for w in (360, 768, 1280):
        pg = b.new_page(viewport={"width": w, "height": 800})
        for r in ("login", "signup"):
            pg.goto(f"http://localhost:3100/{r}", wait_until="networkidle")
            pg.wait_for_timeout(700)
            pg.screenshot(path=f"shots/neonauth/{r}-{w}.png", full_page=True)
            t = pg.content()
            hs = pg.evaluate("document.documentElement.scrollWidth>document.documentElement.clientWidth")
            print(r, w, "google", "Google" in t, "ms", "Microsoft" in t, "github", "GitHub" in t, "hscroll", hs)
    b.close()
