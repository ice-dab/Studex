# RUN_ID=53482598-2693-41a7-b7a1-e75f7054feb1
# Measure projected board edges directly in the hover-TR screenshot: find the
# card's outer border pixels (light gray #D3D0C7 vs white) along horizontal
# scan lines and compare left/right edge x positions + top/bottom edge y.
from PIL import Image

im = Image.open("shots/tmp-tilt-hover-tr.png").convert("RGB")
W, H = im.size


def edges_on_row(y):
    # card border ~ (211,208,199) on white (255). walk from x=600 to 1440
    runs = []
    prev = False
    start = 0
    for x in range(600, 1430):
        r, g, b = im.getpixel((x, y))
        dark = r < 235 and g < 232
        if dark and not prev:
            start = x
        if not dark and prev:
            if x - start < 6:
                runs.append((start, x))
            elif runs:
                runs.append((start, x))
        prev = dark
    return runs[:2] + runs[-2:] if len(runs) > 4 else runs


for y in (200, 300, 400, 500, 560):
    print(y, edges_on_row(y))
