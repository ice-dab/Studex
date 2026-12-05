# QA-033: update test assertions extractive-mode wording -> humanis
import re
p = "backend/tests/test_wave5_f4.py"
s = open(p, encoding="utf-8").read()
n = s.count('assert "extractive mode (no AI)" in body["answer"]')
assert n == 2, n
s = s.replace('assert "extractive mode (no AI)" in body["answer"]',
              'assert "AI assistant is not available" in body["answer"]')
s = s.replace('assert body["answer"].startswith("extractive mode (no AI)")',
              'assert body["answer"].startswith("The AI assistant is not available")')
open(p, "w", encoding="utf-8").write(s)
print("patched", p)
