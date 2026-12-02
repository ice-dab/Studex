# RUN_ID=2241c320-c984-4a76-b131-1e50964fba31 — probe kenapa nav-dot tidak render
import time
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    msgs = []
    pg.on("console", lambda m: msgs.append((m.type, m.text[:300])))
    pg.on("pageerror", lambda e: msgs.append(("pageerror", str(e)[:300])))
    tok=open('scripts/tmp-w9f2-token.txt').read().strip()
    pg.goto('http://localhost:3031/login')
    pg.evaluate('t => localStorage.setItem("studex-token", t)', tok)
    pg.goto('http://localhost:3031/dashboard')
    time.sleep(2)
    print("title:", pg.title())
    print("h1:", pg.locator("h1").count())
    print("nav:", pg.locator("nav").count())
    print("dot:", pg.locator("[data-testid='nav-dot']").count())
    print("sidebar keys:", pg.eval_on_selector_all("[data-nav-key]", "els => els.map(e => e.getAttribute('data-nav-key'))"))
    print("body text 300:", pg.inner_text("body")[:300].replace("\n", " | "))
    for m in msgs[:15]:
        print("console:", m)
    pg.screenshot(path="shots/w9f2-debug.png")
    b.close()
