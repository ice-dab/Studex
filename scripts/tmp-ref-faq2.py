# STEP 03 — expand all FAQ items one at a time, dump answers (EN then BM)
import asyncio, pathlib
from playwright.async_api import async_playwright

REF = "https://studex-lab--1r5tktzr.preview.emergentagent.com"
QS_EN = ["What do the three badges mean?", "What happens when Studex", "Can I export my results?", "Is the interface available in Bahasa"]
QS_BM = ["Apakah maksud tiga lencana", "Apa berlaku jika Studex", "Bolehkah saya mengeksport", "Adakah antara muka tersedia"]

async def dump_lang(page, qs):
    for y in range(0, 9000, 600):
        await page.evaluate(f"window.scrollTo(0,{y})"); await page.wait_for_timeout(80)
    parts = []
    for q in qs:
        loc = page.locator("h3", has_text=q).first
        try:
            await loc.scroll_into_view_if_needed(timeout=8000)
            await loc.click(timeout=8000)
            await page.wait_for_timeout(700)
            parts.append(await page.locator("#faq").inner_text())
        except Exception as e:
            parts.append(f"ERR {q}: {str(e)[:100]}")
    return "\n----\n".join(parts)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width":1440,"height":900})
        page = await ctx.new_page()
        await page.goto(REF, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_timeout(5000)
        en = await dump_lang(page, QS_EN)
        pathlib.Path("docs/reconstruction/ref-faq-full.txt").write_text("=== EN ===\n" + en)
        await page.locator("header button", has_text="BM").first.click()
        await page.wait_for_timeout(900)
        bm = await dump_lang(page, QS_BM)
        pathlib.Path("docs/reconstruction/ref-faq-full.txt").write_text("=== EN ===\n" + en + "\n\n=== BM ===\n" + bm)
        print(en[:600])
        print("--- BM ---")
        print(bm[:600])
        await b.close()

asyncio.run(main())
