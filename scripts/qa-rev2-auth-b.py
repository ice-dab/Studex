# Rev2 auth QA — screen recording curtain transition both directions (part B)
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
import pathlib
from playwright.sync_api import sync_playwright

BASE = "http://localhost:3111"
OUT = pathlib.Path("docs/reconstruction/auth")
OUT.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, record_video_dir=str(OUT / "video-frames"), record_video_size={"width": 1440, "height": 900})
    pg = ctx.new_page()
    pg.goto(f"{BASE}/login", wait_until="networkidle")
    pg.wait_for_timeout(1400)
    # login -> signup (curtain sweep left)
    pg.click("text=Sign up")
    pg.wait_for_timeout(1600)
    # signup -> login (curtain sweep right)
    pg.click("text=Sign in")
    pg.wait_for_timeout(1600)
    ctx.close()  # finalizes video
    browser.close()

# move video file to a stable name
import glob, shutil
vids = glob.glob(str(OUT / "video-frames" / "*.webm"))
assert vids, "no video produced"
dst = OUT / "transition-both-directions.webm"
shutil.move(vids[0], dst)
print("VIDEO OK:", dst, dst.stat().st_size, "bytes")
