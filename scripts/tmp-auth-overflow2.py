#!/usr/bin/env python3
"""Verify no horizontal scroll on login AND signup at 390 and 360."""
import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for path in ["login", "signup"]:
            for w in [390, 360]:
                pg = await b.new_page(viewport={"width": w, "height": 844})
                await pg.goto(f"http://localhost:3111/{path}", wait_until="networkidle")
                await pg.wait_for_timeout(900)
                sw = await pg.evaluate("document.documentElement.scrollWidth")
                cw = await pg.evaluate("document.documentElement.clientWidth")
                print(f"{path}@{w}: scrollWidth={sw} clientWidth={cw} overflow={sw > cw}")
                await pg.close()
        await b.close()

asyncio.run(main())
