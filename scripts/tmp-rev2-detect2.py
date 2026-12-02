# finer scan: per-half mean luminance over time
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
import glob, statistics
from PIL import Image

frames = sorted(glob.glob('/tmp/hd-*.png'))
rows = []
for i, f in enumerate(frames):
    im = Image.open(f).convert('L')
    L = statistics.mean(im.crop((0, 0, 200, 450)).getdata())
    R = statistics.mean(im.crop((1240, 0, 1440, 450)).getdata())
    rows.append((i + 1, round(L, 1), round(R, 1)))
# print where edge strips change a lot step-to-step
prev = None
for i, L, R in rows:
    if prev:
        dL, dR = abs(L - prev[1]), abs(R - prev[2])
        if dL > 3 or dR > 3:
            print(f'frame {i}: L={L} R={R} (dL={dL:.1f} dR={dR:.1f})')
    prev = (i, L, R)
