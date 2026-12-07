#!/usr/bin/env python3
"""QA-018: overrides postcss=8.5.34 AND bump direct devDep postcss to same pinned version (npm EOVERRIDE requires match)."""
import json
p = json.load(open("package.json"))
p["overrides"] = {"postcss": "8.5.34"}
p["devDependencies"]["postcss"] = "8.5.34"
with open("package.json", "w") as f:
    json.dump(p, f, indent=2)
    f.write("\n")
print(p["overrides"], p["devDependencies"]["postcss"])
