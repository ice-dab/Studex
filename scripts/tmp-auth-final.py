#!/usr/bin/env python3
"""Final QA: screenshots 1440/390 after fixes + route transition (login <-> signup)."""
import asyncio
from playwright.async_api import async_playwright

BASE = "http://localhost:3111"
OUT = "scripts/qa-auth"

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        pg = await b.new_page(viewport={"width": 1440, "height": 900})
        await pg.goto(f"{BASE}/login", wait_until="networkidle")
        await pg.wait_for_timeout(1300)
        await pg.screenshot(path=f"{OUT}/login-1440.png")
        await pg.goto(f"{BASE}/signup", wait_until="networkidle")
        await pg.wait_for_timeout(1300)
        await pg.screenshot(path=f"{OUT}/signup-1440.png")
        # states
        await pg.focus("#ax-signup-name")
        await pg.screenshot(path=f"{OUT}/signup-focus-1440.png")
        await pg.fill("#ax-signup-pw", "Ab1!")
        await pg.fill("#ax-signup-email", "")
        await pg.focus("#ax-signup-email")
        await pg.click("body", position={"x": 5, "y": 5})
        await pg.wait_for_timeout(400)
        await pg.screenshot(path=f"{OUT}/signup-error-strength-1440.png")
        await pg.fill("#ax-signup-confirm", "Zz9!")
        await pg.click("body", position={"x": 5, "y": 5})
        await pg.wait_for_timeout(400)
        await pg.screenshot(path=f"{OUT}/signup-mismatch-1440.png")
        await pg.hover(".ax-submit-green")
        await pg.wait_for_timeout(300)
        await pg.screenshot(path=f"{OUT}/signup-hover-1440.png")

        # Route transition: click switch link, brand column should move sides.
        await pg.goto(f"{BASE}/login", wait_until="networkidle")
        await pg.wait_for_timeout(600)
        before = await pg.evaluate("""() => ({
            shell: document.querySelector('.ax-shell').className,
            brandRight: Math.round(document.querySelector('.ax-brand').getBoundingClientRect().x),
        })""")
        await pg.click(".ax-switch .ax-link")
        await pg.wait_for_timeout(1000)
        after = await pg.evaluate("""() => ({
            shell: document.querySelector('.ax-shell').className,
            brandX: Math.round(document.querySelector('.ax-brand').getBoundingClientRect().x),
            cardTilt: getComputedStyle(document.querySelector('.ax-card')).transform,
        })""")
        print("before:", before)
        print("after:", after)

        # mobile final
        pg2 = await b.new_page(viewport={"width": 390, "height": 844})
        await pg2.goto(f"{BASE}/login", wait_until="networkidle")
        await pg2.wait_for_timeout(1200)
        await pg2.screenshot(path=f"{OUT}/login-390.png")
        await pg2.goto(f"{BASE}/signup", wait_until="networkidle")
        await pg2.wait_for_timeout(1200)
        await pg2.screenshot(path=f"{OUT}/signup-390.png")
        await pg2.click(".ax-lang-btn >> text=BM")
        await pg2.wait_for_timeout(400)
        await pg2.screenshot(path=f"{OUT}/signup-390-bm.png")
        await b.close()
        print("final screenshots done")

asyncio.run(main())
