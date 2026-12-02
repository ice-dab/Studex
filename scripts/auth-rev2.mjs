// Rev2 auth QA harness — screenshots, states, transitions, tokens.
import { chromium } from 'playwright';
import fs from 'node:fs';

const BASE = 'http://localhost:3111';
const OUT = 'docs/reconstruction/auth';
fs.mkdirSync(OUT, { recursive: true });

const run = async () => {
  const browser = await chromium.launch();

  // ---------- Desktop 1440 ----------
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();

  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' });
  await page.screenshot({ path: `${OUT}/login-1440.png` });

  await page.focus('#ax-login-id');
  await page.waitForTimeout(400);
  await page.screenshot({ path: `${OUT}/login-1440-focus-email.png` });
  const focusBorder = await page.evaluate(() => {
    const w = document.querySelector('.ax-input-wrap');
    const cs = getComputedStyle(w);
    return { width: cs.borderTopWidth, color: cs.borderTopColor };
  });
  console.log('FOCUS border', JSON.stringify(focusBorder));

  await page.hover('.ax-input-wrap');
  await page.waitForTimeout(300);
  await page.screenshot({ path: `${OUT}/login-1440-hover.png` });
  const hoverBorder = await page.evaluate(() => getComputedStyle(document.querySelector('.ax-input-wrap')).borderTopColor);
  console.log('HOVER border', hoverBorder);

  await page.focus('#ax-login-id');
  await page.focus('#ax-login-pw');
  await page.waitForTimeout(300);
  await page.screenshot({ path: `${OUT}/login-1440-error-blur.png` });
  const errEl = await page.evaluate(() => !!document.querySelector('.ax-helper-error'));
  console.log('ERROR helper shown:', errEl);

  const tokens = await page.evaluate(() => {
    const cs = getComputedStyle(document.querySelector('.ax-shell'));
    return {
      paper: cs.getPropertyValue('--paper').trim(),
      paperPanel: cs.getPropertyValue('--paper-panel').trim(),
      hairline: cs.getPropertyValue('--hairline').trim(),
    };
  });
  console.log('TOKENS', JSON.stringify(tokens));
  fs.writeFileSync(`${OUT}/tokens.json`, JSON.stringify(tokens, null, 2));

  // ---------- Signup states ----------
  await page.goto(`${BASE}/signup`, { waitUntil: 'networkidle' });
  await page.screenshot({ path: `${OUT}/signup-1440.png` });

  const disabledState = await page.evaluate(() => {
    const input = document.querySelector('#ax-signup-confirm');
    const eye = input.closest('.ax-input-wrap').querySelector('.ax-eye');
    return {
      inputDisabled: input.disabled,
      eyeDisabled: eye.disabled,
      eyeColor: getComputedStyle(eye).color,
      wrapBg: getComputedStyle(input.closest('.ax-input-wrap')).backgroundColor,
    };
  });
  console.log('DISABLED confirm', JSON.stringify(disabledState));
  await page.screenshot({ path: `${OUT}/signup-1440-disabled-confirm.png` });

  await page.fill('#ax-signup-name', 'Test User');
  await page.fill('#ax-signup-email', 'name@uni.edu');
  await page.fill('#ax-signup-pw', 'Str0ng!Passw0rd');
  await page.waitForTimeout(200);
  await page.screenshot({ path: `${OUT}/signup-1440-strength-strong.png` });
  const strengthText = await page.evaluate(() => document.querySelector('.ax-strength-label')?.textContent);
  console.log('STRENGTH label:', strengthText);

  await page.fill('#ax-signup-pw', 'weaker');
  await page.waitForTimeout(200);
  await page.screenshot({ path: `${OUT}/signup-1440-strength-weak.png` });

  await page.fill('#ax-signup-pw', 'CorrectHorse1!');
  await page.fill('#ax-signup-confirm', 'different1!');
  await page.focus('button.ax-submit');
  await page.waitForTimeout(300);
  const mismatchShown = await page.evaluate(() => document.querySelector('#ax-signup-confirm-error')?.textContent);
  console.log('MISMATCH error:', mismatchShown);
  await page.screenshot({ path: `${OUT}/signup-1440-mismatch.png` });

  await page.fill('#ax-signup-confirm', 'CorrectHorse1!');
  await page.click('button.ax-submit');
  await page.waitForTimeout(300);
  const termsShown = await page.evaluate(() => document.querySelector('#ax-terms-error')?.textContent);
  console.log('TERMS error:', termsShown);
  await page.screenshot({ path: `${OUT}/signup-1440-terms-error.png` });

  await ctx.close();

  // ---------- Mobile 390 ----------
  const mctx = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const mpage = await mctx.newPage();
  await mpage.goto(`${BASE}/login`, { waitUntil: 'networkidle' });
  await mpage.screenshot({ path: `${OUT}/login-390.png` });
  await mpage.goto(`${BASE}/signup`, { waitUntil: 'networkidle' });
  await mpage.screenshot({ path: `${OUT}/signup-390.png` });
  const mInfo = await mpage.evaluate(() => ({
    hasCompactHeader: !!document.querySelector('.ax-brand-top'),
    stageHidden: getComputedStyle(document.querySelector('.ax-stage')).display === 'none',
    noHScroll: document.documentElement.scrollWidth <= window.innerWidth,
  }));
  console.log('MOBILE', JSON.stringify(mInfo));
  await mctx.close();

  // ---------- Reduced motion ----------
  const rctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce' });
  const rpage = await rctx.newPage();
  await rpage.goto(`${BASE}/login`, { waitUntil: 'networkidle' });
  await rpage.screenshot({ path: `${OUT}/login-1440-reduced-motion.png` });
  await rpage.goto(`${BASE}/signup`, { waitUntil: 'networkidle' });
  await rpage.screenshot({ path: `${OUT}/signup-1440-reduced-motion.png` });
  const rm = await rpage.evaluate(() => {
    const orbits = document.querySelector('.ax-orbits');
    return { orbitAnim: getComputedStyle(orbits).animationName };
  });
  console.log('REDUCED MOTION', JSON.stringify(rm));
  await rctx.close();

  // ---------- Keyboard path ----------
  const kctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const kpage = await kctx.newPage();
  await kpage.goto(`${BASE}/login`, { waitUntil: 'networkidle' });
  const keys = [];
  for (let i = 0; i < 10; i++) {
    await kpage.keyboard.press('Tab');
    const info = await kpage.evaluate(() => ({
      tag: document.activeElement?.tagName,
      id: document.activeElement?.id,
      label: document.activeElement?.getAttribute('aria-label') || '',
      text: (document.activeElement?.textContent || '').trim().slice(0, 30),
    }));
    keys.push(info);
  }
  console.log('KEYBOARD TAB ORDER', JSON.stringify(keys, null, 1));
  fs.writeFileSync(`${OUT}/keyboard-path.json`, JSON.stringify(keys, null, 2));
  await kctx.close();

  await browser.close();
};

run().catch((e) => { console.error(e); process.exit(1); });
