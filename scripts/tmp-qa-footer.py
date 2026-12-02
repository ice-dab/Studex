import asyncio
from playwright.async_api import async_playwright

BASE = "http://localhost:3111"
OUT = "/Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/scripts/qa-shots"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 800})
        await page.goto(BASE, wait_until="networkidle")
        h2 = page.locator("footer h2").first

        # scroll to where h2 top is ~75% viewport => partial reveal
        await page.evaluate("""
          const el = document.querySelector('footer h2');
          const r = el.getBoundingClientRect();
          const target = 0.75 * innerHeight;   // desired top
          window.scrollBy(0, r.top - target);
        """)
        await page.wait_for_timeout(400)
        print("partial clip:", await h2.evaluate("e => e.style.clipPath"))
        await page.screenshot(path=f"{OUT}/footer-partial.png")

        # scroll a bit more => more reveal
        await page.evaluate("window.scrollBy(0, 150)")
        await page.wait_for_timeout(400)
        print("more clip:", await h2.evaluate("e => e.style.clipPath"))
        await page.screenshot(path=f"{OUT}/footer-more.png")

        # scroll back up => reveal reverses
        await page.evaluate("window.scrollBy(0, -300)")
        await page.wait_for_timeout(400)
        print("reversed clip:", await h2.evaluate("e => e.style.clipPath"))
        await page.screenshot(path=f"{OUT}/footer-reversed.png")

        await browser.close()

asyncio.run(main())
