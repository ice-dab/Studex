# Extract N frames per second around both clicks from the headed recording (contact sheets)
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
import subprocess, glob, os, re

VID = "docs/reconstruction/auth/transition-both-directions.webm"
for f in glob.glob('/tmp/hd-*.png'):
    os.remove(f)
# dump all frames at 25fps
r = subprocess.run(['ffmpeg','-v','error','-y','-i',VID,'-vf','fps=25','/tmp/hd-%03d.png'], capture_output=True, text=True)
frames = sorted(glob.glob('/tmp/hd-*.png'))
print('total frames:', len(frames))
# detect layout flip by comparing left-half average color between consecutive frames
from PIL import Image
import statistics
def leftcol(path):
    im = Image.open(path).convert('L').crop((0, 0, 360, 450))
    return statistics.mean(im.getdata())
prev = None
flips = []
for i, f in enumerate(frames):
    v = leftcol(f)
    if prev is not None and abs(v - prev) > 8:
        flips.append((i + 1, round(v, 1), round(prev, 1)))
    prev = v
print('layout changes at frame:', flips)
