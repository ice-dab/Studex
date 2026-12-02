#!/usr/bin/env python3
"""Debug .ax-stage display + shell box at 390."""
import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        pg = await b.new_page(viewport={"width": 390, "height": 844})
        await pg.goto("http://localhost:3111/signup", wait_until="networkidle")
        await pg.wait_for_timeout(900)
        info = await pg.evaluate("""() => {
          const stage = document.querySelector('.ax-stage');
          const shell = document.querySelector('.ax-shell');
          const orbits = document.querySelector('.ax-orbits');
          return {
            stageDisplay: getComputedStyle(stage).display,
            stageRect: stage.getBoundingClientRect().width,
            orbitsDisplay: orbits ? getComputedStyle(orbits).display : 'none',
            orbitsPos: orbits ? getComputedStyle(orbits).position : '-',
            shellWidth: shell.getBoundingClientRect().width,
            shellMl: getComputedStyle(shell).marginLeft,
          };
        }""")
        for k, v in info.items():
            print(k, "=", v)
        await b.close()

asyncio.run(main())
