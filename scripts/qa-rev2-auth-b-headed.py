# Rev2 auth QA — screen recording HEADED (compositor frames captured) both directions
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
import glob, pathlib, shutil
from playwright.sync_api import sync_playwright

BASE = "http://localhost:3111"
OUT = pathlib.Path("docs/reconstruction/auth")
OUT.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, record_video_dir=str(OUT / "video-frames"), record_video_size={"width": 1440, "height": 900})
    pg = ctx.new_page()
    pg.goto(f"{BASE}/login", wait_until="networkidle")
    pg.wait_for_timeout(1500)
    pg.click("text=Sign up")
    pg.wait_for_timeout(1600)
    pg.click("text=Sign in")
    pg.wait_for_timeout(1600)
    ctx.close()
    browser.close()

vids = glob.glob(str(OUT / "video-frames" / "*.webm"))
assert vids, "no video produced"
dst = OUT / "transition-both-directions.webm"
if dst.exists():
    dst.unlink()
shutil.move(vids[0], dst)
import os
for f in os.listdir(str(OUT / "video-frames")):
    os.remove(str(OUT / "video-frames" / f))
os.rmdir(str(OUT / "video-frames"))
print("VIDEO OK:", dst, dst.stat().st_size, "bytes")
