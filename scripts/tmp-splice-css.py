#!/usr/bin/env python3
"""Splice new auth CSS block into globals.css, replacing the old .auth-* block."""
import re

P = "src/app/globals.css"
NEW = open("scripts/tmp-auth-css.css").read()

src = open(P).read()
start = src.index("/* ---------------------------------------------------------------------------\n   Sliding auth panel")
end = src.index("/* line-clamp helper")
out = src[:start] + NEW + src[end:]
open(P, "w").write(out)
print(f"OK removed {end - start} chars, inserted {len(NEW)} chars; total {len(out)}")
# sanity: no old auth classes remain, new block present
assert ".auth-shell" not in out and ".ax-shell" in out
print("sanity OK: old .auth-* removed, .ax-* present")
