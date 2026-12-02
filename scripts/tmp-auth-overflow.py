#!/usr/bin/env python3
"""Find elements overflowing at 390px."""
import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        pg = await b.new_page(viewport={"width": 390, "height": 844})
        await pg.goto("http://localhost:3111/signup", wait_until="networkidle")
        await pg.wait_for_timeout(800)
        over = await pg.evaluate("""() => {
          const w = document.documentElement.clientWidth;
          const bad = [];
          document.querySelectorAll('*').forEach(el => {
            const r = el.getBoundingClientRect();
            if (r.right > w + 1 || r.left < -1) {
              bad.push(`${el.tagName}.${el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className} left=${r.left.toFixed(0)} right=${r.right.toFixed(0)}`);
            }
          });
          return {clientWidth: w, scrollWidth: document.documentElement.scrollWidth, bad: bad.slice(0, 20)};
        }""")
        print("clientWidth", over["clientWidth"], "scrollWidth", over["scrollWidth"])
        for x in over["bad"]:
            print(x)
        await b.close()

asyncio.run(main())
