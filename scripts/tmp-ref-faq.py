# STEP 03 — expand all FAQ items and dump answers
import asyncio, pathlib
from playwright.async_api import async_playwright

REF = "https://studex-lab--1r5tktzr.preview.emergentagent.com"

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width":1440,"height":900})
        page = await ctx.new_page()
        await page.goto(REF, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_timeout(5000)
        for y in range(0, 9000, 600):
            await page.evaluate(f"window.scrollTo(0,{y})"); await page.wait_for_timeout(100)
        # click all FAQ questions
        qs = ["What do the three badges mean?", "What happens when Studex", "Can I export my results?", "Is the interface available in Bahasa Melayu?"]
        for q in qs:
            loc = page.locator("h3", has_text=q).first
            await loc.scroll_into_view_if_needed()
            await loc.click()
            await page.wait_for_timeout(500)
        txt = await page.locator("#faq").inner_text()
        pathlib.Path("docs/reconstruction/ref-faq-full.txt").write_text(txt)
        print(txt)
        await b.close()

asyncio.run(main())
