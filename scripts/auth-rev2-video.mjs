// Rev2 §10 curtain transition recording — login->signup->login, desktop + reduced-motion + mobile.
import { chromium } from 'playwright';

const BASE = 'http://localhost:3111';
const OUT = 'docs/reconstruction/auth';

const run = async () => {
  const browser = await chromium.launch();

  // Desktop curtain, both directions
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, recordVideoDir: OUT, recordVideo: { dir: OUT, size: { width: 1440, height: 900 } } });
  const page = await ctx.newPage();
  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1200);

  // login -> signup (click Sign up switch link)
  await page.evaluate(() => {
    const btns = [...document.querySelectorAll('button.ax-link')];
    btns.find((b) => /sign up/i.test(b.textContent || ''))?.click();
  });
  await page.waitForTimeout(1600); // pull 220 + sweep 650 + reveal tail
  await page.waitForTimeout(400);

  // signup -> login
  await page.evaluate(() => {
    const btns = [...document.querySelectorAll('button.ax-link')];
    btns.find((b) => /sign in/i.test(b.textContent || ''))?.click();
  });
  await page.waitForTimeout(1600);

  // back button (should sweep forward again, direction-matched)
  await page.goBack();
  await page.waitForTimeout(1600);
  await page.goForward();
  await page.waitForTimeout(1600);

  await ctx.close(); // video flush

  // Reduced motion context: 150ms crossfade only
  const rctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce', recordVideoDir: OUT, recordVideo: { dir: OUT, size: { width: 1440, height: 900 } } });
  const rpage = await rctx.newPage();
  await rpage.goto(`${BASE}/login`, { waitUntil: 'networkidle' });
  await rpage.waitForTimeout(800);
  await rpage.evaluate(() => {
    [...document.querySelectorAll('button.ax-link')].find((b) => /sign up/i.test(b.textContent || ''))?.click();
  });
  await rpage.waitForTimeout(800);
  await rctx.close();

  // Mobile 390: form crossfade, no sweep
  const mctx = await browser.newContext({ viewport: { width: 390, height: 844 }, recordVideoDir: OUT, recordVideo: { dir: OUT, size: { width: 390, height: 844 } } });
  const mpage = await mctx.newPage();
  await mpage.goto(`${BASE}/login`, { waitUntil: 'networkidle' });
  await mpage.waitForTimeout(800);
  await mpage.evaluate(() => {
    [...document.querySelectorAll('button.ax-link')].find((b) => /sign up/i.test(b.textContent || ''))?.click();
  });
  await mpage.waitForTimeout(1200);
  await mctx.close();

  await browser.close();
  console.log('VIDEOS recorded to', OUT);
};

run().catch((e) => { console.error(e); process.exit(1); });
