#!/usr/local/bin/python3
"""Score check per reference formula: WEIGHTS + status mapping.

p2 signals 88,96,92,84 -> 0.25*88+0.3*96+0.25*92+0.2*84 = 90.6 -> round 91
(reference badge '· 91'). Asserts against the values exported by data.ts.
"""
import json
import subprocess
import sys

# Reference signal data (papers.ts reference paste), same 7 papers as data.ts
REF = {
    "fewshot":     (94, 100, 98, 92),
    "microplastic": (88, 96, 92, 84),
    "x17":         (30, 0, 40, 12),
    "ultrasound":  (62, 85, 60, 58),
    "socialmedia": (55, 90, 70, 60),
    "binaural":    (35, 70, 15, 28),
    "coherence":   (89, 100, 95, 88),
}
RETRACTED = {"x17"}
PREDATORY = {"binaural"}

W = {"citation": 0.25, "retraction": 0.3, "predatory": 0.25, "metadata": 0.2}


def expected():
    out = {}
    for pid, (c, r, pr, m) in REF.items():
        score = round(c * W["citation"] + r * W["retraction"] + pr * W["predatory"] + m * W["metadata"])
        if pid in RETRACTED or score < 50:
            status = "flagged"
        elif score < 80:
            status = "caution"
        else:
            status = "credible"
        out[pid] = (score, status)
    return out


# Pull actual values straight out of the repo module (TS) via a tiny node eval
NODE = r"""
const path = require('path');
const Module = require('module');
// data.ts is TypeScript; transpile on the fly is overkill — strip types via regex-free manual approach:
// instead use ts through next's bundled typescript
"""
# Simpler: read the source and eval the WEIGHTS+RAW parts with node (values only).
JS = """
const fs = require('fs');
let src = fs.readFileSync('src/components/landing/data.ts', 'utf8');
// Extract the RAW literal blocks is fragile; instead compile with the repo's typescript
const ts = require('typescript');
const out = ts.transpileModule(src, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020, jsx: ts.JsxEmit.React } });
const m = { exports: {} };
new Function('module', 'exports', 'require', out.outputText)(m, m.exports, require);
const { PAPERS } = m.exports;
console.log(JSON.stringify(PAPERS.map(p => ({ id: p.id, score: p.score, tier: p.tier }))));
"""

res = subprocess.run(["node", "-e", JS], capture_output=True, text=True,
                     cwd="/Users/khalisalfaruq/Documents/project_tunedintech.com/Studex")
if res.returncode != 0:
    print("node eval failed:", res.stderr[:500])
    sys.exit(1)

actual = {p["id"]: (p["score"], p["tier"]) for p in json.loads(res.stdout)}
exp = expected()

fails = []
for pid, (score, status) in exp.items():
    a = actual.get(pid)
    # tier mapping contract: credible->credible, caution->check, flagged->retracted|predatory
    want_tier = {"caution": "check", "credible": "credible"}.get(status)
    if status == "flagged":
        want_tier = "retracted" if pid in RETRACTED else "predatory"
    if a is None:
        fails.append(f"{pid}: missing")
    elif a[0] != score:
        fails.append(f"{pid}: score {a[0]} != {score}")
    elif a[1] != want_tier:
        fails.append(f"{pid}: tier {a[1]} != {want_tier}")

# Manual arithmetic assertion for p2 (the reference-verified number)
p2 = 0.25 * 88 + 0.3 * 96 + 0.25 * 92 + 0.2 * 84
assert abs(p2 - 90.6) < 1e-9 and round(p2) == 91, f"p2 math wrong: {p2}"

print("expected:", json.dumps(exp, indent=0))
print("actual:  ", json.dumps(actual, indent=0))
if fails:
    print("FAIL:")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("PASS: all 7 papers score+tier match the reference formula (p2=91)")
