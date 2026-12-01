# STEP 02 — viewport + interaction screenshots
import asyncio, pathlib
from playwright.async_api import async_playwright

REF = "https://studex-lab--1r5tktzr.preview.emergentagent.com"
OUT = pathlib.Path("docs/reconstruction/reference-screenshots")

VPS = {"1440x900": (1440,900), "1280x800": (1280,800), "768x1024": (768,1024), "390x844": (390,844)}

async def scroll_full(page):
    for y in range(0, 9000, 600):
        await page.evaluate(f"window.scrollTo(0,{y})")
        await page.wait_for_timeout(200)
    await page.evaluate("window.scrollTo(0,0)")
    await page.wait_for_timeout(600)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        # 1. viewports full-page
        for name,(w,h) in VPS.items():
            ctx = await b.new_context(viewport={"width":w,"height":h})
            page = await ctx.new_page()
            await page.goto(REF, wait_until="networkidle", timeout=60000)
            await page.wait_for_timeout(2000)
            await scroll_full(page)
            await page.screenshot(path=str(OUT/f"home-{name}-full.png"), full_page=True)
            # hero-only shot
            await page.screenshot(path=str(OUT/f"home-{name}-hero.png"))
            await ctx.close()
        print("viewports done")
        # 2. interactions at 1440
        ctx = await b.new_context(viewport={"width":1440,"height":900})
        page = await ctx.new_page()
        await page.goto(REF, wait_until="networkidle", timeout=60000)
        await page.wait_for_timeout(2000)
        # header hover state on nav link
        await page.hover("header a")
        await page.screenshot(path=str(OUT/"int-header-hover.png"))
        # FAQ expand item 02
        faq2 = page.locator("h3", has_text="What do the three badges mean?").first
        await faq2.scroll_into_view_if_needed()
        await page.wait_for_timeout(400)
        await faq2.click()
        await page.wait_for_timeout(600)
        await page.screenshot(path=str(OUT/"int-faq-open.png"))
        # language toggle to BM
        btn = page.locator("header button", has_text="BM").first
        if await btn.count():
            await btn.click(); await page.wait_for_timeout(800)
            await page.screenshot(path=str(OUT/"int-lang-bm.png"))
            # back to EN
            await page.locator("header button", has_text="EN").first.click()
        print("desktop interactions done")
        # 3. mobile menu
        ctx2 = await b.new_context(viewport={"width":390,"height":844})
        page2 = await ctx2.new_page()
        await page2.goto(REF, wait_until="networkidle", timeout=60000)
        await page2.wait_for_timeout(2000)
        # find burger
        burger = page2.locator("header button[aria-expanded]").first
        if not await burger.count():
            burger = page2.locator("header button").last
        await burger.click()
        await page2.wait_for_timeout(600)
        await page2.screenshot(path=str(OUT/"int-mobile-menu.png"))
        print("mobile menu done")
        await b.close()

asyncio.run(main())
