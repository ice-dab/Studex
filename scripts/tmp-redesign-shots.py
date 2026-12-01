# Capture screenshots 1440/768/390 + overflow check
# RUN_ID=7d949fa4-ce62-4c3a-85b8-bf50ff528807
import asyncio, json
from playwright.async_api import async_playwright

BASE = "http://localhost:3111/landing"
OUT = "docs/reconstruction/redesign-shots"
SIZES = [(1440, 900, "1440"), (768, 1024, "768"), (390, 844, "390")]

async def scroll_through(page):
    # scroll bottom-up in steps so IntersectionObserver Reveal fires
    height = await page.evaluate("document.body.scrollHeight")
    step = 600
    y = 0
    while y < height:
        await page.evaluate(f"window.scrollTo(0, {y})")
        await page.wait_for_timeout(120)
        y += step
    await page.wait_for_timeout(400)

async def main():
    results = {}
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        for w, h, name in SIZES:
            page = await browser.new_page(viewport={"width": w, "height": h})
            await page.goto(BASE, wait_until="networkidle")
            await page.wait_for_timeout(800)
            await scroll_through(page)
            await page.evaluate("window.scrollTo(0, 0)")
            await page.wait_for_timeout(300)
            await page.screenshot(path=f"{OUT}/landing-{name}.png", full_page=True)
            # overflow check: max right edge of all elements vs viewport
            overflow = await page.evaluate(
                """() => {
                    const de = document.documentElement;
                    let maxRight = 0, worst = '';
                    document.querySelectorAll('body *').forEach(el => {
                        const r = el.getBoundingClientRect();
                        if (r.width > 0 && r.right > maxRight) {
                            maxRight = r.right;
                            worst = el.tagName + '.' + (el.className && el.className.baseVal !== undefined ? el.className.baseVal : (el.className || '')).toString().slice(0, 80);
                        }
                    });
                    return {
                        scroll_overflow_px: de.scrollWidth - de.clientWidth,
                        max_element_right_px: Math.round(maxRight),
                        viewport: de.clientWidth,
                        worst_element: worst
                    };
                }"""
            )
            results[name] = overflow
            await page.close()
        await browser.close()
    print(json.dumps(results, indent=2))

asyncio.run(main())
