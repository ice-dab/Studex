import asyncio
from playwright.async_api import async_playwright

BASE = "http://localhost:3111"
OUT = "/Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/scripts/qa-shots"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 800})
        await page.goto(BASE, wait_until="networkidle")

        # HERO shots
        target = page.locator("[data-magnetic]").nth(3)
        tb = await target.bounding_box()
        px, py = tb["x"] + tb["width"] / 2, tb["y"] + tb["height"] / 2
        board = page.locator("[data-magnetic]").nth(1)
        bb = await board.bounding_box()
        clip = {"x": bb["x"] - 30, "y": bb["y"] - 60, "width": bb["width"] + 60, "height": bb["height"] + 80}

        await page.mouse.move(10, 10)
        await page.screenshot(path=f"{OUT}/hero-1-before.png", clip=clip)
        await page.mouse.move(px + 12, py, steps=15)
        await page.wait_for_timeout(800)
        await page.screenshot(path=f"{OUT}/hero-2-during.png", clip=clip)
        await page.mouse.move(10, 400, steps=15)
        await page.wait_for_timeout(1000)
        await page.screenshot(path=f"{OUT}/hero-3-after-leave.png", clip=clip)
        ts = await page.evaluate("Array.from(document.querySelectorAll('[data-magnetic]')).map(e => e.style.transform)")
        print("after-leave transforms (expect all empty):", ts)

        # FOOTER shots
        for frac, name in [(0.8, "footer-1-partial"), (0.85, "footer-2-more"), (1.0, "footer-3-full"), (0.8, "footer-4-reversed")]:
            await page.evaluate(f"window.scrollTo(0, document.body.scrollHeight * {frac})")
            await page.wait_for_timeout(400)
            await page.screenshot(path=f"{OUT}/{name}.png", full_page=False)
            clipv = await page.locator("footer h2").first.evaluate("e => e.style.clipPath")
            print(f"{name} h2 clip: {clipv}")

        await browser.close()

asyncio.run(main())
