#!/usr/bin/env python3
"""Detailed focus border dump."""
import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        pg = await b.new_page(viewport={"width": 1440, "height": 900})
        await pg.goto("http://localhost:3111/signup", wait_until="networkidle")
        await pg.wait_for_timeout(500)
        await pg.focus("#ax-signup-name")
        info = await pg.evaluate("""() => {
          const wrap = document.querySelector('#ax-signup-name').closest('.ax-input-wrap');
          const cs = getComputedStyle(wrap);
          return {
            matchesFocus: wrap.matches(':focus-within'),
            borderTop: cs.getPropertyValue('border-top-color') + ' / ' + cs.getPropertyValue('border-top-width'),
            padding: cs.getPropertyValue('padding'),
            green: getComputedStyle(document.querySelector('.ax-shell')).getPropertyValue('--green'),
          };
        }""")
        print(info)
        await b.close()

asyncio.run(main())
