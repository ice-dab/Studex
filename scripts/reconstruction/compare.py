# STEP 06 — side-by-side composites: reference | local, per viewport
import asyncio, pathlib
from playwright.async_api import async_playwright

REF = "https://studex-lab--1r5tktzr.preview.emergentagent.com"
LOC = "http://localhost:3010"
OUT = pathlib.Path("docs/reconstruction/comparison")
OUT.mkdir(parents=True, exist_ok=True)

VPS = {"1440x900": (1440,900), "768x1024": (768,1024), "390x844": (390,844)}

async def capture(page, url):
    await page.goto(url, wait_until="domcontentloaded", timeout=60000)
    await page.wait_for_timeout(4000)
    for y in range(0, 12000, 600):
        await page.evaluate(f"window.scrollTo(0,{y})")
        await page.wait_for_timeout(120)
    await page.evaluate("window.scrollTo(0,0)")
    await page.wait_for_timeout(400)
    return await page.screenshot(full_page=True)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name,(w,h) in VPS.items():
            ctx = await b.new_context(viewport={"width":w,"height":h})
            page = await ctx.new_page()
            ref = await capture(page, REF)
            loc = await capture(page, LOC)
            # composite side by side using PIL
            from PIL import Image
            import io
            ri, li = Image.open(io.BytesIO(ref)), Image.open(io.BytesIO(loc))
            H = max(ri.height, li.height)
            canvas = Image.new("RGB", (w*2 + 20, H), "#888")
            canvas.paste(ri, (0,0))
            canvas.paste(li, (w+20,0))
            canvas.save(str(OUT/f"side-{name}.png"))
            print(name, "ref", ri.size, "loc", li.size)
            await ctx.close()
        await b.close()

asyncio.run(main())
