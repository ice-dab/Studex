#!/usr/bin/env python3
"""Debug computed grid placement at 390."""
import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        pg = await b.new_page(viewport={"width": 390, "height": 844})
        await pg.goto("http://localhost:3111/signup", wait_until="networkidle")
        await pg.wait_for_timeout(900)
        info = await pg.evaluate("""() => {
          const shell = document.querySelector('.ax-shell');
          const brand = document.querySelector('.ax-brand');
          const cs = getComputedStyle(shell);
          const cb = getComputedStyle(brand);
          const r = brand.getBoundingClientRect();
          return {
            shellClass: shell.className,
            display: cs.display,
            cols: cs.gridTemplateColumns,
            brandOrder: cb.order,
            brandGridCol: cb.gridColumn,
            brandRight: r.right,
            mediaMatches: matchMedia('(max-width: 760px)').matches,
          };
        }""")
        for k, v in info.items():
            print(k, "=", v)
        await b.close()

asyncio.run(main())
