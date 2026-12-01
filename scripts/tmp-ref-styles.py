# STEP 02 — Extract structured DOM/computed styles from reference (hero, demo, features, pricing, FAQ)
import asyncio, json, pathlib
from playwright.async_api import async_playwright

REF = "https://studex-lab--1r5tktzr.preview.emergentagent.com"
OUT = pathlib.Path("docs/reconstruction")

JS = r"""
(() => {
  const out = {};
  const gs = (el, props) => { const c = getComputedStyle(el); const o = {}; for (const p of props) o[p] = c.getPropertyValue(p); return o; };
  const pick = (sel, props) => { const el = document.querySelector(sel); return el ? gs(el, props) : null; };

  out.fontsLoaded = [...new Set([...document.querySelectorAll('*')].map(e => getComputedStyle(e).fontFamily))];
  out.h1 = pick('h1', ['font-family','font-size','font-weight','line-height','letter-spacing','color']);
  out.h2 = pick('h2', ['font-family','font-size','font-weight','line-height','color']);
  out.h3 = pick('h3', ['font-family','font-size','font-weight','line-height','color']);
  out.body = pick('body', ['font-family','font-size','color','background-color']);
  out.html = pick('html', ['font-size']);

  // eyebrow pill
  const eyebrow = [...document.querySelectorAll('*')].find(e => /AI RESEARCH PLATFORM/i.test(e.textContent||'') && e.children.length <= 2 && (e.textContent||'').length < 60);
  out.eyebrow = eyebrow ? {tag: eyebrow.tagName, cls: eyebrow.className, style: gs(eyebrow,['font-family','font-size','font-weight','letter-spacing','text-transform','color','border-radius','border','background-color','padding'])} : null;

  // buttons
  out.buttons = [...document.querySelectorAll('a[href="#open-studex"]')].slice(0,4).map(e => ({text:(e.innerText||'').trim().slice(0,30), style: gs(e,['background-color','color','border','border-radius','padding','font-family','font-size','font-weight','height'])}));

  // sticky header
  const hdr = [...document.querySelectorAll('header')].concat([...document.querySelectorAll('nav')]).find(e => e && /Studex/.test(e.innerText||'') && (e.innerText||'').includes('Demo'));
  out.header = hdr ? {cls: hdr.className, style: gs(hdr,['position','top','height','background-color','border-bottom','backdrop-filter','z-index','padding'])} : null;

  // metric strip
  const metric = [...document.querySelectorAll('*')].find(e => /^4$/.test((e.textContent||'').trim()) && e.children.length===0);
  if (metric) { const wrap = metric.closest('div'); out.metric = gs(wrap.parentElement,['padding','border-top','grid-template-columns']); out.metricVal = gs(metric,['font-family','font-size','font-weight','color','line-height']); }

  // section order & spacing: collect direct children of main/body
  const root = document.querySelector('main') || document.body;
  out.sections = [...root.children].map(c => ({tag:c.tagName, cls:(c.className||'').toString().slice(0,120), id:c.id, h2: c.querySelector('h2') ? c.querySelector('h2').innerText.trim().slice(0,60) : null, style: gs(c,['padding-top','padding-bottom','margin-top','margin-bottom','background-color','border-top'])}));

  // demo paper card
  const card = [...document.querySelectorAll('h3')].find(h => h.textContent.includes('Few-Shot'));
  if (card) { const box = card.closest('div'); out.paperCard = {cls: card.parentElement.className, style: gs(box,['background-color','border','border-radius','padding','box-shadow','margin-bottom']), h3: gs(card,['font-family','font-size','font-weight','line-height','color']), meta: card.nextElementSibling ? gs(card.nextElementSibling,['font-family','font-size','color']) : null}; }

  // badge pills in results list
  out.badges = [...document.querySelectorAll('*')].filter(e => e.children.length===0 && /^(Credible|Check|Retracted|Predatory)\s*[·\s]?\s*\d+/i.test((e.textContent||'').trim())).slice(0,6).map(e => gs(e,['background-color','color','border','border-radius','padding','font-family','font-size','font-weight']));

  // container widths
  const conts = [...document.querySelectorAll('div')].filter(d => getComputedStyle(d).maxWidth && getComputedStyle(d).maxWidth !== 'none');
  out.maxWidths = [...new Set(conts.map(d => getComputedStyle(d).maxWidth))].slice(0,10);
  out.container = pick('main > div', ['max-width','padding-left','padding-right','margin-left','margin-right']);

  // marquee
  const mq = [...document.querySelectorAll('div')].find(d => /Citation band/.test(d.textContent||'') && d.scrollWidth >= d.clientWidth && d.scrollWidth > 500);
  out.marquee = mq ? {cls: mq.className.slice(0,150), style: gs(mq,['overflow','border-top','border-bottom','padding-top','padding-bottom','background-color']), text: (mq.textContent||'').trim().slice(0,150)} : null;

  // animations
  out.animations = [...new Set([...document.styleSheets].flatMap(s => { try { return [...s.cssRules].filter(r => /animation/.test(r.cssText)).map(r => r.cssText.slice(0,200)); } catch { return []; } }))].slice(0,12);

  // pricing
  const price = [...document.querySelectorAll('h3')].find(h => /Student Pro/.test(h.textContent));
  if (price) { const c = price.closest('div'); out.pricingCard = {cls: c.className.slice(0,150), style: gs(c,['background-color','border','border-radius','padding','box-shadow'])}; }

  // faq
  const faq = [...document.querySelectorAll('h3')].find(h => /chatbot/.test(h.textContent));
  if (faq) { const row = faq.closest('div'); out.faqRow = {style: gs(row,['padding','border-top','border-bottom']), h3: gs(faq,['font-family','font-size','font-weight','color'])}; }

  // footer
  const foot = document.querySelector('footer');
  out.footer = foot ? {style: gs(foot,['background-color','color','padding','padding-top','padding-bottom'])} : null;

  // donut ring
  const svg = [...document.querySelectorAll('svg')].find(s => s.querySelector('circle'));
  out.donut = svg ? {r: svg.querySelector('circle').getAttribute('r'), stroke: gs(svg.querySelector('circle'),'stroke-width'), size: svg.getAttribute('width')||svg.style.width} : null;

  // keyframe names & scroll reveal
  out.bodyClasses = document.body.className;
  const io = 'IntersectionObserver' in window;
  return out;
})()
"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width":1440,"height":900})
        page = await ctx.new_page()
        await page.goto(REF, wait_until="networkidle", timeout=60000)
        # scroll through page to mount lazy sections
        for y in range(0, 8000, 500):
            await page.evaluate(f"window.scrollTo(0,{y})")
            await page.wait_for_timeout(250)
        await page.evaluate("window.scrollTo(0,0)")
        await page.wait_for_timeout(1000)
        data = await page.evaluate(JS)
        (OUT/"ref-styles.json").write_text(json.dumps(data, indent=1, ensure_ascii=False))
        # full screenshot after scroll (sections mounted)
        await page.screenshot(path=str(OUT/"reference-screenshots"/"home-1440-full-mounted.png"), full_page=True)
        print("saved. sections:", len(data.get("sections",[])))
        await b.close()

asyncio.run(main())
