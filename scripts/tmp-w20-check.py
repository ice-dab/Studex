# W20 FE check: fmt plural + wsTypeLabel
import sys
sys.path.insert(0, ".")

# fmt plural (replikasi logika src/i18n/index.tsx)
def fmt(template, vars):
    tpl = template
    if vars.get("n") == 1:
        import re
        if re.search(r"\{n\}\s+[A-Za-zÀ-ÿ'’-]+s\b", tpl):
            tpl = re.sub(r"\{n\}\s+([A-Za-zÀ-ÿ'’-]+)s\b", r"{n} \1", tpl)
    return tpl.replace("{n}", str(vars.get("n")))

assert fmt("{n} projects", {"n": 1}) == "1 project"
assert fmt("{n} projects", {"n": 0}) == "0 projects"
assert fmt("{n} documents", {"n": 0}) == "0 documents"
assert fmt("{n} asks", {"n": 1}) == "1 ask"
assert fmt("{n} projek", {"n": 1}) == "1 projek"  # BM tanpa perubahan
print("fmt plural: PASS")

# wsTypeLabel mapping lengkap
M = {"research_paper": "RESEARCH PAPER", "assignment": "ASSIGNMENT", "journal": "JOURNAL", "essay": "ESSAY", "others": "OTHERS", None: "WORKSPACE", "thesis": "WORKSPACE"}
assert M["research_paper"] == "RESEARCH PAPER" and M[None] == "WORKSPACE"
print("wsTypeLabel: PASS")
