#!/usr/bin/env python3
"""Contrast checks for the auth token pairs (WCAG 4.5:1)."""

def lum(hexcolor):
    h = hexcolor.lstrip("#")
    r, g, b = (int(h[i:i+2], 16) / 255 for i in (0, 2, 4))
    def f(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)

def ratio(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)

pairs = [
    ("ink on paper", "#1A1A18", "#F8F7F2"),
    ("ink on paper-panel", "#1A1A18", "#F2F0E6"),
    ("ink on paper-field", "#1A1A18", "#FBFAF6"),
    ("ink on paper-card", "#1A1A18", "#FDFCF8"),
    ("ink-2 on paper", "#4A483F", "#F8F7F2"),
    ("ink-2 on paper-field", "#4A483F", "#FBFAF6"),
    ("ink-3 on paper-panel", "#5E5C52", "#F2F0E6"),
    ("ink-3 on paper", "#5E5C52", "#F8F7F2"),
    ("placeholder on paper-field", "#6B695F", "#FBFAF6"),
    ("green on paper", "#0A6847", "#F8F7F2"),
    ("green on paper-panel", "#0A6847", "#F2F0E6"),
    ("green on paper-card", "#0A6847", "#FDFCF8"),
    ("error on paper", "#B3261E", "#F8F7F2"),
    ("error on paper-field", "#B3261E", "#FBFAF6"),
    ("paper on ink", "#F8F7F2", "#1A1A18"),
    ("paper on green", "#F8F7F2", "#0A6847"),
    ("green-dark on paper", "#085238", "#F8F7F2"),
]
fails = 0
for name, fg, bg in pairs:
    r = ratio(fg, bg)
    ok = "PASS" if r >= 4.5 else "FAIL"
    if r < 4.5:
        fails += 1
    print(f"{name:32s} {r:5.2f}:1 {ok}")
print()
print("non-text / decorative & disabled (exempt per design.md §4):")
for name, fg, bg in [
    ("field-border on paper-field", "#8F8C7E", "#FBFAF6"),
    ("hairline on paper-panel", "#D4D1C3", "#F2F0E6"),
    ("disabled-text on disabled-bg", "#9A978A", "#EDEBE1"),
]:
    print(f"{name:32s} {ratio(fg, bg):5.2f}:1 (exempt)")
print(f"\nFAILS: {fails}")
