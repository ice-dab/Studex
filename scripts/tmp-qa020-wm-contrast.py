"""QA-020: kontras kandidat warna watermark vs bg footer #1A1A1A — cari yang >=3:1 tapi tetap subtle (dekoratif)."""
def lum(h):
    h = h.lstrip('#'); r,g,b = [int(h[i:i+2],16)/255 for i in (0,2,4)]
    f = lambda c: c/12.92 if c<=0.03928 else ((c+0.055)/1.055)**2.4
    r,g,b = f(r),f(g),f(b); return 0.2126*r+0.7152*g+0.0722*b
def cr(a,b):
    la,lb = lum(a),lum(b); hi,lo = max(la,lb),min(la,lb); return round((hi+0.05)/(lo+0.05),2)
for c in ['#242826','#3A3E3C','#4A4E4C','#555957','#5C5B53','#666A68']:
    print(c, cr(c,'#1A1A1A'))
