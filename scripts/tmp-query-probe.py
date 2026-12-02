#!/usr/local/bin/python3
"""Query selector probe: which element holds the hero search text?"""
import time

from playwright.sync_api import sync_playwright

BASE = "http://localhost:3111/landing"
CHROME = ("/Users/khalisalfaruq/Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/"
          "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME)
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    page.goto(BASE, wait_until="load")
    page.wait_for_timeout(200)
    probe = page.evaluate(
        """() => {
        const panel = document.querySelector('[data-hero-panel]');
        const pflex = panel.querySelector('p.flex.h-11');
        const span = [...panel.querySelectorAll('span')].find(s => s.textContent.length > 10 && s.parentElement.className.includes('h-12'));
        return {pflex: pflex ? pflex.textContent : null, span: span ? span.textContent : null};
    }"""
    )
    print("t=200ms:", probe)
    page.wait_for_timeout(2000)
    probe = page.evaluate(
        """() => {
        const panel = document.querySelector('[data-hero-panel]');
        const span = [...panel.querySelectorAll('span')].find(s => s.textContent.length > 10 && s.parentElement.className.includes('h-12'));
        return {span: span ? span.textContent : null};
    }"""
    )
    print("t=2200ms:", probe)
    ctx.close()
    browser.close()
