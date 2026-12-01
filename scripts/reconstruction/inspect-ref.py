# STEP 02 — inspeksi reference site (route discovery + screenshot full-page)
import asyncio, json, pathlib
from playwright.async_api import async_playwright

REF = "https://studex-lab--1r5tktzr.preview.emergentagent.com"
OUT = pathlib.Path("docs/reconstruction/reference-screenshots")
OUT.mkdir(parents=True, exist_ok=True)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width":1440,"height":900})
        page = await ctx.new_page()
        await page.goto(REF, wait_until="networkidle", timeout=60000)
        await page.wait_for_timeout(3000)
        title = await page.title()
        # collect all links
        links = await page.eval_on_selector_all("a", "els => els.map(e => ({href: e.href, text: (e.innerText||'').trim().slice(0,80)}))")
        # headings & sections
        headings = await page.eval_on_selector_all("h1,h2,h3", "els => els.map(e => ({tag:e.tagName, text:(e.innerText||'').trim().slice(0,120)}))")
        # body font / bg from computed style
        style = await page.evaluate("(() => {const b=getComputedStyle(document.body); return {font:b.fontFamily, bg:b.backgroundColor, color:b.color}})()")
        # scroll to bottom to trigger lazy content, then full screenshot
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await page.wait_for_timeout(2000)
        h = await page.evaluate("document.body.scrollHeight")
        await page.screenshot(path=str(OUT/"home-1440-full.png"), full_page=True)
        print(json.dumps({"title":title,"scrollHeight":h,"style":style,"links":links,"headings":headings}, indent=1, ensure_ascii=False))
        await b.close()

asyncio.run(main())
