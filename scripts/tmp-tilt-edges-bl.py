# RUN_ID=53482598-2693-41a7-b7a1-e75f7054feb1
# Same projected-edge measurement on the hover-BL screenshot: mirrored
# foreshortening expected (top wider than bottom, slopes flipped vs TR).
from PIL import Image

im = Image.open("shots/tmp-tilt-hover-bl.png").convert("RGB")
rows = {}
for y in (200, 300, 400, 500, 560):
    darks = []
    prev = False
    start = 0
    for x in range(600, 1430):
        r, g, b = im.getpixel((x, y))
        dark = r < 235 and g < 232
        if dark and not prev:
            start = x
        if not dark and prev:
            if x - start < 6:
                darks.append((start + x) / 2)
        prev = dark
    if len(darks) >= 4:
        rows[y] = (darks[0], darks[1], darks[-2], darks[-1])
for y in sorted(rows):
    print(y, rows[y])
if len(rows) >= 2:
    ys = sorted(rows)
    lx = [rows[y][0] for y in ys]
    rx = [rows[y][3] for y in ys]
    w = [rx[i] - lx[i] for i in range(len(ys))]
    print(f"projected width top {w[0]:.1f} -> bottom {w[-1]:.1f} (diff {w[-1]-w[0]:+.1f}px)")
    ls = (lx[-1] - lx[0]) / (ys[-1] - ys[0]) * 100
    rs = (rx[-1] - rx[0]) / (ys[-1] - ys[0]) * 100
    print(f"left slope {ls:+.2f} px/100px, right slope {rs:+.2f} px/100px")
