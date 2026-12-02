import asyncio
from playwright.async_api import async_playwright

BASE = "http://localhost:3111"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()

        # Mobile (touch): no effect, no inline transforms
        ctx = await browser.new_context(viewport={"width": 375, "height": 667}, has_touch=True, is_mobile=True)
        page = await ctx.new_page()
        await page.goto(BASE, wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)
        ts = await page.evaluate("Array.from(document.querySelectorAll('[data-magnetic]')).map(e => e.style.transform)")
        # force a touch pointermove
        await page.evaluate("""
          document.querySelector('[data-magnetic]').parentElement
            .dispatchEvent(new PointerEvent('pointermove', {pointerType: 'touch', clientX: 300, clientY: 300, bubbles: true}));
        """)
        await page.wait_for_timeout(500)
        ts2 = await page.evaluate("Array.from(document.querySelectorAll('[data-magnetic]')).map(e => e.style.transform)")
        print("mobile touch transforms before/after dispatch:", ts, ts2, "inert:", all(not t for t in ts2))

        # reduced motion: footer fully visible, hero inert
        ctx2 = await browser.new_context(viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
        page2 = await ctx2.new_page()
        await page2.goto(BASE, wait_until="domcontentloaded")
        await page2.wait_for_timeout(1500)
        await page2.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await page2.wait_for_timeout(500)
        clip = await page2.locator("footer h2").first.evaluate("e => e.style.clipPath")
        ts3 = await page2.evaluate("Array.from(document.querySelectorAll('[data-magnetic]')).map(e => e.style.transform)")
        print("reduced-motion h2 clip (expect ''):", repr(clip), "| hero transforms (expect all ''):", ts3)

        await browser.close()

asyncio.run(main())
