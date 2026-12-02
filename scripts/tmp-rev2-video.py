# Re-record transition video (headless, record_video_dir) — fixed double-form build
# RUN_ID=51b72bf9-9ad6-4f1d-b517-5023876ac7b3
import glob, pathlib, shutil, os
from playwright.sync_api import sync_playwright

BASE = "http://localhost:3111"
OUT = pathlib.Path("docs/reconstruction/auth")
FRAMES = OUT / "video-frames"
FRAMES.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, record_video_dir=str(FRAMES), record_video_size={"width": 1440, "height": 900})
    pg = ctx.new_page()
    pg.goto(f"{BASE}/login", wait_until="networkidle")
    pg.wait_for_timeout(1500)
    pg.click("text=Sign up")
    pg.wait_for_timeout(1600)
    pg.click("text=Sign in")
    pg.wait_for_timeout(1600)
    ctx.close()
    browser.close()

vids = glob.glob(str(FRAMES / "*.webm"))
assert vids, "no video produced"
dst = OUT / "transition-both-directions.webm"
if dst.exists():
    dst.unlink()
shutil.move(vids[0], dst)
for f in os.listdir(str(FRAMES)):
    os.remove(str(FRAMES / f))
os.rmdir(str(FRAMES))
assert dst.stat().st_size > 10000, "video too small, suspicious"
print("VIDEO OK:", dst, dst.stat().st_size, "bytes")
