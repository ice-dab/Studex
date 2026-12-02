import asyncio
from playwright.async_api import async_playwright

BASE = "http://localhost:3111"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 800})
        await page.goto(BASE, wait_until="networkidle")

        target = page.locator("[data-magnetic]").nth(3)
        tb = await target.bounding_box()
        px, py = tb["x"] + tb["width"] / 2, tb["y"] + tb["height"] / 2
        print("target box:", tb)

        # offsets from element center
        for dx, dy in [(0, 0), (10, 0), (40, 0), (60, 40), (-80, -30)]:
            await page.mouse.move(10, 10)
            await page.wait_for_timeout(400)
            await page.mouse.move(px + dx, py + dy, steps=5)
            await page.wait_for_timeout(800)
            ts = await page.evaluate("Array.from(document.querySelectorAll('[data-magnetic]')).map(e => e.style.transform)")
            print(f"offset({dx},{dy}):", ts)

        await browser.close()

asyncio.run(main())
