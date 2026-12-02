#!/usr/bin/env python3
"""QA screenshots: login+signup at 1440 and 390, plus state shots (hover/focus/error/disabled)."""
import asyncio
from playwright.async_api import async_playwright

BASE = "http://localhost:3111"
OUT = "scripts/qa-auth"

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        pg = await browser.new_page(viewport={"width": 1440, "height": 900})

        # --- desktop login ---
        await pg.goto(f"{BASE}/login", wait_until="networkidle")
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path=f"{OUT}/login-1440.png")

        # --- desktop signup ---
        await pg.goto(f"{BASE}/signup", wait_until="networkidle")
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path=f"{OUT}/signup-1440.png")

        # --- states on signup: error on blur, confirm disabled, strength ---
        await pg.goto(f"{BASE}/signup", wait_until="networkidle")
        await pg.wait_for_timeout(800)
        # focus state on name field
        await pg.focus("#ax-signup-name")
        await pg.screenshot(path=f"{OUT}/signup-focus-1440.png")
        # error: blur empty required email
        await pg.focus("#ax-signup-email")
        await pg.click("body", position={"x": 5, "y": 5})  # blur via outside click
        await pg.wait_for_timeout(300)
        # confirm disabled until password filled
        disabled = await pg.is_disabled("#ax-signup-confirm")
        # strength meter: type a password
        await pg.fill("#ax-signup-pw", "Ab1!")
        await pg.wait_for_timeout(200)
        await pg.screenshot(path=f"{OUT}/signup-error-strength-1440.png")
        # mismatch on blur
        await pg.fill("#ax-signup-confirm", "Xy2@")
        await pg.click("body", position={"x": 5, "y": 5})
        await pg.wait_for_timeout(300)
        await pg.screenshot(path=f"{OUT}/signup-mismatch-1440.png")
        print("confirm-disabled-before-pw:", disabled)

        # --- hover state ---
        await pg.hover(".ax-submit-green")
        await pg.wait_for_timeout(300)
        await pg.screenshot(path=f"{OUT}/signup-hover-1440.png")

        # --- mobile 390 ---
        pg2 = await browser.new_page(viewport={"width": 390, "height": 844})
        await pg2.goto(f"{BASE}/login", wait_until="networkidle")
        await pg2.wait_for_timeout(1200)
        await pg2.screenshot(path=f"{OUT}/login-390.png")
        hscroll = await pg2.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        await pg2.goto(f"{BASE}/signup", wait_until="networkidle")
        await pg2.wait_for_timeout(1200)
        await pg2.screenshot(path=f"{OUT}/signup-390.png")
        print("horizontal-scroll-390:", hscroll)

        # --- BM toggle ---
        await pg2.click(".ax-lang-btn >> text=BM")
        await pg2.wait_for_timeout(400)
        await pg2.screenshot(path=f"{OUT}/signup-390-bm.png")
        await pg.close()
        await pg2.close()
        await browser.close()
        print("screenshots done")

asyncio.run(main())
