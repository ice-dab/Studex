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

        async def goto_clip(target_top_frac):
            await page.evaluate(f"""
              const el = document.querySelector('footer h2');
              const r = el.getBoundingClientRect();
              window.scrollBy(0, r.top - innerHeight * {target_top_frac});
            """)
            await page.wait_for_timeout(400)
            return await h2.evaluate("e => e.style.clipPath")

        # screenshot exactly the h2 element box at 3 reveal levels
        for frac, name in [(0.92, "h2-early"), (0.75, "h2-mid"), (0.4, "h2-late")]:
            clipv = await goto_clip(frac)
            await h2.screenshot(path=f"{OUT}/{name}.png")
            print(name, "clip:", clipv)

        await browser.close()

asyncio.run(main())
