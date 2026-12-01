# STEP 06 — capture local implementation screenshots at all viewports + interactions
import asyncio, pathlib
from playwright.async_api import async_playwright

BASE = "http://localhost:3010"
OUT = pathlib.Path("docs/reconstruction/local-screenshots")
OUT.mkdir(parents=True, exist_ok=True)

VPS = {"1440x900": (1440,900), "1280x800": (1280,800), "768x1024": (768,1024), "390x844": (390,844)}

async def scroll_full(page):
    for y in range(0, 12000, 600):
        await page.evaluate(f"window.scrollTo(0,{y})")
        await page.wait_for_timeout(150)
    await page.evaluate("window.scrollTo(0,0)")
    await page.wait_for_timeout(500)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name,(w,h) in VPS.items():
            ctx = await b.new_context(viewport={"width":w,"height":h})
            page = await ctx.new_page()
            errors = []
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append(str(e)))
            await page.goto(BASE, wait_until="networkidle", timeout=60000)
            await page.wait_for_timeout(1500)
            await scroll_full(page)
            await page.screenshot(path=str(OUT/f"home-{name}-full.png"), full_page=True)
            await page.screenshot(path=str(OUT/f"home-{name}-hero.png"))
            print(name, "console errors:", len(errors), errors[:3])
            await ctx.close()
        # interactions 1440
        ctx = await b.new_context(viewport={"width":1440,"height":900})
        page = await ctx.new_page()
        await page.goto(BASE, wait_until="networkidle", timeout=60000)
        await page.wait_for_timeout(1500)
        # click a paper in demo (select ultrasound = Check)
        card = page.locator("h3", has_text="Neuroplasticity Modulation").first
        await card.scroll_into_view_if_needed()
        await card.click()
        await page.wait_for_timeout(700)
        await page.screenshot(path=str(OUT/"int-demo-selected.png"))
        # filter Credible
        pill = page.get_by_role("button", name="Credible 3").first
        await pill.click()
        await page.wait_for_timeout(500)
        # FAQ open item 2
        faq2 = page.locator("h3 button", has_text="What do the three badges mean?").first
        await faq2.scroll_into_view_if_needed()
        await faq2.click()
        await page.wait_for_timeout(600)
        await page.screenshot(path=str(OUT/"int-faq-open.png"))
        # lang toggle BM
        await page.locator("header button", has_text="BM").first.click()
        await page.wait_for_timeout(800)
        await page.screenshot(path=str(OUT/"int-lang-bm.png"))
        print("interactions done")
        # mobile menu
        ctx2 = await b.new_context(viewport={"width":390,"height":844})
        page2 = await ctx2.new_page()
        await page2.goto(BASE, wait_until="networkidle", timeout=60000)
        await page2.wait_for_timeout(1500)
        await page2.locator("header button[aria-label='Menu']").first.click()
        await page2.wait_for_timeout(500)
        await page2.screenshot(path=str(OUT/"int-mobile-menu.png"))
        print("mobile menu done")
        await b.close()

asyncio.run(main())
