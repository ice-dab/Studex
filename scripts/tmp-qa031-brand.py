# QA-031: fix brand typo SIT UDEX -> SIT UDEX split correctly (SITUD is wrong; brand = Situdex)
# src/i18n/index.tsx lines 205,206,253,776,777,824
import re

p = "src/i18n/index.tsx"
s = open(p, encoding="utf-8").read()
n = s.count("SIT UDEX")
assert n == 6, f"expect 6 occurrences, found {n}"
s = s.replace("SIT UDEX", "SIT UDEX".replace("SIT UDEX", "Situdex"))
assert "SIT UDEX" not in s
open(p, "w", encoding="utf-8").write(s)
print("replaced", n, "occurrences of SIT UDEX -> Situdex in", p)
