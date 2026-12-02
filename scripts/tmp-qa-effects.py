import asyncio
from playwright.async_api import async_playwright

BASE = "http://localhost:3111"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 800})
        await page.goto(BASE, wait_until="networkidle")

        # ---------- HERO: magnetic ----------
        board = page.locator("[data-magnetic]").first
        box = await board.bounding_box()
        cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2

        async def transforms():
            return await page.evaluate(
                "Array.from(document.querySelectorAll('[data-magnetic]')).map(e => e.style.transform)"
            )

        before = await transforms()
        # enter from far outside then hover over a card
        target = page.locator("[data-magnetic]").nth(3)  # first result card
        tb = await target.bounding_box()
        px, py = tb["x"] + tb["width"] / 2, tb["y"] + tb["height"] / 2
        await page.mouse.move(10, 10)
        await page.mouse.move(px, py, steps=15)
        await page.wait_for_timeout(700)
        during = await transforms()

        await page.mouse.move(10, 400, steps=15)
        await page.wait_for_timeout(1000)
        after = await transforms()

        print("hero before:", before)
        print("hero during:", during)
        print("hero after :", after)
        print("any_moved:", any(t for t in during), "| all_reset:", all(not t for t in after))

        # ---------- FOOTER: scroll reveal ----------
        for sel in ["footer h2"]:
            loc = page.locator(sel).first
            for frac in [0.0, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0]:
                await page.evaluate(f"window.scrollTo(0, document.body.scrollHeight * {frac})")
                await page.wait_for_timeout(250)
                clip = await loc.evaluate("e => e.style.clipPath")
                print(f"{sel} @{frac}: {clip}")
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.8)")
            await page.wait_for_timeout(250)
            print("reverse @0.8:", await loc.evaluate("e => e.style.clipPath"))

        await browser.close()

asyncio.run(main())
