# RUN_ID=53482598-2693-41a7-b7a1-e75f7054feb1
# Geometric proof of 3D foreshortening: project the TiltBoard corners with the
# measured hover transform (scale 1.02, rotateX +6.70deg, rotateY +8.68deg,
# perspective 1400px) and compare projected edge lengths.
import math

rx = math.radians(6.70)
ry = math.radians(8.68)
s = 1.02
d = 1400.0
W, H = 580, 459


def proj(x, y):  # x,y in px from panel center; y down
    X, Y = x * s, y * s
    cx, sx, cy, sy = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry)
    # rotateY: x' = x*cy + z*sy ; z' = -x*sy + z*cy   (z=0 on the flat board)
    x1 = X * cy
    z1 = -X * sy
    # rotateX: y'' = y*cx - z'*sx ; z'' = y*sx + z'*cx
    y2 = Y * cx - z1 * sx
    z2 = Y * sx + z1 * cx
    f = d / (d + z2)
    return x1 * f, y2 * f


tl = proj(-W / 2, -H / 2)
tr = proj(W / 2, -H / 2)
bl = proj(-W / 2, H / 2)
br = proj(W / 2, H / 2)
L = abs(tl[1] - bl[1])
R = abs(tr[1] - br[1])
T = abs(tr[0] - tl[0])
B = abs(br[0] - bl[0])
print(f"left edge height {L:.1f}px vs right {R:.1f}px  (diff {L - R:+.1f})")
print(f"top edge width {T:.1f}px vs bottom {B:.1f}px (diff {T - B:+.1f})")
