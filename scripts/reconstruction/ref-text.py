# STEP 03 — dump full reference text (EN + BM) & remaining computed values
import asyncio, json, pathlib
from playwright.async_api import async_playwright

REF = "https://studex-lab--1r5tktzr.preview.emergentagent.com"
OUT = pathlib.Path("docs/reconstruction")

async def dump(page):
    # per-section innerText
    secs = {}
    for sid in ["top"]:
        el = page.locator(f"#{sid}")
        secs[sid] = await el.inner_text()
    body = await page.locator("body").inner_text()
    return {"body": body}

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width":1440,"height":900})
        page = await ctx.new_page()
        await page.goto(REF, wait_until="networkidle", timeout=60000)
        for y in range(0, 9000, 600):
            await page.evaluate(f"window.scrollTo(0,{y})"); await page.wait_for_timeout(150)
        await page.evaluate("window.scrollTo(0,0)"); await page.wait_for_timeout(500)
        en = await page.locator("body").inner_text()
        (OUT/"ref-text-en.txt").write_text(en)
        # BM
        btn = page.locator("header button", has_text="BM").first
        await btn.click(); await page.wait_for_timeout(800)
        bm = await page.locator("body").inner_text()
        (OUT/"ref-text-bm.txt").write_text(bm)
        print("EN chars:", len(en), "| BM chars:", len(bm))
        await b.close()

asyncio.run(main())
