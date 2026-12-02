# RUN_ID=53482598-2693-41a7-b7a1-e75f7054feb1
# Projected-edge measurement on the hover-TR screenshot: the card's left border
# runs (75x-76x) and right border runs (133x-134x) per scan row give the
# projected left/right edge x. Their horizontal DRIFT across y 200->560 proves
# the plane is rotated in 3D (a 2D rotate would drift both edges equally).
rows = {200: (760, 1337.5), 300: (757, 1339.5), 400: (755, 1342), 500: (752.5, 1344.5), 560: (751.5, 1345.5)}
ys = sorted(rows)
lx = [rows[y][0] for y in ys]
rx = [rows[y][1] for y in ys]
print("left border x per row:", lx)
print("right border x per row:", rx)
# width between borders per row (projected top vs bottom edge length ~ horizontal)
w = [rx[i] - lx[i] for i in range(len(ys))]
print("projected width per row:", w)
print(f"width top {w[0]:.1f} -> bottom {w[-1]:.1f}  (diff {w[-1]-w[0]:+.1f}px)")
# edge slopes
lslope = (lx[-1] - lx[0]) / (ys[-1] - ys[0])
rslope = (rx[-1] - rx[0]) / (ys[-1] - ys[0])
print(f"left border slope {lslope*100:+.2f} px/100px, right border slope {rslope*100:+.2f} px/100px")
print("left vs right edge slopes differ -> trapezoidal foreshortening (3D), not 2D rotate" if abs(lslope - rslope) > 0.01 else "edges parallel -> 2D")
