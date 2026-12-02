#!/usr/bin/env python3
"""Debug terms error on submit (name 2 chars)."""
import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        pg = await b.new_page(viewport={"width": 1440, "height": 900})
        await pg.goto("http://localhost:3111/signup", wait_until="networkidle")
        await pg.fill("#ax-signup-name", "Tq")
        await pg.fill("#ax-signup-email", "t@uni.edu")
        await pg.fill("#ax-signup-pw", "Abcdefgh123!")
        await pg.fill("#ax-signup-confirm", "Abcdefgh123!")
        await pg.click(".ax-submit-green")
        await pg.wait_for_timeout(800)
        te = await pg.query_selector("#ax-terms-error")
        print("terms-error-elem:", te is not None)
        if te:
            print("terms-error:", repr(await te.text_content()))
        await b.close()

asyncio.run(main())
